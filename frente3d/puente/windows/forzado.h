// Entra solo, antes que nada, en cada archivo del juego y de sim/. GPL-3.0-or-later. Parte de 7k-moderno.
//
// Hace lo de "--wrap" en Linux (ver sim/aislar.cpp), pero con nombres del preprocesador: en Windows varias de éstas son otra función por dentro, y el enlazador no
// las reconocería. Las cabeceras van antes, para que lo que declaran no cambie de nombre.
#pragma once
#include <algorithm>
#include <functional>
#include <map>
#include <memory>
#include <set>
#include <string>
#include <vector>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <direct.h>
#include <io.h>
#include <sys/stat.h>
#include <unistd.h>

FILE *sim_fopen(const char *ruta, const char *modo);
int   sim_access(const char *ruta, int modo);
int   sim_stat(const char *ruta, struct stat *dato);
int   sim_mkdir(const char *ruta, int modo=0);
int   sim_remove(const char *ruta);
int   sim_rename(const char *de, const char *a);		// pisa al que esté, como en Linux
char *sim_getenv(const char *nombre);
void  sim_abort() __attribute__((noreturn));
#ifdef _WIN32
inline ssize_t getline(char **renglon, size_t *lugar, FILE *f)		// Windows no la tiene
{
	size_t n = 0;
	for( int letra; (letra = fgetc(f)) != EOF; )
	{
		if( n+2 > *lugar )
			*renglon = (char *) realloc(*renglon, *lugar = *lugar*2 + 128);
		(*renglon)[n++] = letra;
		(*renglon)[n] = 0;
		if( letra == '\n' )
			break;
	}
	return n ? (ssize_t) n : -1;
}
#endif
inline int sim_chdir(const char *) { return 0; }

#define fopen(...)	sim_fopen(__VA_ARGS__)
#define access(...)	sim_access(__VA_ARGS__)
#define stat(...)	sim_stat(__VA_ARGS__)
#define mkdir(...)	sim_mkdir(__VA_ARGS__)
#define remove(...)	sim_remove(__VA_ARGS__)
#define rename(...)	sim_rename(__VA_ARGS__)
#define getenv(...)	sim_getenv(__VA_ARGS__)
#define _chdir(...)	sim_chdir(__VA_ARGS__)
#define abort()		sim_abort()
#define malloc(n)	calloc(1, n)		// ver memoria.cpp
