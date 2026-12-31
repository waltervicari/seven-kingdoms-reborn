/* Para pruebas/actualizador/en_windows.py: la biblioteca más chica que Godot carga, así el juego de mentira tiene una .dll en uso, como el de verdad.
 * GPL-3.0-or-later. Parte de 7k-moderno. */
#include <stdint.h>

typedef struct { int nivel; void *datos; void (*abrir)(void *, int); void (*cerrar)(void *, int); } Inicio;

static void nada(void *datos, int nivel)
{
	(void)datos;
	(void)nivel;
}

__declspec(dllexport) uint8_t puente_de_mentira(void *pedir, void *biblioteca, Inicio *i)
{
	(void)pedir;
	(void)biblioteca;
	i->nivel = 2;
	i->datos = 0;
	i->abrir = nada;
	i->cerrar = nada;
	return 1;
}
