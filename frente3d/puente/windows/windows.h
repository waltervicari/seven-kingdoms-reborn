// El de Windows, y después lo que las reglas le piden con una ruta: relativa es adentro de los datos, y en UTF-8. Ver sistema.cpp. GPL-3.0-or-later. Parte de 7k-moderno.
#ifndef SK_WINDOWS_H
#define SK_WINDOWS_H
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include_next <windows.h>

HANDLE sim_FindFirstFile(const char *cuales, WIN32_FIND_DATAA *dato);
BOOL   sim_FindNextFile(HANDLE busca, WIN32_FIND_DATAA *dato);
BOOL   sim_CreateDirectory(const char *ruta, void *);
BOOL   sim_MoveFileEx(const char *de, const char *a, DWORD como);

#undef FindFirstFile
#undef FindNextFile
#undef CreateDirectory
#define FindFirstFile sim_FindFirstFile
#define FindNextFile sim_FindNextFile
#define CreateDirectory sim_CreateDirectory
#define MoveFileExA sim_MoveFileEx
#endif
