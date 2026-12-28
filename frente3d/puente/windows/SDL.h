// Lo que las cabeceras del juego nombran de SDL, para compilar las reglas sin SDL: ninguna la llama. Los números, en Windows, ya están en el orden de los archivos.
// GPL-3.0-or-later. Parte de 7k-moderno.
#pragma once
#include <stdint.h>

struct SDL_Color { uint8_t r, g, b, a; };
struct SDL_Surface { int w, h, pitch; void *pixels; };
struct SDL_Window;
struct SDL_Renderer;
struct SDL_Texture;
extern "C" int SDL_SaveBMP(SDL_Surface *, const char *);		// no está: si una regla la usara, no enlaza
#define SDL_WINDOWPOS_UNDEFINED		0x1FFF0000

static inline uint16_t SDL_SwapLE16(uint16_t n) { return n; }
static inline uint32_t SDL_SwapLE32(uint32_t n) { return n; }
static inline float SDL_SwapFloatLE(float n) { return n; }
