// Anota cada número al azar de la partida y quién lo pidió (7k-moderno, GPL-2.0-or-later). Se enlaza con los .o ya
// compilados usando --wrap: no toca juego/. Lo arma y corre "./sk probar traza" (herramientas/vigilar.py, que sabe leer la lista).
// Variables: TRAZA, el archivo que escribe. CAMBIAR=N pide mal, a propósito, el número N de la lista: así se prueba que la comparación lo encuentra.
// --wrap sólo ve lo que se llama desde otro archivo. El clima tiene su propio azar y lo pide OWEATHER.cpp por dentro: de ése
// se anota, al terminar cada cuadro, si se movió.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <string>
#define private public			// Weather::seed
#include <ALL.h>
#include <OMISC.h>
#include <OSYS.h>
#include <OWEATHER.h>
#undef private

// tipos: los nombra TIPOS en vigilar.py
enum { RANDOM, RAND, SEMILLA, RANDOM2, RAND2, SEMILLA2, CLIMA };

struct Llamada
{
	uint32_t cuadro;
	uint32_t quien;		// adónde vuelve, contado desde el principio del programa
	uint32_t semilla;		// la que había antes
	int32_t  maximo;		// lo que se pidió; en SEMILLA y CLIMA, la semilla que queda
	uint32_t tipo;
};

extern "C" const char __executable_start;

static FILE *lista()
{
	static FILE *f;
	if( !f && !(f = fopen(getenv("TRAZA"), "wb")) )
	{
		perror(getenv("TRAZA"));
		exit(3);
	}
	return f;
}

// Devuelve si hay que cambiar esta llamada
static bool anotar(int tipo, uint32_t semilla, int maximo, const void *vuelve)
{
	static const long cambiar = getenv("CAMBIAR") ? atol(getenv("CAMBIAR")) : -1;
	static long numero = 0;
	Llamada l = { (uint32_t) sys.frame_count, vuelve ? (uint32_t) ((const char*) vuelve - &__executable_start) : 0, semilla, maximo, (uint32_t) tipo };
	bool es = numero++ == cambiar && tipo == RANDOM;
	if( es )
		l.maximo++;
	fwrite(&l, sizeof l, 1, lista());
	return es;
}

extern "C" int __real__ZN4Misc6randomEi(Misc*, int);
extern "C" int __wrap__ZN4Misc6randomEi(Misc *self, int maximo)
{
	bool es = anotar(self == &misc ? RANDOM : RANDOM2, self->random_seed, maximo, __builtin_return_address(0));
	return __real__ZN4Misc6randomEi(self, maximo + es);
}

extern "C" int __real__ZN4Misc4randEv(Misc*);
extern "C" int __wrap__ZN4Misc4randEv(Misc *self)
{
	anotar(self == &misc ? RAND : RAND2, self->random_seed, 0x8000, __builtin_return_address(0));
	return __real__ZN4Misc4randEv(self);
}

extern "C" void __real__ZN4Misc15set_random_seedEi(Misc*, int32_t);
extern "C" void __wrap__ZN4Misc15set_random_seedEi(Misc *self, int32_t nueva)
{
	anotar(self == &misc ? SEMILLA : SEMILLA2, self->random_seed, nueva, __builtin_return_address(0));
	__real__ZN4Misc15set_random_seedEi(self, nueva);
}

extern "C" void __real__ZN3Sys7processEv(Sys*);
extern "C" void __wrap__ZN3Sys7processEv(Sys *self)
{
	static uint32_t clima = 0;
	__real__ZN3Sys7processEv(self);
	if( weather.seed != clima )
	{
		anotar(CLIMA, clima, (int) weather.seed, nullptr);
		clima = weather.seed;
	}
	fflush(lista());			// si la partida se cae, queda todo hasta el cuadro anterior
}
