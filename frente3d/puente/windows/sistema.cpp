// Lo que la simulación le pide a Windows, con las rutas en UTF-8 y las relativas adentro de los datos: lo que en Linux hace sim/aislar.cpp con "--wrap".
// GPL-3.0-or-later. Parte de 7k-moderno.
#include <windows.h>		// el de esta carpeta, que declara las sim_ de Windows

#include <stdio.h>
#include <string.h>
#include <string>
#include <sys/stat.h>
#include <io.h>

extern std::string carpeta_datos, carpeta_config, carpeta_idiomas;
void sim_falla(const char *formato, ...) __attribute__((noreturn));

bool es_absoluta(const char *ruta)
{
	return ruta && (ruta[0] == '/' || ruta[0] == '\\' || (ruta[0] && ruta[1] == ':'));
}

// Lo que no sea UTF-8 se toma en el juego de letras de esa PC
static std::wstring en_ancho(const std::string &texto)
{
	for( UINT juego : { (UINT) CP_UTF8, (UINT) CP_ACP } )
	{
		DWORD opcion = juego == CP_UTF8 ? MB_ERR_INVALID_CHARS : 0;
		int largo = MultiByteToWideChar(juego, opcion, texto.c_str(), -1, NULL, 0);
		if( largo <= 0 )
			continue;
		std::wstring res(largo, 0);
		MultiByteToWideChar(juego, opcion, texto.c_str(), -1, &res[0], largo);
		res.resize(largo-1);
		return res;
	}
	return std::wstring();
}

static std::string en_utf8(const wchar_t *texto)
{
	int largo = WideCharToMultiByte(CP_UTF8, 0, texto, -1, NULL, 0, NULL, NULL);
	std::string res(largo > 0 ? largo : 1, 0);
	WideCharToMultiByte(CP_UTF8, 0, texto, -1, &res[0], largo, NULL, NULL);
	res.resize(res.size()-1);
	return res;
}

static std::wstring en_datos(const char *ruta)
{
	return en_ancho(!ruta ? std::string() : es_absoluta(ruta) ? std::string(ruta) : carpeta_datos + ruta);
}

// La ruta entera, con "/", sin ".." y sin la barra del final. Vacía si no se puede saber
std::string ruta_entera(const char *ruta)
{
	std::wstring ancha = en_ancho(ruta);
	DWORD largo = GetFullPathNameW(ancha.c_str(), 0, NULL, NULL);
	if( !largo )
		return "";
	std::wstring entera(largo, 0);
	entera.resize(GetFullPathNameW(ancha.c_str(), largo, &entera[0], NULL));
	std::string res = en_utf8(entera.c_str());
	for( char &c : res )
		if( c == '\\' )
			c = '/';
	while( res.size() > 3 && res[res.size()-1] == '/' )
		res.resize(res.size()-1);
	return res;
}

FILE *sim_fopen(const char *ruta, const char *modo)
{
	return _wfopen(en_datos(ruta).c_str(), en_ancho(modo).c_str());
}

int sim_access(const char *ruta, int modo)
{
	return _waccess(en_datos(ruta).c_str(), modo & 6);		// el 1, si se puede ejecutar, en Windows cierra el programa
}

int sim_stat(const char *ruta, struct stat *dato)
{
	std::wstring ancha = en_datos(ruta);
	while( ancha.size() > 3 && (ancha[ancha.size()-1] == '/' || ancha[ancha.size()-1] == '\\') )		// con la barra del final, dice que no está
		ancha.resize(ancha.size()-1);
	return wstat(ancha.c_str(), dato);
}

int sim_mkdir(const char *ruta, int)
{
	return CreateDirectoryW(en_datos(ruta).c_str(), NULL) ? 0 : -1;
}

int sim_remove(const char *ruta)
{
	return DeleteFileW(en_datos(ruta).c_str()) ? 0 : -1;
}

int sim_rename(const char *de, const char *a)
{
	return sim_MoveFileEx(de, a, MOVEFILE_REPLACE_EXISTING) ? 0 : -1;
}

BOOL sim_MoveFileEx(const char *de, const char *a, DWORD como)
{
	return MoveFileExW(en_datos(de).c_str(), en_datos(a).c_str(), como);
}

BOOL sim_CreateDirectory(const char *ruta, void *)
{
	return CreateDirectoryW(en_datos(ruta).c_str(), NULL);
}

static void pasar(const WIN32_FIND_DATAW &de, WIN32_FIND_DATAA *a)
{
	memset(a, 0, sizeof(*a));
	a->dwFileAttributes = de.dwFileAttributes;
	a->ftCreationTime = de.ftCreationTime;
	a->ftLastAccessTime = de.ftLastAccessTime;
	a->ftLastWriteTime = de.ftLastWriteTime;
	a->nFileSizeHigh = de.nFileSizeHigh;
	a->nFileSizeLow = de.nFileSizeLow;
	strncpy(a->cFileName, en_utf8(de.cFileName).c_str(), sizeof(a->cFileName)-1);
}

HANDLE sim_FindFirstFile(const char *cuales, WIN32_FIND_DATAA *dato)
{
	WIN32_FIND_DATAW ancho;
	HANDLE res = FindFirstFileW(en_datos(cuales).c_str(), &ancho);
	if( res != INVALID_HANDLE_VALUE )
		pasar(ancho, dato);
	return res;
}

BOOL sim_FindNextFile(HANDLE busca, WIN32_FIND_DATAA *dato)
{
	WIN32_FIND_DATAW ancho;
	if( !FindNextFileW(busca, &ancho) )
		return FALSE;
	pasar(ancho, dato);
	return TRUE;
}

// ------------------------------------------------------------------ entorno y final, como en sim/aislar.cpp

char *sim_getenv(const char *nombre)
{
	static char ingles[] = "en";
	if( !strcmp(nombre, "SKDATA") )
		return const_cast<char *>(carpeta_datos.c_str());
	if( !strcmp(nombre, "SKCONFIG") )
		return const_cast<char *>(carpeta_config.c_str());
	if( !strcmp(nombre, "SKLOCALE") )
		return const_cast<char *>(carpeta_idiomas.c_str());
	if( !strcmp(nombre, "SKMESSAGES") )
		return ingles;
	return !strcmp(nombre, "SKDEBUG") ? getenv(nombre) : NULL;
}

void sim_abort()
{
	sim_falla("el juego llamó a abort()");
}

// Los objetos globales de esta biblioteca no se destruyen al salir (ver sim/aislar.cpp). En mingw se anotan con atexit(), y windows.mk la cambia por ésta al enlazar
extern "C" int __wrap_atexit(void (*)(void)) { return 0; }
