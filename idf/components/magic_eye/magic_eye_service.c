#include "magic_eye_service.h"
#include <stdatomic.h>
#include "nvs.h"

static atomic_bool s_enabled;
static atomic_bool s_supported;
static atomic_uint s_peak;
/* The envelope belongs exclusively to the display task. */
static magic_eye_meter_t s_meter;

esp_err_t magic_eye_service_init(unsigned width, unsigned height) {
    atomic_store(&s_supported,magic_eye_supported(width,height));
    atomic_store(&s_enabled,false);
    atomic_store(&s_peak,0);
    s_meter.envelope=0;
    nvs_handle_t handle;
    esp_err_t err=nvs_open("display",NVS_READONLY,&handle);
    if (err == ESP_ERR_NVS_NOT_FOUND) return ESP_OK;
    if (err != ESP_OK) return err;
    uint8_t value=0;
    err=nvs_get_u8(handle,"magic_eye",&value);
    nvs_close(handle);
    if (err == ESP_ERR_NVS_NOT_FOUND) return ESP_OK;
    if (err == ESP_OK) atomic_store(&s_enabled,value == 1 && atomic_load(&s_supported));
    return err;
}
bool magic_eye_service_supported(void) { return atomic_load(&s_supported); }
bool magic_eye_service_enabled(void) { return atomic_load(&s_enabled); }
esp_err_t magic_eye_service_set_enabled(bool enabled) {
    if (enabled && !magic_eye_service_supported()) return ESP_ERR_NOT_SUPPORTED;
    nvs_handle_t handle;
    esp_err_t err=nvs_open("display",NVS_READWRITE,&handle);
    if (err != ESP_OK) return err;
    err=nvs_set_u8(handle,"magic_eye",enabled ? 1 : 0);
    if (err == ESP_OK) err=nvs_commit(handle);
    nvs_close(handle);
    if (err == ESP_OK) {
        atomic_store(&s_peak,0);
        atomic_store(&s_enabled,enabled);
    }
    return err;
}
void magic_eye_service_update_peak(uint16_t peak) {
    if (!magic_eye_service_enabled()) return;
    if (peak > 32768U) peak=32768U;
    unsigned previous=atomic_load(&s_peak);
    while (previous < peak &&
           !atomic_compare_exchange_weak(&s_peak,&previous,(unsigned)peak)) {}
}
void magic_eye_service_update_pcm(const uint8_t *pcm, size_t bytes,
                                   unsigned bits, unsigned channels) {
    if (!magic_eye_service_enabled()) return;
    magic_eye_service_update_peak(magic_eye_pcm_peak(pcm,bytes,bits,channels));
}
unsigned magic_eye_service_frame(unsigned elapsed_ms, bool playing) {
    unsigned peak=atomic_exchange(&s_peak,0);
    if (!magic_eye_service_enabled() || !playing) {
        s_meter.envelope=0;
        return 0;
    }
    return magic_eye_meter_step(&s_meter,(uint16_t)peak,elapsed_ms);
}
