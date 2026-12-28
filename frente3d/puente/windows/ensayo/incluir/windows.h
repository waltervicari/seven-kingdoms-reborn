// Un Windows de mentira, con lo poco que usan las reglas, para el ensayo en Linux (ver ../LEEME.md). GPL-3.0-or-later. Parte de 7k-moderno.
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <wchar.h>
#include <time.h>

typedef uint32_t DWORD, UINT;
typedef int32_t  LONG;
typedef uint16_t WORD;
typedef int BOOL;
typedef void *HANDLE;
typedef const char *LPCSTR;
typedef const wchar_t *LPCWSTR;
struct FILETIME { DWORD dwLowDateTime, dwHighDateTime; };
struct SYSTEMTIME { WORD wYear, wMonth, wDayOfWeek, wDay, wHour, wMinute, wSecond, wMilliseconds; };
struct WIN32_FIND_DATAA { DWORD dwFileAttributes; FILETIME ftCreationTime, ftLastAccessTime, ftLastWriteTime; DWORD nFileSizeHigh, nFileSizeLow; char cFileName[260]; };
struct WIN32_FIND_DATAW { DWORD dwFileAttributes; FILETIME ftCreationTime, ftLastAccessTime, ftLastWriteTime; DWORD nFileSizeHigh, nFileSizeLow; wchar_t cFileName[260]; };
typedef WIN32_FIND_DATAA WIN32_FIND_DATA;
#define TRUE 1
#define FALSE 0
#define INVALID_HANDLE_VALUE ((HANDLE) (intptr_t) -1)
#define ERROR_ALREADY_EXISTS 183
#define MOVEFILE_REPLACE_EXISTING 1
#define CP_ACP 0
#define CP_UTF8 65001
#define MB_ERR_INVALID_CHARS 8

extern "C" {
DWORD  GetLastError();
DWORD  GetTickCount();
BOOL   FindClose(HANDLE);
BOOL   FileTimeToLocalFileTime(const FILETIME *, FILETIME *);
BOOL   FileTimeToSystemTime(const FILETIME *, SYSTEMTIME *);
BOOL   SystemTimeToFileTime(const SYSTEMTIME *, FILETIME *);
void   GetSystemTime(SYSTEMTIME *);
void   GetSystemTimeAsFileTime(FILETIME *);
void   OutputDebugStringA(LPCSTR);
#define OutputDebugString OutputDebugStringA
// sólo para que sistema.cpp se deje leer: no hay quien las haga
int    MultiByteToWideChar(UINT, DWORD, LPCSTR, int, wchar_t *, int);
int    WideCharToMultiByte(UINT, DWORD, LPCWSTR, int, char *, int, LPCSTR, BOOL *);
DWORD  GetFullPathNameW(LPCWSTR, DWORD, wchar_t *, wchar_t **);
BOOL   CreateDirectoryW(LPCWSTR, void *);
BOOL   DeleteFileW(LPCWSTR);
BOOL   MoveFileExW(LPCWSTR, LPCWSTR, DWORD);
HANDLE FindFirstFileW(LPCWSTR, WIN32_FIND_DATAW *);
BOOL   FindNextFileW(HANDLE, WIN32_FIND_DATAW *);
}
