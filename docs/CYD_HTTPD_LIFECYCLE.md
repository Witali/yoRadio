# CYD HTTPD stop and restart

`web_service_stop()` is an internal API for a trusted lifecycle owner outside
HTTPD and its static-file workers. The public `/api/native/stop` route still
stops audio. Server stop neither erases provisioning nor cancels a committed
reboot. Concurrent start/stop calls return `ESP_ERR_INVALID_STATE`.

## Ownership and retry

The owner clears `web_ready` and deactivates upload, OTA and Wi-Fi provisioning
handlers. Other synchronous HTTP handlers can still run until SDK join;
they are not covered by a new global mutation-admission gate. The owner then:

1. Closes WebSocket producer admission and drains admitted callbacks. HTTPD
   finishes any already-started frame and sends Close 1001 to current peers.
   New upgrades and application commands are rejected while closing; peer
   Close/control traffic can finish the handshake.
2. Quiesces static-file admission. A single atomic admission/count word covers
   handlers before async allocation, queued requests, workers and completion.
   An async request remains owned until `httpd_req_async_handler_complete`
   returns. In the pinned SDK that call frees the request even when its final
   control-socket wake reports failure; it must never be retried.
3. Calls SDK `httpd_stop` only after async owners have drained. A successful join
   clears the live SDK handle immediately. Any remaining module reset uses an
   opaque identity and never calls the SDK through that freed handle.
4. Releases the TLS transport bundle, idle static workers/queue and idle reboot
   worker, then permits a fresh start. Boot identity remains stable throughout
   server restarts within the same firmware boot.

A failed phase retains the resources it still owns. Stop may be retried;
start remains rejected until cleanup finishes. A pending reboot reservation
can retain its worker after HTTPD has joined. The separate cancellation fix
captures a notification target under the reservation lock only while pending,
preventing a late cancellation notification to an idle worker already deleted
by cleanup.

The graceful phase waits for queued HTTPD work as well as producer drainage.
If a queued callback has not returned, timeout retains ownership. After a
completed Close sweep, a peer that does not answer within the grace polls can
be removed by SDK transport cleanup; that fallback is not a healthy WebSocket
closure. Normal peers exchange Close frames before transport shutdown, following
[RFC 6455](https://www.rfc-editor.org/rfc/rfc6455.html#section-7.1.2).

## Bounds and scope

The producer, graceful-close and static-drain loops each have their own maximum
of 50 local `vTaskDelay(pdMS_TO_TICKS(10))` waits. These are local polling limits,
not an end-to-end 500 ms deadline. The pinned ESP-IDF v6.0.2
[`httpd_stop`](https://github.com/espressif/esp-idf/blob/7101770dc6db2667b3c477cc31365dd1acd6db4e/components/esp_http_server/src/httpd_main.c)
waits for `THREAD_STOPPED` without a deadline. Arbitrarily blocked synchronous
handlers can therefore still delay server join. Host command duration also
includes scheduling, grace/drain, diagnostic cleanup and sampling.

The [QEMU evidence and reproduction instructions](../tests/results/cyd-httpd-lifecycle-20261203/README.md)
separate full-server stop/restart from the earlier producer-only Stop test.
The diagnostic full application uses classic dual-core ESP32, continuous DAC,
RTC placement off and OpenETH. Audio stays idle. A diagnostic owner task, one
TCPIP callback message and UART observations are additional test instrumentation,
so its absolute heap figures are not production RAM margins. The initial owner
had a 4096-byte stack; a later TLS restart exposed its overflow. The corrected
fixture uses the existing `BOARD_TASK_STACK_NETWORK` budget of 6144 bytes, like
the real startup caller, and records observed stack high-water around restart.
The failed run is retained separately; the earlier accepted three-cycle runs
still refer to their original 4096-byte diagnostic image. Observed high-water
does not establish worst-case or physical stack margin.
Production task/core bindings, watchdogs, TCP MSL and the 3-second TLS handshake
budget remain unchanged.

This campaign does not replace the earlier 13-build source epoch, three-output
TLS/audio evidence, RTC runtime tests, or physical Wi-Fi/audio/OTA/sleep-wake
acceptance. No physical board is used.
