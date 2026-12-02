#ifndef YORADIO_MAGIC_EYE_H
#define YORADIO_MAGIC_EYE_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#define MAGIC_EYE_MIN_SIZE 32
#define MAGIC_EYE_MAX_SIZE 128
/* Portable, allocation-free 6E5C renderer. RGB565 is host byte order.
 * Sizes outside 32..128 and out-of-range rows/pixels produce black. */
bool magic_eye_supported(unsigned width, unsigned height);
uint16_t magic_eye_pixel(unsigned size, unsigned x, unsigned y, unsigned level);
void magic_eye_row(uint16_t *row, unsigned size, unsigned y, unsigned level);
/* Interleaved signed little-endian PCM16, including unaligned buffers.
 * Incomplete frames and other PCM formats are ignored. */
uint16_t magic_eye_pcm_peak(const uint8_t *pcm, size_t bytes,
                            unsigned bits, unsigned channels);
typedef struct { uint16_t envelope; } magic_eye_meter_t;
/* Fast attack, ~350 ms release, square-root loudness; PCM peak 0..32768. */
unsigned magic_eye_meter_step(magic_eye_meter_t *meter, uint16_t peak,
                              unsigned elapsed_ms);
#ifdef __cplusplus
}
#endif
#endif
