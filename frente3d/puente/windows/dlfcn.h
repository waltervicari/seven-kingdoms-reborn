// Para el programa de prueba (prueba/probar_sim.cpp), que abre la biblioteca como en Linux. GPL-3.0-or-later. Parte de 7k-moderno.
#pragma once
#include <windows.h>
#include <stdio.h>
#define RTLD_NOW 0
#define RTLD_LOCAL 0
#define RTLD_NODELETE 0
static inline void *dlopen(const char *ruta, int)
{
	wchar_t ancha[4096];
	return MultiByteToWideChar(CP_UTF8, 0, ruta, -1, ancha, 4096) ? (void *) LoadLibraryW(ancha) : nullptr;
}
static inline void *dlsym(void *lib, const char *nombre) { return (void *) GetProcAddress((HMODULE) lib, nombre); }
static inline const char *dlerror() { static char s[40]; snprintf(s, sizeof(s), "error %lu de Windows", GetLastError()); return s; }
