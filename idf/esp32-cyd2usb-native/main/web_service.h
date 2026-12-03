#pragma once

#include "esp_err.h"
#include "native_state.h"

esp_err_t web_service_start(native_state_t *state);

// Trusted lifecycle owner only, outside HTTPD and its static workers. Stops
// admission, drains async work, joins HTTPD, then releases server resources.
// Failure retains ownership for a later retry; concurrent lifecycle calls fail.
// This does not stop audio, cancel committed reboots, or erase provisioning.
esp_err_t web_service_stop(void);

