#include <assert.h>
#include <stdbool.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define ERR_OK 0
#define ERR_MEM (-1)
#define pdMS_TO_TICKS(value) (value)

struct tcp_pcb { struct tcp_pcb *next; };
struct tcpip_callback_msg { void (*function)(void *); void *argument; };
static struct tcp_pcb *tcp_active_pcbs, *tcp_tw_pcbs;
static int tcpip_callbackmsg_trycallback(struct tcpip_callback_msg *message);
static void vTaskDelay(unsigned ticks);

// Unmodified declarations, tcp_snapshot() and sample_tcp() from the diagnostic
// target. The runner saves their exact source fragment beside each executable.
#include "probe-production.inc"

static struct tcp_pcb active_nodes[130], timewait_nodes[130];
static struct tcpip_callback_msg message;
static struct tcpip_callback_msg *queued[4];
static unsigned queue_count, enqueue_calls, delays, callback_at, scenarios;
static bool submit_failure;

static void require(bool condition, const char *marker) {
    if (!condition) {
        fprintf(stderr, "SEMANTIC_FAILURE:%s:\n", marker);
        exit(80);
    }
}

static void complete_queued(void) {
    require(queue_count != 0, "callback_must_have_been_queued");
    struct tcpip_callback_msg *next = queued[0];
    memmove(queued, queued + 1, (--queue_count) * sizeof(queued[0]));
    next->function(next->argument);
}

static int tcpip_callbackmsg_trycallback(struct tcpip_callback_msg *next) {
    require(next == &message, "one_preallocated_callback_message");
    ++enqueue_calls;
    if (submit_failure) return ERR_MEM;
    // Like lwIP's static message API, allow a duplicate pointer to be posted.
    // The actual sampling state machine must prevent that second enqueue.
    require(queue_count < 4, "bounded_test_queue");
    queued[queue_count++] = next;
    return ERR_OK;
}

static void vTaskDelay(unsigned ticks) {
    require(ticks == pdMS_TO_TICKS(10), "sampling_uses_converted_ten_ms_ticks");
    ++delays;
    if (callback_at && delays == callback_at) complete_queued();
}

static void list(struct tcp_pcb *nodes, unsigned count, bool cyclic,
                 struct tcp_pcb **head) {
    assert(count < 130);
    for (unsigned i = 0; i < count; ++i)
        nodes[i].next = i + 1 < count ? &nodes[i + 1] : cyclic ? nodes : NULL;
    *head = count ? nodes : NULL;
}

static void reset(void) {
    atomic_store(&s_tcp_query_done, false);
    atomic_store(&s_tcp_query_inflight, false);
    s_active_pcbs = s_timewait_pcbs = 0;
    tcp_active_pcbs = tcp_tw_pcbs = NULL;
    message = (struct tcpip_callback_msg){.function = tcp_snapshot};
    s_tcp_query = &message;
    queue_count = enqueue_calls = delays = callback_at = 0;
    submit_failure = false;
    ++scenarios;
}

static void normal_counts(unsigned active, unsigned timewait) {
    reset();
    list(active_nodes, active, false, &tcp_active_pcbs);
    list(timewait_nodes, timewait, false, &tcp_tw_pcbs);
    callback_at = 1;
    require(sample_tcp(), "completed_sample_reports_success");
    require(s_active_pcbs == active && s_timewait_pcbs == timewait &&
            enqueue_calls == 1 && delays == 1 && !queue_count &&
            atomic_load(&s_tcp_query_done) && !atomic_load(&s_tcp_query_inflight),
            "completed_sample_reports_actual_counts");
}

static void timeout_ownership(void) {
    reset();
    list(active_nodes, 3, false, &tcp_active_pcbs);
    list(timewait_nodes, 2, false, &tcp_tw_pcbs);
    require(!sample_tcp(), "timeout_must_not_report_success");
    require(delays == 200 && !atomic_load(&s_tcp_query_done) && queue_count == 1,
            "timeout_really_waited_for_uncompleted_callback");
    require(atomic_load(&s_tcp_query_inflight), "timeout_keeps_query_inflight");
    require(!sample_tcp(), "pending_sample_cannot_succeed");
    require(enqueue_calls == 1 && delays == 200 && queue_count == 1,
            "pending_query_cannot_reenqueue");

    // The old callback finally completes after its caller's deadline.
    complete_queued();
    require(s_active_pcbs == 3 && s_timewait_pcbs == 2 &&
            atomic_load(&s_tcp_query_done) && !atomic_load(&s_tcp_query_inflight),
            "late_old_callback_releases_its_claim");
    list(active_nodes, 7, false, &tcp_active_pcbs);
    list(timewait_nodes, 1, false, &tcp_tw_pcbs);
    callback_at = delays + 1;
    require(sample_tcp(), "genuinely_new_callback_can_succeed");
    require(enqueue_calls == 2 && delays == 201 && !queue_count &&
            s_active_pcbs == 7 && s_timewait_pcbs == 1,
            "new_sample_waits_for_new_callback_and_counts");
}

static void old_completion_cannot_pass_new_timeout(void) {
    reset();
    require(!sample_tcp(), "first_uncompleted_sample_times_out");
    complete_queued();
    require(atomic_load(&s_tcp_query_done), "old_completion_is_present");
    require(!sample_tcp(), "old_completion_cannot_pass_new_timeout");
    require(enqueue_calls == 2 && delays == 400 && queue_count == 1 &&
            !atomic_load(&s_tcp_query_done) && atomic_load(&s_tcp_query_inflight),
            "new_timeout_keeps_its_own_pending_callback");
    complete_queued();
}

static void submission_retry(void) {
    reset();
    submit_failure = true;
    require(!sample_tcp() && !atomic_load(&s_tcp_query_inflight) &&
            !atomic_load(&s_tcp_query_done) && !queue_count && !delays && enqueue_calls == 1,
            "submit_failure_releases_claim_without_fake_completion");
    submit_failure = false;
    list(active_nodes, 4, false, &tcp_active_pcbs);
    callback_at = 1;
    require(sample_tcp() && enqueue_calls == 2 && delays == 1 && s_active_pcbs == 4,
            "submit_failure_allows_real_retry");
}

static void missing_message_retry(void) {
    reset();
    s_tcp_query = NULL;
    require(!sample_tcp() && !enqueue_calls && !delays &&
            !atomic_load(&s_tcp_query_done) && !atomic_load(&s_tcp_query_inflight),
            "missing_message_releases_claim");
    s_tcp_query = &message;
    callback_at = 1;
    require(sample_tcp() && enqueue_calls == 1 && delays == 1,
            "missing_message_allows_real_retry");
}

static void bounded_list(unsigned active, unsigned timewait, bool cyclic_active,
                         bool cyclic_timewait) {
    reset();
    list(active_nodes, active, cyclic_active, &tcp_active_pcbs);
    list(timewait_nodes, timewait, cyclic_timewait, &tcp_tw_pcbs);
    callback_at = 1;
    require(!sample_tcp(), "cyclic_or_over_limit_list_cannot_pass");
    require((s_active_pcbs == 128 || s_timewait_pcbs == 128) &&
            delays == 1 && enqueue_calls == 1 && !queue_count &&
            atomic_load(&s_tcp_query_done) && !atomic_load(&s_tcp_query_inflight),
            "invalid_list_callback_is_bounded_and_releases_claim");
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "ownership")) {
        timeout_ownership();
        puts("PASS TCP probe ownership interleaving");
        return 0;
    }
    normal_counts(0, 0);
    normal_counts(3, 2);
    normal_counts(127, 127);
    timeout_ownership();
    old_completion_cannot_pass_new_timeout();
    submission_retry();
    missing_message_retry();
    bounded_list(1, 0, true, false);
    bounded_list(0, 1, false, true);
    bounded_list(128, 0, false, false);
    bounded_list(0, 129, false, false);
    bounded_list(129, 0, false, false);
    printf("PASS CYD TCP probe: %u scenarios; actual atomic sampling functions, normal counts, retained timeout ownership, no second enqueue, late completion/new sample, submit and missing-message retry, cyclic/over-limit bounds\n", scenarios);
    return 0;
}
