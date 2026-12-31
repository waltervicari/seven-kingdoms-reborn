// En Linux lo arma configure. La red, con enet/, que se compila acá. GPL-3.0-or-later. Parte de 7k-moderno.
#pragma once
#define ENABLE_NLS 1
#define HAVE_CXX11 1
#define HAVE_INTTYPES_H 1
#define HAVE_KNOWN_BUILD 1
#define HAVE_LC_MESSAGES 1
#define HAVE_STDINT_H 1
#define HAVE_STDIO_H 1
#define HAVE_STDLIB_H 1
#define HAVE_STRINGS_H 1
#define HAVE_STRING_H 1
#define HAVE_STRING_STRCASECMP 1
#define HAVE_SYS_STAT_H 1
#define HAVE_SYS_TYPES_H 1
#define HAVE_UNISTD_H 1
#define NO_MEM_CLASS 1
#define OPENAL_ALC_H <AL/alc.h>
#define OPENAL_AL_H <AL/al.h>
#define PACKAGE "7kaa"
#define PACKAGE_VERSION "2.15.7"
#define REGISTER register
#ifndef SIN_RED		// el ensayo en Linux va sin ella
#define USE_ENET 1
#endif
#define USE_OPENAL 1
#define USE_SDL 1
#define USE_WINDOWS 1
#define VERSION "2.15.7"
