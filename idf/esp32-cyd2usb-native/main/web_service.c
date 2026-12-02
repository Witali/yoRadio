#include "web_service.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "audio_service.h"
#include "esp_check.h"
#include "esp_http_server.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "native_audio_output.h"
#include "magic_eye_service.h"
#include "network_service.h"

static const char *const TAG = "web";
static native_state_t *s_state;

static esp_err_t status_handler(httpd_req_t *request) {
    native_state_t state;
    native_state_snapshot(s_state, &state);
    const char *mode = "starting";
    if (state.network_mode == NATIVE_NETWORK_CLIENT) mode = "client";
    if (state.network_mode == NATIVE_NETWORK_ACCESS_POINT) mode = "ap";
    if (state.network_mode == NATIVE_NETWORK_ERROR) mode = "error";
    char body[384];
    snprintf(body, sizeof(body),
             "{\"firmware\":\"esp-idf-native\",\"arduino\":false,"
             "\"network\":\"%s\",\"audio\":%s,\"station\":\"%s\","
             "\"format\":\"%s\",\"volume\":%u,\"balance\":%d}",
             mode, state.audio_running ? "true" : "false", state.station,
             state.stream_format, native_audio_output_get_volume(),
             native_audio_output_get_balance());
    httpd_resp_set_type(request, "application/json; charset=utf-8");
    httpd_resp_set_hdr(request, "Cache-Control", "no-store");
    return httpd_resp_sendstr(request, body);
}

static esp_err_t reconnect_handler(httpd_req_t *request) {
    esp_err_t result = network_service_retry_client();
    if (result != ESP_OK) {
        httpd_resp_send_err(request, HTTPD_500_INTERNAL_SERVER_ERROR,
                            "No saved client configuration");
        return result;
    }
    httpd_resp_set_type(request, "application/json");
    return httpd_resp_sendstr(request, "{\"reconnecting\":true}");
}

static native_codec_t parse_codec(httpd_req_t *request) {
    char query[80];
    char value[16];
    if (httpd_req_get_url_query_str(request, query, sizeof(query)) == ESP_OK &&
        httpd_query_key_value(query, "codec", value, sizeof(value)) == ESP_OK) {
        if (strcasecmp(value, "mp3") == 0) return NATIVE_CODEC_MP3;
        if (strcasecmp(value, "aac") == 0) return NATIVE_CODEC_AAC;
        if (strcasecmp(value, "flac") == 0) return NATIVE_CODEC_FLAC;
        if (strcasecmp(value, "ogg") == 0 ||
            strcasecmp(value, "opus") == 0 ||
            strcasecmp(value, "vorbis") == 0) return NATIVE_CODEC_OGG;
    }
    return NATIVE_CODEC_AUTO;
}

static esp_err_t play_handler(httpd_req_t *request) {
    if (request->content_len <= 0 || request->content_len >= 512) {
        return httpd_resp_send_err(request, HTTPD_400_BAD_REQUEST,
                                   "Body must contain a stream URL");
    }
    char url[512];
    size_t total = 0;
    while (total < (size_t)request->content_len) {
        int received = httpd_req_recv(request, url + total,
                                      request->content_len - total);
        if (received <= 0) return ESP_FAIL;
        total += received;
    }
    url[total] = '\0';
    esp_err_t result = audio_service_play(url, parse_codec(request));
    if (result != ESP_OK) {
        return httpd_resp_send_err(request, HTTPD_400_BAD_REQUEST,
                                   "Invalid stream URL");
    }
    httpd_resp_set_type(request, "application/json");
    return httpd_resp_sendstr(request, "{\"playing\":true}");
}

static esp_err_t stop_handler(httpd_req_t *request) {
    audio_service_stop();
    httpd_resp_set_type(request, "application/json");
    return httpd_resp_sendstr(request, "{\"playing\":false}");
}

static esp_err_t settings_handler(httpd_req_t *request) {
    if (request->method == HTTP_POST) {
        char query[96];
        char value[16];
        if (httpd_req_get_url_query_str(request, query, sizeof(query)) != ESP_OK) {
            return httpd_resp_send_err(request, HTTPD_400_BAD_REQUEST,
                                       "Missing settings query");
        }

        if (httpd_query_key_value(query,"magic_eye",value,sizeof(value))==ESP_OK) {
            if(strcmp(value,"0")!=0 && strcmp(value,"1")!=0)
                return httpd_resp_send_err(request,HTTPD_400_BAD_REQUEST,"magic_eye must be 0 or 1");
            if(magic_eye_service_set_enabled(value[0]=='1')!=ESP_OK)
                return httpd_resp_send_err(request,HTTPD_500_INTERNAL_SERVER_ERROR,"Cannot save visualizer setting");
        }
        if (httpd_query_key_value(query, "volume", value, sizeof(value)) == ESP_OK) {
            unsigned long volume = strtoul(value, NULL, 10);
            if (volume > 254U) volume = 254U;
            native_audio_output_set_volume((uint8_t)volume);
        }
        if (httpd_query_key_value(query, "balance", value, sizeof(value)) == ESP_OK) {
            long balance = strtol(value, NULL, 10);
            if (balance < -16) balance = -16;
            if (balance > 16) balance = 16;
            native_audio_output_set_balance((int8_t)balance);
        }
    }


    char body[128];
    snprintf(body,sizeof(body),"{\"volume\":%u,\"balance\":%d,\"magic_eye\":%s,\"magic_eye_supported\":%s}",
             native_audio_output_get_volume(),native_audio_output_get_balance(),
             magic_eye_service_enabled() ? "true" : "false",
             magic_eye_service_supported() ? "true" : "false");
    httpd_resp_set_type(request, "application/json; charset=utf-8");
    httpd_resp_set_hdr(request, "Cache-Control", "no-store");
    return httpd_resp_sendstr(request, body);
}


static esp_err_t visualizer_handler(httpd_req_t *request) {
    httpd_resp_set_type(request,"text/html; charset=utf-8");
    httpd_resp_set_hdr(request,"Cache-Control","no-store");
    return httpd_resp_sendstr(request,
        "<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'>"
        "<title>yoRadio visualizer</title><h1>Magic eye (6E5C)</h1>"
        "<label><input type=checkbox id=eye disabled> Enable audio visualization</label>"
        "<p id=status>Loading settings...</p><script>"
        "const eye=document.getElementById('eye'),status=document.getElementById('status');"
        "async function sync(url,method='GET'){const r=await fetch(url,{method,cache:'no-store'});"
        "if(!r.ok)throw Error('Settings could not be saved');const s=await r.json();"
        "eye.checked=s.magic_eye;eye.disabled=!s.magic_eye_supported;"
        "status.textContent=s.magic_eye_supported?'Saved. The lamp appears during playback.':'Display unavailable';}"
        "eye.onchange=async()=>{eye.disabled=true;try{await sync('/api/native/settings?magic_eye='+(eye.checked?1:0),'POST')}"
        "catch(e){status.textContent=e.message;eye.disabled=false;}};"
        "sync('/api/native/settings').catch(e=>status.textContent=e.message);</script>");
}

static const char *content_type(const char *path) {
    if (strstr(path, ".html")) return "text/html; charset=utf-8";
    if (strstr(path, ".css")) return "text/css; charset=utf-8";
    if (strstr(path, ".js")) return "application/javascript; charset=utf-8";
    if (strstr(path, ".svg")) return "image/svg+xml";
    if (strstr(path, ".png")) return "image/png";
    if (strstr(path, ".ico")) return "image/x-icon";
    return "application/octet-stream";
}

static esp_err_t static_handler(httpd_req_t *request) {
    char uri[160];
    const char *query = strchr(request->uri, '?');
    size_t uri_len = query ? (size_t)(query - request->uri)
                           : strlen(request->uri);
    if (uri_len >= sizeof(uri) || strstr(request->uri, "..")) {
        return httpd_resp_send_err(request, HTTPD_400_BAD_REQUEST,
                                   "Invalid path");
    }
    memcpy(uri, request->uri, uri_len);
    uri[uri_len] = '\0';
    if (strcmp(uri, "/") == 0) strcpy(uri, "/player.html");

    char path[224];
    snprintf(path, sizeof(path), "/spiffs/www%s", uri);
    FILE *file = fopen(path, "rb");
    bool gzip = false;
    if (!file) {
        strlcat(path, ".gz", sizeof(path));
        file = fopen(path, "rb");
        gzip = file != NULL;
    }
    if (!file) {
        return httpd_resp_send_err(request, HTTPD_404_NOT_FOUND,
                                   "WebUI file not found");
    }
    httpd_resp_set_type(request, content_type(uri));
    httpd_resp_set_hdr(request, "Cache-Control", "no-cache");
    if (gzip) httpd_resp_set_hdr(request, "Content-Encoding", "gzip");
    char chunk[2048];
    size_t count;
    while ((count = fread(chunk, 1, sizeof(chunk), file)) > 0) {
        if (httpd_resp_send_chunk(request, chunk, count) != ESP_OK) {
            fclose(file);
            httpd_resp_sendstr_chunk(request, NULL);
            return ESP_FAIL;
        }
    }
    fclose(file);
    return httpd_resp_send_chunk(request, NULL, 0);
}

esp_err_t web_service_start(native_state_t *state) {
    s_state = state;
    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    config.stack_size = 6144;
    config.max_open_sockets = 4;
    config.lru_purge_enable = true;
    config.uri_match_fn = httpd_uri_match_wildcard;
    httpd_handle_t server = NULL;
    ESP_RETURN_ON_ERROR(httpd_start(&server, &config), TAG,
                        "HTTP server start failed");
    httpd_uri_t status = {
        .uri = "/api/native/status",
        .method = HTTP_GET,
        .handler = status_handler,
    };
    httpd_uri_t reconnect = {
        .uri = "/api/native/reconnect",
        .method = HTTP_POST,
        .handler = reconnect_handler,
    };
    httpd_uri_t play = {
        .uri = "/api/native/play*",
        .method = HTTP_POST,
        .handler = play_handler,
    };
    httpd_uri_t stop = {
        .uri = "/api/native/stop",
        .method = HTTP_POST,
        .handler = stop_handler,
    };
    httpd_uri_t settings_get = {
        .uri = "/api/native/settings",
        .method = HTTP_GET,
        .handler = settings_handler,
    };
    httpd_uri_t settings_post = {
        .uri = "/api/native/settings*",
        .method = HTTP_POST,
        .handler = settings_handler,
    };
    httpd_uri_t visualizer = {
        .uri="/api/native/visualizer", .method=HTTP_GET, .handler=visualizer_handler,
    };
    httpd_uri_t files = {
        .uri = "/*",
        .method = HTTP_GET,
        .handler = static_handler,
    };
    ESP_RETURN_ON_ERROR(httpd_register_uri_handler(server, &status), TAG,
                        "Status route registration failed");
    ESP_RETURN_ON_ERROR(httpd_register_uri_handler(server, &reconnect), TAG,
                        "Reconnect route registration failed");
    ESP_RETURN_ON_ERROR(httpd_register_uri_handler(server, &play), TAG,
                        "Play route registration failed");
    ESP_RETURN_ON_ERROR(httpd_register_uri_handler(server, &stop), TAG,
                        "Stop route registration failed");
    ESP_RETURN_ON_ERROR(httpd_register_uri_handler(server, &settings_get), TAG,
                        "Settings GET route registration failed");
    ESP_RETURN_ON_ERROR(httpd_register_uri_handler(server, &settings_post), TAG,
                        "Settings POST route registration failed");
    ESP_RETURN_ON_ERROR(httpd_register_uri_handler(server, &visualizer), TAG,
                        "Visualizer route registration failed");
    ESP_RETURN_ON_ERROR(httpd_register_uri_handler(server, &files), TAG,
                        "Static route registration failed");
    if (state->lock && xSemaphoreTake(state->lock, pdMS_TO_TICKS(100))) {
        state->web_ready = true;
        xSemaphoreGive(state->lock);
    }
    ESP_LOGI(TAG, "Native HTTP server started");
    return ESP_OK;
}
