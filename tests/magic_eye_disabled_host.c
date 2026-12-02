#include "magic_eye_service.h"
#include <assert.h>
int main(void) {
    assert(magic_eye_service_init(320,240)==ESP_OK);
    assert(!magic_eye_service_supported() && !magic_eye_service_enabled());
    assert(magic_eye_service_set_enabled(true)==ESP_ERR_NOT_SUPPORTED);
    assert(magic_eye_service_set_enabled(false)==ESP_OK);
    magic_eye_service_update_peak(32768);
    magic_eye_service_update_pcm(NULL,100,16,2);
    assert(magic_eye_service_frame(50,true)==0);
    return 0;
}
