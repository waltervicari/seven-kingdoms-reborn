// Los créditos del juego original, página por página, tal como los escribe el 2D. GPL-3.0-or-later.
//
// Las cuatro primeras y el título de la última salen de CreditText.cpp mismo: se lo compila acá con otra mano para escribir, que en vez de dibujar anota
// el lugar, la clase y el texto. Así no hay una segunda lista de nombres que mantener.
#include <ArtLabel.h>
#include <LabelText.h>
#include <ALL.h>
#include <gettext.h>
#include <locale.h>

#include "interno.h"

namespace
{
std::string anotado;

struct Formato
{
	int estilo, letra, last_color;
	Formato(int estilo, int = 1, double letra = 0) : estilo(estilo), letra(int(letra)), last_color(0) {}
};

struct NoMide { void fit(int, int, const char *, Formato *) {} } no_mide;

// Un renglón por texto: la clase (T, un título; P, un puesto; N, un nombre; F, el de los fans), su rectángulo en la pantalla de 800 x 600 y lo que dice
void anotar(int x1, int y1, int x2, int y2, const char *texto, const Formato &f)
{
	const char *clase = f.estilo == LABEL_FANS ? "F" : f.estilo == LABEL_CREDIT ? "N" : f.letra ? "T" : "P";
	anotado += clase;
	for( int n : { x1, y1, x2, y2 } )
		anotado += "\t" + std::to_string(n);
	anotado += "\t" + texto_limpio(texto) + "\n";
}

#define LabelFormat Formato
#define label_text no_mide
#define put_art_label anotar
#define disp_credit_text de_la_pagina
#include "../../../juego/src/CreditText.cpp"
#undef LabelFormat
#undef label_text
#undef put_art_label
#undef disp_credit_text
}

// disp_credits_6(), de OGAMCRED.cpp, que es de pantalla: ahí abajo van la web y los nombres de quienes siguieron el juego. "./sk probar puente" compara
// esta lista con aquélla
static const char *const de_la_comunidad[] =
{
	"Jesse Allen", "Lenny Andreu", "Colombo", "L. Alberto Gimenez", "jlac1024", "Microvirus", "Timothy Rink", "sraboy", "Alex Streit", "toaster",
	"Aleksey V.", "Unavowed", "P. J. McDermott", "DieselMachine", "Infiltrator",
};

std::string creditos_de(int pagina)
{
	anotado.clear();
	de_la_pagina(pagina);
	if( pagina == 6 )
	{
		anotado += "W\t0\t260\t799\t279\twww.7kfans.com\n";
		int y = 293;
		std::string renglon;
		for( size_t n = 0; n < sizeof(de_la_comunidad)/sizeof(de_la_comunidad[0]); n++ )
		{
			renglon += (renglon.empty() ? "" : ", ") + std::string(de_la_comunidad[n]);
			bool ultimo = n+1 == sizeof(de_la_comunidad)/sizeof(de_la_comunidad[0]);
			if( n%4 == 3 || ultimo )
			{
				anotado += "N\t0\t" + std::to_string(y) + "\t799\t" + std::to_string(y+22) + "\t" + renglon + (ultimo ? "" : ",") + "\n";
				renglon.clear();
				y += 23;
			}
		}
	}
	return anotado;
}
