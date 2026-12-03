// QEMU UART commands reach a dedicated owner, never an HTTPD callback.
#include <inttypes.h>
#include <stdio.h>
#include <stdatomic.h>
#include "board_config.h"
#include "esp_heap_caps.h"
#include "esp_http_server.h"
#include "esp_rom_serial_output.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lwip/sockets.h"
#include "lwip/tcpip.h"
#include "lwip/priv/tcp_priv.h"
#include "native_health.h"
#include "native_web_transport.h"
#include "web_service.h"

static native_state_t *s_fixture_state;
static TaskHandle_t s_owner;
static httpd_handle_t s_live_server;
static unsigned s_sequence, s_starts, s_stops;
static atomic_uint s_async_requests;
static bool s_fail_stop_once;
static unsigned s_injected_stop_failures;
static esp_err_t (*s_tls_open)(httpd_handle_t server, int socket);
static struct tcpip_callback_msg *s_tcp_query;
static atomic_bool s_tcp_query_done;
static atomic_bool s_tcp_query_inflight;
static unsigned s_active_pcbs, s_timewait_pcbs;

static void tcp_snapshot(void *argument) {
    (void)argument;
    unsigned active = 0, timewait = 0;
    for (struct tcp_pcb *p = tcp_active_pcbs; p && active < 128U; p = p->next) ++active;
    for (struct tcp_pcb *p = tcp_tw_pcbs; p && timewait < 128U; p = p->next) ++timewait;
    s_active_pcbs = active;
    s_timewait_pcbs = timewait;
    atomic_store(&s_tcp_query_done, true);
    atomic_store(&s_tcp_query_inflight, false);
}

static bool sample_tcp(void) {
    bool idle = false;
    if (!atomic_compare_exchange_strong(&s_tcp_query_inflight, &idle, true)) return false;
    atomic_store(&s_tcp_query_done, false);
    if (!s_tcp_query || tcpip_callbackmsg_trycallback(s_tcp_query) != ERR_OK) {
        atomic_store(&s_tcp_query_inflight, false);
        return false;
    }
    for (unsigned i = 0; i < 200U &&
         (!atomic_load(&s_tcp_query_done) || atomic_load(&s_tcp_query_inflight)); ++i)
        vTaskDelay(pdMS_TO_TICKS(10));
    return atomic_load(&s_tcp_query_done) && !atomic_load(&s_tcp_query_inflight) &&
        s_active_pcbs < 128U && s_timewait_pcbs < 128U;
}

esp_err_t __real_web_service_start(native_state_t *state);
esp_err_t __real_httpd_start(httpd_handle_t *server, const httpd_config_t *config);
esp_err_t __real_httpd_stop(httpd_handle_t server);
esp_err_t __real_httpd_req_async_handler_begin(httpd_req_t *request, httpd_req_t **copy);
esp_err_t __real_httpd_req_async_handler_complete(httpd_req_t *request);
esp_err_t __real_web_static_quiesce(void);

esp_err_t __wrap_web_static_quiesce(void) {
    unsigned entered = atomic_load(&s_async_requests);
    esp_err_t result = __real_web_static_quiesce();
    unsigned remaining = atomic_load(&s_async_requests);
    printf("CYD_HTTPD_STATIC_QUIESCE {\"entered_async\":%u,\"result\":%d,\"exit_async\":%u}\n",
           entered, (int)result, remaining);
    fflush(stdout);
    return result;
}

esp_err_t __wrap_httpd_req_async_handler_begin(httpd_req_t *request, httpd_req_t **copy) {
    esp_err_t result = __real_httpd_req_async_handler_begin(request, copy);
    if (result == ESP_OK) atomic_fetch_add(&s_async_requests, 1);
    return result;
}

esp_err_t __wrap_httpd_req_async_handler_complete(httpd_req_t *request) {
    // The pinned SDK frees a non-NULL request before its control-wake result.
    esp_err_t result = __real_httpd_req_async_handler_complete(request);
    if (request) atomic_fetch_sub(&s_async_requests, 1);
    return result;
}

static esp_err_t trace_tls_open(httpd_handle_t server, int socket) {
    int64_t started = esp_timer_get_time();
    esp_err_t result = s_tls_open(server, socket);
    // Observe AFTER the original deadline decision; never print keys or payload.
    printf("CYD_HTTPD_TLS_OPEN {\"result\":%d,\"elapsed_us\":%" PRIi64 "}\n",
           (int)result, esp_timer_get_time() - started);
    fflush(stdout);
    return result;
}

esp_err_t __wrap_httpd_start(httpd_handle_t *server, const httpd_config_t *config) {
    httpd_config_t observed = *config;
    s_tls_open = config->open_fn;
    if (s_tls_open) observed.open_fn = trace_tls_open;
    esp_err_t result = __real_httpd_start(server, &observed);
    if (result == ESP_OK) { s_live_server = *server; ++s_starts; }
    return result;
}

esp_err_t __wrap_httpd_stop(httpd_handle_t server) {
    if (s_fail_stop_once) {
        s_fail_stop_once = false;
        ++s_injected_stop_failures;
        return ESP_FAIL; // Explicit control, before entering real SDK shutdown.
    }
    esp_err_t result = __real_httpd_stop(server);
    if (result == ESP_OK) { s_live_server = NULL; ++s_stops; }
    return result;
}

static unsigned open_sockets(void) {
    unsigned count = 0;
    for (int fd = LWIP_SOCKET_OFFSET; fd < LWIP_SOCKET_OFFSET + CONFIG_LWIP_MAX_SOCKETS; ++fd) {
        int type = 0;
        socklen_t size = sizeof(type);
        if (getsockopt(fd, SOL_SOCKET, SO_TYPE, &type, &size) == 0) ++count;
    }
    return count;
}

static void snapshot(const char *phase, esp_err_t result) {
    bool tcp_ok = sample_tcp();
    multi_heap_info_t internal;
    heap_caps_get_info(&internal, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
    native_health_snapshot_t health = native_health_snapshot();
    size_t clients = 5;
    int fds[5];
    if (!s_live_server || httpd_get_client_list(s_live_server, &clients, fds) != ESP_OK) clients = 0;
    printf("CYD_HTTPD_LIFECYCLE {\"sequence\":%u,\"phase\":\"%s\",\"result\":%d,"
           "\"starts\":%u,\"stops\":%u,\"injected_stop_failures\":%u,\"live\":%s,\"secure\":%s,\"clients\":%u,"
           "\"sockets\":%u,\"tasks\":%u,\"async_requests\":%u,\"free_internal\":%u,\"largest_internal\":%u,"
           "\"allocated_blocks\":%u,\"tcp_sample_ok\":%s,\"tcp_active\":%u,\"tcp_timewait\":%u,"
           "\"allocation_failures\":%" PRIu32 ",\"uptime_us\":%" PRIi64 "}\n",
           ++s_sequence, phase, (int)result, s_starts, s_stops, s_injected_stop_failures,
           s_live_server ? "true" : "false", native_web_transport_secure() ? "true" : "false",
           (unsigned)clients, open_sockets(), (unsigned)uxTaskGetNumberOfTasks(), atomic_load(&s_async_requests),
           (unsigned)internal.total_free_bytes, (unsigned)internal.largest_free_block,
           (unsigned)internal.allocated_blocks, tcp_ok ? "true" : "false",
           tcp_ok ? s_active_pcbs : 0U, tcp_ok ? s_timewait_pcbs : 0U,
           health.faults.allocation_failures, esp_timer_get_time());
    fflush(stdout);
}

static void lifecycle_owner(void *argument) {
    (void)argument;
    // One fixture-owned message reused through every start/stop cycle.
    s_tcp_query = tcpip_callbackmsg_new(tcp_snapshot, NULL);
    // Let startup and the SDK idle tasks reclaim their initial temporary owners.
    vTaskDelay(pdMS_TO_TICKS(250));
    snapshot("ready", ESP_OK);
    for (;;) {
        uint8_t command;
        if (esp_rom_output_rx_one_char(&command) != 0) {
            // Host control is not a realtime workload. Keep this diagnostic
            // poll out of the tight TLS handshake budget on the other CPU.
            vTaskDelay(pdMS_TO_TICKS(50));
            continue;
        }
        esp_err_t result;
        switch (command) {
        case 'P': snapshot("snapshot", ESP_OK); break;
        case 'S':
            result = web_service_stop();
            vTaskDelay(pdMS_TO_TICKS(250));
            snapshot("stopped", result);
            break;
        case 'F':
            s_fail_stop_once = true;
            result = web_service_stop();
            s_fail_stop_once = false; // An earlier cleanup failure must not arm a later stop.
            vTaskDelay(pdMS_TO_TICKS(250));
            snapshot("stop-failed", result);
            break;
        case 'R':
            printf("CYD_HTTPD_OWNER_STACK {\"phase\":\"before-start\",\"allocated_bytes\":%u,\"minimum_free_bytes\":%u}\n",
                   (unsigned)BOARD_TASK_STACK_NETWORK, (unsigned)uxTaskGetStackHighWaterMark(NULL));
            result = __real_web_service_start(s_fixture_state);
            printf("CYD_HTTPD_OWNER_STACK {\"phase\":\"after-start\",\"allocated_bytes\":%u,\"minimum_free_bytes\":%u}\n",
                   (unsigned)BOARD_TASK_STACK_NETWORK, (unsigned)uxTaskGetStackHighWaterMark(NULL));
            vTaskDelay(pdMS_TO_TICKS(250));
            snapshot("started", result);
            break;
        default: break;
        }
    }
}

esp_err_t __wrap_web_service_start(native_state_t *state) {
    esp_err_t result = __real_web_service_start(state);
    if (result != ESP_OK || s_owner) return result;
    s_fixture_state = state;
    // TLS bundle validation runs on the caller. Match the real startup owner
    // instead of introducing a smaller diagnostic-only stack budget.
    if (xTaskCreate(lifecycle_owner, "httpd_test", BOARD_TASK_STACK_NETWORK, NULL, 2, &s_owner) != pdPASS)
        return ESP_ERR_NO_MEM;
    return ESP_OK;
}
