#pragma once
#include "magic_eye.h"
#include "esp_err.h"
#include "sdkconfig.h"
#if CONFIG_YORADIO_MAGIC_EYE
/* Call once after NVS init, before starting display/audio/web tasks. */
esp_err_t magic_eye_service_init(unsigned width, unsigned height);
bool magic_eye_service_supported(void);
bool magic_eye_service_enabled(void);
esp_err_t magic_eye_service_set_enabled(bool enabled);
void magic_eye_service_update_peak(uint16_t peak);
void magic_eye_service_update_pcm(const uint8_t *pcm, size_t bytes,
                                   unsigned bits, unsigned channels);
unsigned magic_eye_service_frame(unsigned elapsed_ms, bool playing);

#else
static inline esp_err_t magic_eye_service_init(unsigned w,unsigned h) { (void)w; (void)h; return ESP_OK; }
static inline bool magic_eye_service_supported(void) { return false; }
static inline bool magic_eye_service_enabled(void) { return false; }
static inline esp_err_t magic_eye_service_set_enabled(bool enabled) { return enabled ? ESP_ERR_NOT_SUPPORTED : ESP_OK; }
static inline void magic_eye_service_update_peak(uint16_t peak) { (void)peak; }
static inline void magic_eye_service_update_pcm(const uint8_t *pcm,size_t bytes,unsigned bits,unsigned channels) {
    (void)pcm; (void)bytes; (void)bits; (void)channels;
}
static inline unsigned magic_eye_service_frame(unsigned elapsed,bool playing) { (void)elapsed; (void)playing; return 0; }
#endif
