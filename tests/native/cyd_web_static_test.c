#define _GNU_SOURCE
#include <assert.h>
#include <pthread.h>
#include <setjmp.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <sys/socket.h>
#include <time.h>
#include "native_wifi_public.h"

typedef int esp_err_t;
typedef unsigned UBaseType_t;
typedef void *QueueHandle_t, *TaskHandle_t;
typedef struct { char uri[600]; int fd, status, method; bool async, closed; } httpd_req_t;
enum { ESP_OK=0, ESP_FAIL=-1, ESP_ERR_INVALID_STATE=-2, ESP_ERR_NO_MEM=-3, ESP_ERR_TIMEOUT=-4,
       HTTPD_400_BAD_REQUEST=400, HTTPD_404_NOT_FOUND=404, pdTRUE=1, pdPASS=1, HTTP_GET=0, HTTP_HEAD=2 };
#define CONFIG_YORADIO_WEB_FILE_CHUNK_BYTES 1024
#define CONFIG_YORADIO_WEB_STATIC_WORKERS 2
#define portMAX_DELAY UINT32_MAX
#define tskIDLE_PRIORITY 0U
#define pdMS_TO_TICKS(value) (value)
#define ESP_LOGW(...) ((void)0)
static httpd_req_t *pending[2];
static unsigned queued, tasks, deleted_tasks, queue_live, complete_count, shutdown_count;
static unsigned task_attempts, fail_task, terminal_chunks, send_count, fail_send;
static bool fail_queue, fail_begin, fail_read, fail_complete;
static char body[20000], type[80], encoding[32], cache[32], fixture_root[512];
static size_t body_size;
static unsigned read_calls, invalid_reads, open_calls, async_begins;
static _Thread_local jmp_buf worker_exit;
static unsigned notifications;
static unsigned drain_polls, drain_ticks;
static void (*delay_action)(void);
static pthread_mutex_t queue_mutex = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t pause_mutex = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t pause_condition = PTHREAD_COND_INITIALIZER;
enum { PAUSE_NONE, PAUSE_ADMISSION, PAUSE_BEGIN, PAUSE_SEND, PAUSE_COMPLETE, PAUSE_RESPONSE };
static unsigned pause_stage;
static bool pause_entered, pause_released;

static void pause_at(unsigned stage) {
    assert(!pthread_mutex_lock(&pause_mutex));
    if (pause_stage==stage) {
        pause_entered=true;
        assert(!pthread_cond_broadcast(&pause_condition));
        while (!pause_released) assert(!pthread_cond_wait(&pause_condition,&pause_mutex));
    }
    assert(!pthread_mutex_unlock(&pause_mutex));
}
static void arm_pause(unsigned stage) {
    assert(!pthread_mutex_lock(&pause_mutex));
    pause_stage=stage;pause_entered=pause_released=false;
    assert(!pthread_mutex_unlock(&pause_mutex));
}
static void await_pause(void) {
    struct timespec deadline;
    assert(!clock_gettime(CLOCK_REALTIME,&deadline));deadline.tv_sec+=5;
    assert(!pthread_mutex_lock(&pause_mutex));
    while (!pause_entered)
        assert(!pthread_cond_timedwait(&pause_condition,&pause_mutex,&deadline) && "pause-not-reached");
    assert(!pthread_mutex_unlock(&pause_mutex));
}
static void release_pause(void) {
    assert(!pthread_mutex_lock(&pause_mutex));pause_released=true;
    assert(!pthread_cond_broadcast(&pause_condition));
    assert(!pthread_mutex_unlock(&pause_mutex));
}
static bool test_admission_cas(atomic_uint *object, unsigned *expected, unsigned desired) {
    pause_at(PAUSE_ADMISSION);
    return atomic_compare_exchange_weak(object,expected,desired);
}
static void vTaskDelay(unsigned ticks) {
    assert(ticks==pdMS_TO_TICKS(10));++drain_polls;drain_ticks+=ticks;
    if (delay_action) delay_action();
}
static UBaseType_t worker_priority = 2;
static UBaseType_t uxTaskPriorityGet(TaskHandle_t task) {
    assert(!task);
    return worker_priority;
}
static void vTaskPrioritySet(TaskHandle_t task, UBaseType_t priority) {
    assert(!task);
    worker_priority = priority;
}
static unsigned ulTaskNotifyTake(int clear, unsigned wait) {
    assert(clear==pdTRUE && wait==portMAX_DELAY && notifications==2);return 1;
}
static void xTaskNotifyGive(void *task) { assert(task);notifications++; }

static void *xQueueCreate(unsigned depth, size_t size) {
    assert(depth==2 && size==sizeof(httpd_req_t *));
    if (fail_queue) return NULL;
    queue_live++; return (void *)1;
}
static void vQueueDelete(void *queue) { assert(queue && queue_live && !queued); queue_live--; }
static int xTaskCreate(void (*entry)(void *), const char *name, unsigned stack,
                       void *arg, unsigned priority, void **handle) {
    (void)entry;(void)name;assert(stack==4096 && !arg && priority==2);
    if (++task_attempts==fail_task) return 0;
    *handle=(void *)(uintptr_t)(++tasks+1);return pdPASS;
}
static void vTaskDelete(void *task) { assert(task); deleted_tasks++; }
static int xQueueSend(void *queue, const void *data, unsigned wait) {
    httpd_req_t *const *req=data;
    assert(queue && !wait);assert(!pthread_mutex_lock(&queue_mutex));
    if (queued==2) { assert(!pthread_mutex_unlock(&queue_mutex));return 0; }
    pending[queued++]=*req;assert(!pthread_mutex_unlock(&queue_mutex));return pdTRUE;
}
static int xQueueReceive(void *queue, void *data, unsigned wait) {
    httpd_req_t **req=data;
    assert(queue && wait==portMAX_DELAY);
    assert(!pthread_mutex_lock(&queue_mutex));
    if (!queued) { assert(!pthread_mutex_unlock(&queue_mutex));longjmp(worker_exit, 1); }
    *req=pending[0];pending[0]=pending[1];queued--;
    assert(!pthread_mutex_unlock(&queue_mutex));return pdTRUE;
}
static int httpd_req_to_sockfd(httpd_req_t *req) { assert(req->async); return req->fd; }
static int test_shutdown(int fd, int how) {
    assert(fd>=0 && how==SHUT_RDWR);shutdown_count++;return 0;
}
static int httpd_req_async_handler_begin(httpd_req_t *req, httpd_req_t **out) {
    async_begins++;
    pause_at(PAUSE_BEGIN);
    if (fail_begin) return ESP_ERR_NO_MEM;
    *out=malloc(sizeof(**out));assert(*out);**out=*req;(*out)->async=true;return ESP_OK;
}
static int httpd_req_async_handler_complete(httpd_req_t *req) {
    pause_at(PAUSE_COMPLETE);
    assert(req->async && shutdown_count==complete_count+1);
    complete_count++;free(req);return fail_complete ? ESP_FAIL : ESP_OK;
}
static int httpd_resp_set_hdr(httpd_req_t *r, const char *key, const char *value) {
    (void)r;
    if (!strcmp(key,"Content-Encoding")) snprintf(encoding,sizeof(encoding),"%s",value);
    if (!strcmp(key,"Cache-Control")) snprintf(cache,sizeof(cache),"%s",value);
    return ESP_OK;
}
static int httpd_resp_set_type(httpd_req_t *r, const char *value) {
    (void)r;snprintf(type,sizeof(type),"%s",value);return ESP_OK;
}
static int httpd_resp_set_status(httpd_req_t *r, const char *value) { r->status=atoi(value);return 0; }
static int httpd_resp_send_chunk(httpd_req_t *r, const char *data, ssize_t size) {
    pause_at(PAUSE_SEND);
    (void)r;assert(size>=0 && size<=CONFIG_YORADIO_WEB_FILE_CHUNK_BYTES);
    assert(worker_priority == 2);
    if (++send_count==fail_send) return ESP_FAIL;
    if (!size) terminal_chunks++;
    else { assert(body_size+(size_t)size<sizeof(body));memcpy(body+body_size,data,(size_t)size);body_size+=(size_t)size;body[body_size]=0; }
    return ESP_OK;
}
static int httpd_resp_sendstr(httpd_req_t *r, const char *text) {
    pause_at(PAUSE_RESPONSE);
    assert(worker_priority == 2);
    (void)r;snprintf(body,sizeof(body),"%s",text);body_size=strlen(body);return ESP_OK;
}
static int httpd_resp_send_err(httpd_req_t *r, int status, const char *text) {
    r->status=status;return httpd_resp_sendstr(r,text);
}
static const char *web_native_page(void) { return "embedded native page"; }
static FILE *test_fopen(const char *path, const char *mode) {
    open_calls++;
    assert(!strncmp(path,"/spiffs/",8));char actual[1024];
    snprintf(actual,sizeof(actual),"%s/%s",fixture_root,path+8);return fopen(actual,mode);
}
// The storage publication/open mutex is exercised in the upload suite.
static FILE *web_upload_open_file(const char *path) {
    assert(worker_priority == tskIDLE_PRIORITY);
    return test_fopen(path, "rb");
}
static int test_ferror(FILE *file) { return fail_read || ferror(file); }
static size_t test_fread(void *data, size_t size, size_t count, FILE *file) {
    if (ferror(file) || feof(file) || (fail_read && read_calls)) ++invalid_reads;
    ++read_calls;
    return fread(data, size, count, file);
}
#define fopen test_fopen
#define ferror test_ferror
#define fread test_fread
#define shutdown test_shutdown
#undef atomic_compare_exchange_weak
#define atomic_compare_exchange_weak test_admission_cas
#include "production.inc"
#undef atomic_compare_exchange_weak
#undef fopen
#undef ferror
#undef fread

static void reset_response(void) {
    body[0]=type[0]=encoding[0]=cache[0]=0;body_size=terminal_chunks=send_count=fail_send=0;fail_read=false;
    read_calls=invalid_reads=0;
}
static httpd_req_t request(const char *uri) { httpd_req_t r={.fd=7};snprintf(r.uri,sizeof(r.uri),"%s",uri);return r; }
static void serve(const char *uri, int status) {
    reset_response();httpd_req_t r=request(uri);assert(serve_static(&r)==ESP_OK);assert(r.status==status);
}
static void run_worker(void) { if (!setjmp(worker_exit)) static_worker(NULL); }
static void *worker_thread(void *argument) { (void)argument;run_worker();return NULL; }
static void *handler_thread(void *argument) {
    assert(web_static_handler(argument)==ESP_OK);return NULL;
}
static void begin_lifecycle(void) {
    assert(!queue_live && !queued && !atomic_load(&s_admission) && !atomic_load(&s_active));
    notifications=task_attempts=tasks=deleted_tasks=0;drain_polls=drain_ticks=0;
    reset_response();delay_action=NULL;
    assert(web_static_start()==ESP_OK);web_static_activate();
    assert(notifications==2 && atomic_load(&s_admission)==1U);
}
static void end_lifecycle(void) {
    assert(web_static_quiesce()==ESP_OK && !atomic_load(&s_admission));
    web_static_abort();assert(!queue_live && !atomic_load(&s_active));
    assert(!s_requests && !s_workers[0] && !s_workers[1]);
    arm_pause(PAUSE_NONE);
}
static void quiesce_regressions(void) {
    // Startup was prepared but routes were never activated: closure is final.
    notifications=task_attempts=tasks=deleted_tasks=0;
    assert(web_static_start()==ESP_OK && web_static_quiesce()==ESP_OK);
    web_static_activate();httpd_req_t r=request("/");unsigned begins=async_begins;
    assert(!notifications && web_static_handler(&r)==ESP_OK && r.status==503 && async_begins==begins && "quiesced-startup-must-stay-closed");
    end_lifecycle();

    // A busy queue must remain owned; timeout/retry never deletes resources.
    begin_lifecycle();r=request("/theme.css");
    assert(web_static_handler(&r)==ESP_OK);r=request("/empty.js");assert(web_static_handler(&r)==ESP_OK);
    assert(web_static_quiesce()==ESP_ERR_TIMEOUT && "queued-requests-must-drain");
    assert(drain_polls==50 && drain_ticks==50U*pdMS_TO_TICKS(10));
    assert(queue_live==1 && queued==2 && !deleted_tasks);
    web_static_abort();assert(queue_live==1 && !deleted_tasks && "busy-abort-retains-resources");
    web_static_activate();r=request("/");begins=async_begins;
    assert(web_static_handler(&r)==ESP_OK && r.status==503 && async_begins==begins && "quiesce-must-stay-closed");
    assert(notifications==2 && web_static_start()==ESP_ERR_INVALID_STATE);
    drain_polls=drain_ticks=0;assert(web_static_quiesce()==ESP_ERR_TIMEOUT && drain_polls==50);
    run_worker();assert(!queued);end_lifecycle();

    // Normal worker progress during polling completes without teardown races.
    begin_lifecycle();r=request("/theme.css");assert(web_static_handler(&r)==ESP_OK);
    delay_action=run_worker;assert(web_static_quiesce()==ESP_OK && drain_polls==1);delay_action=NULL;
    end_lifecycle();

    // HTTPD is admitted but paused before async allocation: queue depth is zero.
    begin_lifecycle();arm_pause(PAUSE_BEGIN);r=request("/theme.css");pthread_t thread;
    assert(!pthread_create(&thread,NULL,handler_thread,&r));await_pause();
    assert(!queued);
    assert(web_static_quiesce()==ESP_ERR_TIMEOUT && "admitted-handler-must-drain");
    assert(drain_polls==50 && queue_live==1 && !deleted_tasks);
    release_pause();assert(!pthread_join(thread,NULL));arm_pause(PAUSE_NONE);
    assert(queued==1);run_worker();end_lifecycle();

    // Admission loaded an open state, then quiesce closed it before the CAS.
    begin_lifecycle();arm_pause(PAUSE_ADMISSION);r=request("/theme.css");begins=async_begins;
    assert(!pthread_create(&thread,NULL,handler_thread,&r));await_pause();
    assert(web_static_quiesce()==ESP_OK && !drain_polls);
    release_pause();assert(!pthread_join(thread,NULL));arm_pause(PAUSE_NONE);
    assert(r.status==503 && async_begins==begins && !queued && "late-admission-must-recheck-closed-state");
    end_lifecycle();

    // One inflight file plus another queued request both retain async owners.
    begin_lifecycle();r=request("/large.css");assert(web_static_handler(&r)==ESP_OK);
    r=request("/theme.css");assert(web_static_handler(&r)==ESP_OK);arm_pause(PAUSE_SEND);
    assert(!pthread_create(&thread,NULL,worker_thread,NULL));await_pause();
    assert(queued==1 && web_static_quiesce()==ESP_ERR_TIMEOUT && "inflight-and-queued-must-drain");
    assert(queue_live==1 && !deleted_tasks);release_pause();assert(!pthread_join(thread,NULL));
    end_lifecycle();

    // Completion has not returned: session/request owners are still live.
    begin_lifecycle();r=request("/");assert(web_static_handler(&r)==ESP_OK);arm_pause(PAUSE_COMPLETE);
    assert(!pthread_create(&thread,NULL,worker_thread,NULL));await_pause();
    assert(web_static_quiesce()==ESP_ERR_TIMEOUT && "completion-must-return-before-drain");
    web_static_abort();assert(queue_live==1 && !deleted_tasks);
    release_pause();assert(!pthread_join(thread,NULL));end_lifecycle();

    // A failed async begin still owns admission through its synchronous reply.
    begin_lifecycle();fail_begin=true;arm_pause(PAUSE_RESPONSE);r=request("/");
    assert(!pthread_create(&thread,NULL,handler_thread,&r));await_pause();
    assert(web_static_quiesce()==ESP_ERR_TIMEOUT && "failed-begin-response-must-drain");
    release_pause();assert(!pthread_join(thread,NULL));fail_begin=false;end_lifecycle();

    // Begin OOM and SDK wake failure both release the one owner exactly once.
    begin_lifecycle();fail_begin=true;r=request("/");assert(web_static_handler(&r)==ESP_OK && r.status==503);fail_begin=false;
    assert(atomic_load(&s_admission)==1U);fail_complete=true;r=request("/");
    assert(web_static_handler(&r)==ESP_OK);run_worker();fail_complete=false;
    assert(atomic_load(&s_admission)==1U);end_lifecycle();
}
int main(int argc, char **argv) {
    assert(argc==2);snprintf(fixture_root,sizeof(fixture_root),"%s",argv[1]);
    httpd_req_t r=request("/");
    assert(web_static_quiesce()==ESP_OK);web_static_abort();web_static_activate();assert(!notifications);
    assert(web_static_handler(&r)==ESP_OK && r.status==503 && !queued);
    fail_queue=true;assert(web_static_start()==ESP_ERR_NO_MEM && !queue_live);fail_queue=false;assert(web_static_quiesce()==ESP_OK);
    for (unsigned i=1;i<=2;++i) {
        fail_task=i;task_attempts=tasks=deleted_tasks=0;
        assert(web_static_start()==ESP_ERR_NO_MEM && !queue_live);
        assert(deleted_tasks==i-1);
        assert(web_static_quiesce()==ESP_OK);
    }
    fail_task=0;assert(web_static_start()==ESP_OK && queue_live==1);
    assert(web_static_start()==ESP_ERR_INVALID_STATE);
    serve("/",0);assert(!strcmp(body,"embedded native page") && !strcmp(cache,"no-store"));
    serve("/settings.html?test=1",0);assert(!strcmp(body,"embedded native page"));
    serve("/webboard",0);assert(!strcmp(body,"embedded native page"));
    serve("/emergency?recover=1",0);assert(!strcmp(body,"embedded native page"));
    serve("/variables.js",0);assert(!strcmp(cache,"no-store") && strstr(type,"javascript"));
    assert(strstr(body,"nativeWiFiApi='/api/native/wifi'") && strstr(body,"nativeWiFiPrivateExport=false"));
    assert(strstr(body,"nativeWiFiMaxProfiles=5") && strstr(body,"nativeTimeApi='/api/native/time'"));
    serve("/theme.css",0);assert(!strcmp(body,"raw css") && !strcmp(type,"text/css; charset=utf-8") && !*encoding);
    serve("/empty.js",0);assert(!strcmp(body,"compressed") && !strcmp(encoding,"gzip"));
    serve("/empty.js.gz",0);assert(!strcmp(type,"application/javascript; charset=utf-8") && !strcmp(encoding,"gzip"));
    serve("/data/playlist.csv",0);assert(!strcmp(body,"station\thttps://example.test/audio\n") && !*encoding);
    serve("/data/wifi.csv",404);serve("/not-found",404);
    const char *private_paths[]={"/data","/DATA/wifi.csv","/Data/playlist.csv","/data/wifi.csv?raw=1",
        "/data/wifi.csv.bak","/data/wifi.csv.tmp","/data/WIFI.CSV","/data/playlist.csv/",
        "/data/playlist.csv.gz","/data//playlist.csv","/%64ata/playlist.csv","/data/./playlist.csv"};
    for(unsigned i=0;i<sizeof(private_paths)/sizeof(private_paths[0]);++i) {
        unsigned opens=open_calls,begins=async_begins;
        serve(private_paths[i],404);assert(open_calls==opens);
        r=request(private_paths[i]);assert(web_static_handler(&r)==ESP_OK && r.status==404);
        assert(open_calls==opens && async_begins==begins && !queued);
    }
    const char *bad[]={"/../wifi.csv","/%2e%2e/wifi.csv","/foo\\bar","//foo","/foo\nbar","/bad name","relative"};
    for (unsigned i=0;i<sizeof(bad)/sizeof(bad[0]);++i) serve(bad[i],404);
    r=request("/data/playlist.csv");r.method=HTTP_HEAD;
    unsigned opens=open_calls,begins=async_begins;
    assert(serve_static(&r)==ESP_OK && r.status==404 && open_calls==opens);
    assert(web_static_handler(&r)==ESP_OK && r.status==404 && async_begins==begins);
    serve("/data/playlist.csv?download=1",0);assert(strstr(body,"station"));
    serve("/large.css",0);assert(body_size==5100 && terminal_chunks==1 && send_count==6);
    reset_response();r=request("/large.css");fail_send=2;
    assert(serve_static(&r)==ESP_FAIL && body_size==1024 && !terminal_chunks);
    reset_response();fail_read=true;assert(serve_static(&r)==ESP_FAIL && !terminal_chunks && read_calls==1 && !invalid_reads);
    serve("/theme.css",0);assert(read_calls==1 && !invalid_reads);
    reset_response();web_static_activate();
    for(unsigned i=0;i<sizeof(private_paths)/sizeof(private_paths[0]);++i) {
        r=request(private_paths[i]);unsigned begins=async_begins;
        assert(web_static_handler(&r)==ESP_OK && r.status==404 && async_begins==begins && !queued);
    }
    fail_begin=true;r=request("/");assert(web_static_handler(&r)==ESP_OK && r.status==503 && !queued);fail_begin=false;
    r=request("/theme.css");assert(web_static_handler(&r)==ESP_OK && queued==1 && !send_count);
    r=request("/empty.js");assert(web_static_handler(&r)==ESP_OK && queued==2 && !send_count);
    r=request("/");assert(web_static_handler(&r)==ESP_OK && queued==2 && complete_count==1);
    assert(strstr(body,"queue full"));
    run_worker();assert(!queued && complete_count==3 && shutdown_count==3);
    fail_complete=true;r=request("/");web_static_handler(&r);run_worker();assert(complete_count==4);
    fail_complete=false;end_lifecycle();quiesce_regressions();
    puts("PASS static workers: startup rollback, bounded dispatch, path/read/send guards, atomic admission, queued/inflight/completion drain, timeout retry, fail-closed activation and restart");
    return 0;
}
