// Aísla al juego del programa que lo aloja. GPL-3.0-or-later.
//
// El juego se escribió para ser el dueño del proceso: cambia de carpeta, lee variables de entorno, abre
// ventanas y termina el programa cuando algo sale mal. Adentro de Godot nada de eso puede pasar. Acá se
// reemplazan esas llamadas al enlazar (-Wl,--wrap, la lista está en el Makefile), sin tocar juego/.
//
// Dos archivos del juego se reemplazan enteros: Error (OERROR.cpp), que termina el programa, y lo que se le
// pide al sistema por SDL (SysSDL.cpp), porque la biblioteca se enlaza sin SDL.
#include "interno.h"

#include <ALL.h>
#include <LocaleRes.h>
#include <OERROR.h>
#include <OMISC.h>
#include <OSYS.h>

#ifndef USE_WINDOWS
#include <glob.h>
#endif
#include <limits.h>
#include <new>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>

std::string carpeta_datos, carpeta_config, carpeta_idiomas;

#ifndef USE_WINDOWS		// en Windows, windows/sistema.cpp

bool es_absoluta(const char *ruta) { return ruta && ruta[0] == '/'; }

std::string ruta_entera(const char *ruta)
{
	char *real = realpath(ruta, NULL);
	std::string res = real ? real : "";
	free(real);
	return res;
}

// ------------------------------------------------------------------ archivos
//
// La carpeta actual es del proceso entero, y Godot la cambia por su cuenta desde otros hilos. El juego cree
// que se mudó a la de datos; en realidad cada ruta relativa se completa al usarla.

static const char *en_datos(const char *ruta)
{
	static char completa[2][PATH_MAX];		// dos: rename() usa dos rutas a la vez
	static int turno;

	if( !ruta || ruta[0] == '/' )
		return ruta;
	turno = !turno;
	snprintf(completa[turno], PATH_MAX, "%s%s", carpeta_datos.c_str(), ruta);
	return completa[turno];
}

extern "C" {

FILE *__real_fopen(const char *ruta, const char *modo);
FILE *__wrap_fopen(const char *ruta, const char *modo) { return __real_fopen(en_datos(ruta), modo); }

int __real_access(const char *ruta, int modo);
int __wrap_access(const char *ruta, int modo) { return __real_access(en_datos(ruta), modo); }

int __real_stat(const char *ruta, struct stat *dato);
int __wrap_stat(const char *ruta, struct stat *dato) { return __real_stat(en_datos(ruta), dato); }

int __real_mkdir(const char *ruta, mode_t modo);
int __wrap_mkdir(const char *ruta, mode_t modo) { return __real_mkdir(en_datos(ruta), modo); }

int __real_remove(const char *ruta);
int __wrap_remove(const char *ruta) { return __real_remove(en_datos(ruta)); }

int __real_rename(const char *de, const char *a);
int __wrap_rename(const char *de, const char *a) { return __real_rename(en_datos(de), en_datos(a)); }

int __real_glob(const char *patron, int opciones, int (*fallo)(const char *, int), glob_t *res);
int __wrap_glob(const char *patron, int opciones, int (*fallo)(const char *, int), glob_t *res)
{
	return __real_glob(en_datos(patron), opciones, fallo, res);
}

int __wrap_chdir(const char *) { return 0; }

// ------------------------------------------------------------------ entorno

char *__real_getenv(const char *nombre);
char *__wrap_getenv(const char *nombre)
{
	if( !strcmp(nombre, "SKDATA") )
		return const_cast<char *>(carpeta_datos.c_str());
	if( !strcmp(nombre, "SKCONFIG") )
		return const_cast<char *>(carpeta_config.c_str());
	if( !strcmp(nombre, "SKLOCALE") )
		return const_cast<char *>(carpeta_idiomas.c_str());
	if( !strcmp(nombre, "SKMESSAGES") )		// el idioma lo dice quien empieza la partida (elegir_idioma, sim.cpp)
		return const_cast<char *>("en");
	if( !strcmp(nombre, "SKDEBUG") )
		return __real_getenv(nombre);
	return NULL;
}

// ------------------------------------------------------------------ final del programa

void __wrap_abort(void) { sim_falla("el juego llamó a abort()"); }
void __wrap__Exit(int codigo) { sim_falla("el juego quiso terminar el programa con %d", codigo); }

// Los objetos globales del juego no se destruyen al salir: en ese orden el mapa se libera antes que los
// edificios que tiene encima (ver quit_program, en OERROR.cpp) y el programa se cae después de terminar bien.
int __wrap___cxa_atexit(void (*)(void *), void *, void *) { return 0; }

}	// extern "C"

#endif

// ------------------------------------------------------------------ lo que se le pide al sistema, en lugar de SysSDL.cpp

unsigned long Misc::get_time()		// en milisegundos y desde 0, como SDL_GetTicks()
{
	static timespec inicio;
	timespec ahora;
	clock_gettime(CLOCK_MONOTONIC, &ahora);
	if( !inicio.tv_sec )
		inicio = ahora;
	return uint32_t((ahora.tv_sec - inicio.tv_sec)*1000 + (ahora.tv_nsec - inicio.tv_nsec)/1000000);
}

void Sys::set_pref_dir() { dir_config[0] = 0; }		// la carpeta la dice quien empieza la partida (SKCONFIG)

int LocaleRes::set_sdl_language() { return 0; }		// y el idioma también (SKMESSAGES)

void Sys::show_error_dialog(const char *formato, ...)
{
	char texto[500];
	va_list args;
	va_start(args, formato);
	vsnprintf(texto, sizeof(texto), formato, args);
	va_end(args);
	sim_aviso("%s", texto);
}

// ------------------------------------------------------------------ Error, en lugar de OERROR.cpp

static void sin_memoria()
{
	err.mem();
}

Error::Error()
{
	std::set_new_handler(sin_memoria);
	extra_handler = NULL;
}

void Error::internal(char *msg, const char *archivo, int renglon)
{
	sim_falla("error interno en %s:%d%s%s", archivo, renglon, msg ? ": " : "", msg ? msg : "");
}

void Error::mem()
{
	sim_falla("no hay memoria");
}

void Error::run(const char *formato, ...)
{
	char texto[500];
	va_list args;
	va_start(args, formato);
	vsnprintf(texto, sizeof(texto), formato, args);
	va_end(args);
	sim_falla("%s", texto);
}

void Error::msg(const char *formato, ...)		// en el original tampoco termina el programa
{
	char texto[500];
	va_list args;
	va_start(args, formato);
	vsnprintf(texto, sizeof(texto), formato, args);
	va_end(args);
	sim_aviso("%s", texto);
}
