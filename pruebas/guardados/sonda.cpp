// Para "./sk probar guardados": el juego con el reloj parado, así la misma partida se guarda siempre con los mismos bytes
// (7k-moderno, GPL-2.0-or-later). Se enlaza con los .o ya compilados usando --wrap: no toca juego/.
//
// MARCAS: archivo donde anota en qué byte empieza cada parte de la partida que se guarda, y su número de marca.
#include <ALL.h>
#include <OFILE.h>
#include <OGFILE.h>
#include <ONATION.h>
#include <SimFront.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static FILE *marcas;
static bool  viene_una;			// lo próximo que se escriba es la marca de una parte

// El juego avisa antes de cada parte del archivo
static class : public SimFront
{
	void file_progress() override { viene_una = true; }
	void store_view() override { antes->store_view(); }
public:
	SimFront *antes;
} aviso;

extern "C" {

time_t __wrap_time(time_t *t) { if( t ) *t = 1000000000; return 1000000000; }
unsigned long __wrap__ZN4Misc8get_timeEv(void *) { return 100000; }

int __real__ZN4File14file_put_shortEs(File *, int16_t);
int __wrap__ZN4File14file_put_shortEs(File *self, int16_t valor)
{
	if( viene_una && marcas )
		fprintf(marcas, "%ld %d\n", self->file_pos(), valor);
	viene_una = false;
	return __real__ZN4File14file_put_shortEs(self, valor);
}

int __real__ZN8GameFile9save_gameEPKcS1_(GameFile *, const char *, const char *);
int __wrap__ZN8GameFile9save_gameEPKcS1_(GameFile *self, const char *nombre, const char *el_que_estaba)
{
	// los fuertes que no van a atacar quedan con lo que había en la pila del programa (docs/analisis/01, sección 8)
	for( int i=1 ; i<=nation_array.size() ; i++ )
		if( !nation_array.is_deleted(i) )
		{
			Nation *n = nation_array[i];
			memset(n->attack_camp_array + n->attack_camp_count, 0, sizeof(n->attack_camp_array[0]) * (MAX_SUITABLE_ATTACK_CAMP - n->attack_camp_count));
		}

	marcas = fopen(getenv("MARCAS"), "w");
	aviso.antes = sim_front;
	sim_front = &aviso;
	int res = __real__ZN8GameFile9save_gameEPKcS1_(self, nombre, el_que_estaba);
	sim_front = aviso.antes;
	fclose(marcas);
	marcas = NULL;
	return res;
}

}	// extern "C"
