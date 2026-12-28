#pragma once
#include <unistd.h>
static inline int _chdir(const char *ruta) { return chdir(ruta); }
