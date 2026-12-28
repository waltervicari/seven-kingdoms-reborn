#pragma once
#include <stdio.h>
#include <unistd.h>
#include <wchar.h>
struct stat;
FILE *_wfopen(const wchar_t *, const wchar_t *);
int _waccess(const wchar_t *, int);
int wstat(const wchar_t *, struct stat *);
#define _commit fsync
