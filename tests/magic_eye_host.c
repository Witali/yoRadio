#include "magic_eye_service.h"
#include "nvs.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static bool saved, fail_write;
static uint8_t stored;
esp_err_t nvs_open(const char *ns,int mode,nvs_handle_t *h) {
    assert(strcmp(ns,"display")==0); *h=1;
    return mode==NVS_READONLY && !saved ? ESP_ERR_NVS_NOT_FOUND : ESP_OK;
}
esp_err_t nvs_get_u8(nvs_handle_t h,const char *key,uint8_t *v) {
    assert(h==1 && strcmp(key,"magic_eye")==0); *v=stored; return ESP_OK;
}
esp_err_t nvs_set_u8(nvs_handle_t h,const char *key,uint8_t v) {
    assert(h==1 && strcmp(key,"magic_eye")==0);
    if(fail_write) return ESP_FAIL;
    stored=v; return ESP_OK;
}
esp_err_t nvs_commit(nvs_handle_t h) { assert(h==1); saved=true; return ESP_OK; }
void nvs_close(nvs_handle_t h) { assert(h==1); }

static void image(const char *directory,unsigned size,unsigned level,bool unused) {
    char name[512];
    snprintf(name,sizeof(name),"%s/eye-%u-%u-%s.ppm",directory,size,level,unused?"unused":"rgb");
    FILE *f=fopen(name,"wb"); assert(f);
    fprintf(f,"P6\n%u %u\n255\n",size,size);
    for(unsigned y=0;y<size;++y) for(unsigned x=0;x<size;++x) {
        uint16_t c=magic_eye_pixel(size,x,y,level);
        uint8_t p[3]={(uint8_t)(((c>>11)&31)*255/31),
            (uint8_t)(((c>>5)&63)*255/63),(uint8_t)((c&31)*255/31)};
        assert(fwrite(p,1,3,f)==3);
    }
    assert(fclose(f)==0);
}
int main(int argc,char **argv) {
    assert(magic_eye_supported(72,40) && magic_eye_supported(320,240));
    assert(!magic_eye_supported(16,2) && !magic_eye_supported(128,31));
    assert(magic_eye_pixel(129,0,0,100)==0);
    assert(magic_eye_pixel(128,128,0,100)==0);
    assert(magic_eye_pixel(32,0,32,100)==0);
    for(unsigned size=32;size<=128;++size) {
        unsigned previous=0;
        for(unsigned level=0;level<=100;++level) {
            unsigned lit=0;
            struct { uint16_t before,row[128],after; } buffer={0};
            buffer.before=0x1234; buffer.after=0xabcd;
            for(unsigned y=0;y<size;++y) {
                magic_eye_row(buffer.row,size,y,level);
                for(unsigned x=0;x<size;++x) {
                    assert(buffer.row[x]==magic_eye_pixel(size,x,y,level));
                    lit+=((buffer.row[x]>>5)&63U) > 20U;
                }
            }
            assert(buffer.before==0x1234 && buffer.after==0xabcd);
            assert(lit>=previous && lit>0); previous=lit;
            assert(((magic_eye_pixel(size,size/2,size/2,level)>>5)&63U) < 10U);
        }
    }
    // Strong signals overlap below the central electrode; the overlap is brighter.
    assert(((magic_eye_pixel(128,64,104,100)>>11)&31U) >
           ((magic_eye_pixel(128,72,104,100)>>11)&31U));
    assert(((magic_eye_pixel(128,64,104,92)>>5)&63U) < 10U);
    const uint8_t pcm[]={0x11,0x00,0x80,0xff,0x7f,0x01,0x00,0xff,0xff,0x22};
    assert(magic_eye_pcm_peak(pcm+1,8,16,2)==32768);
    assert(magic_eye_pcm_peak(pcm+5,4,16,1)==1);
    assert(magic_eye_pcm_peak(pcm+1,3,16,2)==0);
    assert(magic_eye_pcm_peak(pcm,10,24,1)==0);
    assert(magic_eye_pcm_peak(NULL,10,16,1)==0);
    assert(magic_eye_pcm_peak(pcm,10,16,0)==0);
    magic_eye_meter_t meter={0};
    assert(magic_eye_meter_step(&meter,32768,50)==100);
    unsigned last=100;
    for(unsigned n=0;n<500;++n) {
        unsigned level=magic_eye_meter_step(&meter,0,50);
        assert(level<=last); last=level;
    }
    assert(last==0);
    assert(magic_eye_service_init(72,40)==ESP_OK);
    assert(!magic_eye_service_enabled() && magic_eye_service_supported());
    magic_eye_service_update_peak(32768);
    assert(magic_eye_service_frame(50,true)==0);
    fail_write=true;
    assert(magic_eye_service_set_enabled(true)==ESP_FAIL);
    assert(!magic_eye_service_enabled());
    fail_write=false;
    assert(magic_eye_service_set_enabled(true)==ESP_OK);
    assert(magic_eye_service_init(72,40)==ESP_OK && magic_eye_service_enabled());
    magic_eye_service_update_pcm(pcm+1,8,16,2);
    magic_eye_service_update_peak(10); // strongest chunk survives until next frame
    assert(magic_eye_service_frame(50,true)==100);
    assert(magic_eye_service_frame(50,true)<100);
    assert(magic_eye_service_frame(50,false)==0);
    assert(magic_eye_service_init(16,2)==ESP_OK);
    assert(!magic_eye_service_enabled() && !magic_eye_service_supported());
    assert(magic_eye_service_set_enabled(true)==ESP_ERR_NOT_SUPPORTED);
    if(argc==2) for(unsigned level=0;level<=100;level+=50) {
        image(argv[1],128,level,false);
    }
    puts("PASS: 97 sizes, 101 levels, guard bytes, PCM16 edges, release, NVS/default/capability checks");
    return 0;
}
