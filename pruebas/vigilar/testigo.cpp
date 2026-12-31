// Cuentas mal hechas a propósito, una de cada clase que importa (7k-moderno, GPL-2.0-or-later). Va enlazado en el juego con el detector y compilado con
// sus mismas opciones: si al arrancar no salen todos estos avisos, el detector no está mirando y "./sk probar sin-definir" falla. No es parte del juego.
#include <stdio.h>
#include <limits.h>

static volatile int   mucho = INT_MAX, negativo = -1, nada = 0;
static volatile float grande = 1e20f;
static volatile int   sale;
static volatile float saleDecimal;
static char           bytes[8];

__attribute__((constructor)) static void testigo()
{
	sale = mucho + 1;							// entero que se pasa
	sale = negativo << 1;						// correr bits de un negativo
	saleDecimal = grande / nada;				// división por cero
	sale = (int) grande;						// decimal que no entra en el entero
	sale = *(volatile int*) (bytes + 1 - nada);	// dirección no alineada
}
