#pragma once

#include "esp_http_server.h"

// Lifecycle calls are serialized by the web-service owner. Activate once after
// startup; quiesce closes admission until abort/start, including after timeout.
esp_err_t web_static_start(void);
void web_static_activate(void);
// Drain admitted handlers, queued requests and workers before SDK HTTPD stop.
// Timeout retains all resources for retry. This bounds local polling only.
esp_err_t web_static_quiesce(void);
// Startup rollback or after successful quiesce AND SDK HTTPD join. Live owners
// prevent cleanup; this never force-deletes a task holding an async request.
void web_static_abort(void);
esp_err_t web_static_handler(httpd_req_t *request);
