#pragma once
#include <stdlib.h>

/* Observe allocation lifetimes in production objects; the adapter itself calls
 * the real CRT allocator. No firmware allocation hook is compiled or linked. */
void *platform_calloc(size_t count, size_t size);
void platform_free(void *pointer);
#define calloc platform_calloc
#define free platform_free
