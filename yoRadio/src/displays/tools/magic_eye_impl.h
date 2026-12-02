#include "magic_eye.h"

/* Squared distances keep the pixel loop integer-only and avoid a radius LUT. */
/* tan(half opening) Q12: shadow closes from 104 degrees, then overlaps to -8 degrees. */
static const int16_t half_opening[101] = {
    5243,5138,5037,4937,4840,4745,4653,4562,4473,4386,4301,4218,
    4136,4056,3978,3901,3825,3751,3678,3606,3536,3466,3398,3331,
    3265,3200,3136,3073,3011,2950,2889,2830,2771,2713,2656,2599,
    2544,2488,2434,2380,2327,2274,2222,2171,2120,2069,2019,1970,
    1920,1872,1824,1776,1729,1682,1635,1589,1543,1497,1452,1407,
    1363,1318,1274,1230,1187,1144,1101,1058,1015,973,931,889,
    847,805,764,722,681,640,599,558,517,477,436,396,
    355,315,275,235,195,154,114,74,34,-6,-46,-86,
    -126,-166,-206,-246,-286,
};

bool magic_eye_supported(unsigned w, unsigned h) {
    return w >= MAGIC_EYE_MIN_SIZE && h >= MAGIC_EYE_MIN_SIZE;
}

static bool geometry(unsigned size, unsigned x, unsigned y, unsigned level,
                     int *dx, int *dy, unsigned *radius, bool *shadow, bool *overlap) {
    if (size < MAGIC_EYE_MIN_SIZE || size > MAGIC_EYE_MAX_SIZE ||
        x >= size || y >= size) return false;
    *dx = (int)((x * 128U + 64U) / size) - 64;
    *dy = (int)((y * 128U + 64U) / size) - 64;
    unsigned ax = (unsigned)(*dx < 0 ? -*dx : *dx);
    unsigned ay = (unsigned)(*dy < 0 ? -*dy : *dy);
    *radius = ax*ax + ay*ay;
    if (level > 100U) level = 100U;
    const int opening=half_opening[level];
    const unsigned tangent=(unsigned)(opening < 0 ? -opening : opening);
    const bool sector=*dy > 0 && (ax << 12) <= (unsigned)*dy*tangent;
    *shadow=sector && opening >= 0;
    *overlap=sector && opening < 0;
    return true;
}

static uint16_t rgb(unsigned r, unsigned g, unsigned b) {
    return (uint16_t)(((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3));
}

uint16_t magic_eye_pixel(unsigned size, unsigned x, unsigned y, unsigned level) {
    int dx, dy;
    unsigned r;
    bool shadow,overlap;
    if (!geometry(size,x,y,level,&dx,&dy,&r,&shadow,&overlap) || r > 3600U) return 0;
    if (r < 400U) return rgb(3, (unsigned)(14 - (dy+20)/5), 5);
    if (r < 441U) return rgb(12,65,22);
    if (r <= 3025U) {
        if (shadow) return rgb(2,8,3);
        if (overlap) return rgb(120,255,150);
        unsigned g = r < 2025U ? 242U : 242U - (r-2025U)*150U/1000U;
        unsigned red = r < 1600U ? 38U : 24U;
        /* Both horizontal beams join the centre disc; no gap at either end. */
        if (dy == 0) return rgb(4,40,10);
        if (dy == -1 || dy == 1) g = g * 3U / 4U;
        /* The original glass reflection, confined to its upper arc. */
        if (dy < -20 && dx < 35 && r >= 2304U && r <= 2500U)
            return rgb(83,250,103);
        return rgb(red,g,48);
    }
    return rgb(2, r < 3481U ? 20U : 8U, 4);
}

void magic_eye_row(uint16_t *row, unsigned size, unsigned y, unsigned level) {
    if (!row || size > MAGIC_EYE_MAX_SIZE) return;
    for (unsigned x=0; x<size; ++x) row[x]=magic_eye_pixel(size,x,y,level);
}

uint16_t magic_eye_pcm_peak(const uint8_t *pcm, size_t bytes,
                            unsigned bits, unsigned channels) {
    if (!pcm || bits != 16U || channels == 0U || channels > 8U) return 0;
    bytes -= bytes % (channels * 2U);
    uint16_t peak=0;
    for (size_t i=0; i<bytes; i+=2) {
        unsigned raw=(unsigned)pcm[i] | ((unsigned)pcm[i+1] << 8);
        unsigned magnitude=raw >= 32768U ? 65536U-raw : raw;
        if (magnitude > peak) peak=(uint16_t)magnitude;
    }
    return peak;
}

static uint32_t isqrt(uint32_t n) {
    uint32_t result=0, bit=1UL<<30;
    while (bit > n) bit >>= 2;
    while (bit) {
        if (n >= result+bit) { n-=result+bit; result=(result>>1)+bit; }
        else result >>= 1;
        bit >>= 2;
    }
    return result;
}

unsigned magic_eye_meter_step(magic_eye_meter_t *meter, uint16_t peak,
                              unsigned elapsed_ms) {
    if (!meter) return 0;
    if (peak > 32768U) peak=32768U;
    if (peak >= meter->envelope) meter->envelope=peak;
    else if (elapsed_ms) {
        if (elapsed_ms > 1000U) elapsed_ms=1000U;
        unsigned drop=((unsigned)meter->envelope*elapsed_ms)/(350U+elapsed_ms);
        if (!drop && meter->envelope) drop=1;
        unsigned next=(unsigned)meter->envelope-drop;
        meter->envelope=(uint16_t)(next < peak ? peak : next);
    }
    return (unsigned)((isqrt((uint32_t)meter->envelope*32768U)*100U)/32768U);
}
