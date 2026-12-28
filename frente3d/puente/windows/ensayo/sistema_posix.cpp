// Lo de ../sistema.cpp y lo del Windows de mentira, hecho con Linux, para el ensayo. Las rutas llegan con las barras de Windows. GPL-3.0-or-later. Parte de 7k-moderno.
#include <windows.h>		// el de ../, que declara las sim_

#include <dirent.h>
#include <errno.h>
#include <glob.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

extern std::string carpeta_datos, carpeta_config, carpeta_idiomas;
void sim_falla(const char *formato, ...) __attribute__((noreturn));

bool es_absoluta(const char *ruta) { return ruta && (ruta[0] == '/' || ruta[0] == '\\'); }

std::string ruta_entera(const char *ruta)
{
	char *real = realpath(ruta, NULL);
	std::string res = real ? real : "";
	free(real);
	return res;
}

static std::string va(const char *ruta)
{
	std::string res = es_absoluta(ruta) ? ruta : carpeta_datos + ruta;
	for( char &c : res )
		if( c == '\\' )
			c = '/';
	return res;
}

FILE *sim_fopen(const char *ruta, const char *modo) { return fopen(va(ruta).c_str(), modo); }
int sim_access(const char *ruta, int modo) { return access(va(ruta).c_str(), modo); }
int sim_stat(const char *ruta, struct stat *dato) { return stat(va(ruta).c_str(), dato); }
int sim_mkdir(const char *ruta, int) { return mkdir(va(ruta).c_str(), 0777); }
int sim_remove(const char *ruta) { return remove(va(ruta).c_str()); }
int sim_rename(const char *de, const char *a) { return rename(va(de).c_str(), va(a).c_str()); }
BOOL sim_MoveFileEx(const char *de, const char *a, DWORD) { return !sim_rename(de, a); }
BOOL sim_CreateDirectory(const char *ruta, void *) { return !sim_mkdir(ruta, 0); }
void sim_abort() { sim_falla("el juego llamó a abort()"); }

char *sim_getenv(const char *nombre)
{
	static char ingles[] = "en";
	return !strcmp(nombre, "SKDATA") ? &carpeta_datos[0] : !strcmp(nombre, "SKCONFIG") ? &carpeta_config[0] : !strcmp(nombre, "SKLOCALE") ? &carpeta_idiomas[0]
		: !strcmp(nombre, "SKMESSAGES") ? ingles : NULL;
}

struct Busca { glob_t hay; size_t va; };

BOOL sim_FindNextFile(HANDLE h, WIN32_FIND_DATAA *dato)
{
	Busca *b = (Busca *) h;
	if( b->va >= b->hay.gl_pathc )
		return FALSE;
	const char *ruta = b->hay.gl_pathv[b->va++];
	struct stat s;
	memset(dato, 0, sizeof(*dato));
	if( !stat(ruta, &s) )
		dato->nFileSizeLow = s.st_size;
	strncpy(dato->cFileName, strrchr(ruta, '/')+1, sizeof(dato->cFileName)-1);
	return TRUE;
}

HANDLE sim_FindFirstFile(const char *cuales, WIN32_FIND_DATAA *dato)
{
	Busca *b = new Busca();
	if( !glob(va(cuales).c_str(), 0, NULL, &b->hay) && sim_FindNextFile(b, dato) )
		return b;
	delete b;
	return INVALID_HANDLE_VALUE;
}

BOOL FindClose(HANDLE h)
{
	if( h != INVALID_HANDLE_VALUE )
		delete (Busca *) h;
	return TRUE;
}

DWORD GetLastError() { return errno == EEXIST ? ERROR_ALREADY_EXISTS : 0; }
BOOL FileTimeToLocalFileTime(const FILETIME *de, FILETIME *a) { *a = *de; return TRUE; }
BOOL FileTimeToSystemTime(const FILETIME *, SYSTEMTIME *a) { memset(a, 0, sizeof(*a)); return TRUE; }
BOOL SystemTimeToFileTime(const SYSTEMTIME *, FILETIME *a) { memset(a, 0, sizeof(*a)); return TRUE; }
void GetSystemTime(SYSTEMTIME *a) { memset(a, 0, sizeof(*a)); }
void GetSystemTimeAsFileTime(FILETIME *a) { a->dwLowDateTime = a->dwHighDateTime = 0; }
void OutputDebugStringA(LPCSTR texto) { fputs(texto, stderr); }
DWORD GetTickCount() { return 0; }

extern "C" int __wrap___cxa_atexit(void (*)(void *), void *, void *) { return 0; }
