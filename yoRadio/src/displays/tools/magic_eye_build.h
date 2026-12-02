#pragma once
#include "../../core/options.h"
/* Set YORADIO_MAGIC_EYE=0 in myoptions.h to omit the feature even on TFTs.
 * OLED/grayscale, character and dummy displays always compile it out. */
#ifndef YORADIO_MAGIC_EYE
#define YORADIO_MAGIC_EYE 1
#endif
#if YORADIO_MAGIC_EYE && (DSP_MODEL==DSP_ST7735 || DSP_MODEL==DSP_ST7789 || \
    DSP_MODEL==DSP_ILI9341 || DSP_MODEL==DSP_GC9106 || DSP_MODEL==DSP_ILI9225 || \
    DSP_MODEL==DSP_ST7789_240 || DSP_MODEL==DSP_ST7796 || DSP_MODEL==DSP_GC9A01A || \
    DSP_MODEL==DSP_ILI9488 || DSP_MODEL==DSP_ILI9486 || DSP_MODEL==DSP_ST7789_76 || \
    DSP_MODEL==DSP_ST7789_170)
#define YORADIO_MAGIC_EYE_AVAILABLE 1
#else
#define YORADIO_MAGIC_EYE_AVAILABLE 0
#endif
