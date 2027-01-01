// Usa lib7ksim sin Godot: corre partidas, revisa que la foto sea coherente y mide cuánto cuesta. GPL-3.0-or-later.
// Lo compila ./sk puente y lo usa "./sk probar puente".
//
//   probar_sim lib7ksim.so datos=RUTA config=RUTA [modo=0..4] [semilla=N] [dificultad=1..5] [reinos=N] [raza=N] [terreno=1..3] [tierra=1..3]
//              [partida=RUTA] [cuadros=N] [informe=RUTA] [partes=RUTA] [cada=N] [foto=0|1] [veces=N] [pasos=N]
//              [volcar=RUTA] [ordenes=RUTA] [grabar=RUTA] [idiomas=RUTA] [idioma=CODIGO] [poderes=RUTA codigos=en,es] [consultas=1] [seguir=1]
//              [paneles=RUTA] [pedidos=RUTA] [despues=RUTA] [guardar=RUTA guardar_en=PASO [mira=X,Y] [minimapa=MODO,SUELO]]
//              [reportes=RUTA] [solas=CARPETA] [dicen=RUTA,RUTA...] [sorteos=ESPIA] [teclas=RUTA] [jugador=NOMBRE]
//              [toques="dificultad=3 niebla=0"] [mandar="rendirse 3"] [final=RUTA] [aprender=RUTA codigos=en,es...]
//              [antes=3:SCENARIO/DESBOW.SCN,4:1BAS_MIL...] [dejar=PASO] [escrito=RUTA] [huecos=1]
//
// "cuadros" termina la partida como -testframes; "pasos" deja de avanzar, y puede ser 0. "veces" juega la misma partida
// varias veces en el mismo proceso. "volcar" escribe la última foto en JSON. "ordenes" repite una grabación, y "grabar" escribe
// la de esta partida. "consultas" pide en cada paso todo lo que usa un panel. "seguir" se queda
// después de perder. "paneles" escribe lo que tendría que decir el panel del 2D de cada cosa. "guardar" guarda ahí la partida
// antes de ese paso, y sigue; con "traspasar=1", como para seguirla en el 2D (HandOver.h). "reportes" lee cuáles y los escribe en RUTA.puente. "solas" guarda ahí cuando
// guardaría sola el 2D, y "dicen" escribe qué partida es cada archivo. "pedidos" son renglones "motivo orden datos : unidades" (pruebas/puente/prohibidas.txt), que se
// prueban antes del primer paso, y "despues", al final. "teclas" escribe lo mismo que pruebas/puente/paneles.cpp con TECLAS=1. "toques" es una
// partida nueva con los ajustes que quedan de elegir eso, en ese orden, en el menú; ahí van también raza y color. "mandar" da esa orden antes del
// primer paso, y "final" escribe el cartel y las dos páginas del final, separadas por renglones "W",
// en RUTA.lamina, la lámina en RGBA, si hay, y en RUTA.salon, lo que se anotaría en el salón de la fama y lo que hay en el HALLFAME.DAT de esa carpeta.
// "antes" juega un rato cada una de ésas, "modo:partida", y la termina: no pueden dejar nada en la que sigue. "dejar" sale de la lección antes de ese paso.
// "aprender" escribe todo lo que da el puente de la Enciclopedia, los escenarios y las lecciones, en cada uno de esos idiomas, antes de que haya una partida, y mira que
// en medio de ella y al terminar dé lo mismo. "escrito" anota, una vez cada uno, todos los textos que dio el puente para la interfaz, y los nombres de todo:
// con "consultas", los de los paneles, los botones, los reportes y la diplomacia.
// "huecos" mira, con "consultas", todas las noticias y no sólo las cinco últimas.
// "poderes" escribe el botón de cada poder de cada dios, en cada uno de esos idiomas.
// Escribe una línea JSON por partida. Sale con 1 si algo no da.
#include "sim.h"

#include <algorithm>
#include <dlfcn.h>
#include <signal.h>
#include <map>
#include <math.h>
#include <set>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <string>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
#include <vector>

static std::map<std::string, std::string> opciones;
static int fallas;

static const char *texto(const char *nombre)
{
	return opciones.count(nombre) ? opciones[nombre].c_str() : NULL;
}

static int numero(const char *nombre, int comun = 0)
{
	return texto(nombre) ? atoi(texto(nombre)) : comun;
}

#define REVISAR(condicion, ...) do { if( !(condicion) && ++fallas <= 20 ) { \
	fprintf(stderr, "FALLA %s: ", #condicion); fprintf(stderr, __VA_ARGS__); fprintf(stderr, "\n"); } } while( 0 )

// Tiempo de procesador de este hilo, en microsegundos: con la máquina ocupada el de reloj no sirve
static double reloj()		// microsegundos de verdad: lo que se espera a otro no gasta procesador
{
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return t.tv_sec*1e6 + t.tv_nsec/1e3;
}

static double ahora()
{
	struct timespec t;
	clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t);
	return t.tv_sec*1e6 + t.tv_nsec/1e3;
}

struct Medida
{
	std::vector<float> us;

	std::string json()
	{
		if( us.empty() )
			return "null";
		double suma = 0;
		for( float u : us )
			suma += u;
		std::vector<float> o = us;
		std::sort(o.begin(), o.end());
		char s[200];
		snprintf(s, sizeof(s), "{\"media\": %.1f, \"mediana\": %.1f, \"p95\": %.1f, \"p99\": %.1f, \"maximo\": %.1f}",
			suma/o.size(), o[o.size()/2], o[o.size()*95/100], o[o.size()*99/100], o.back());
		return s;
	}
};

static uint8_t byte_de(const SimFoto *f, int capa, int x, int y)
{
	return f->capas[capa].datos[y*f->capas[capa].lado + x];
}

template <class T> static void revisar_ids(const T *lista, int n, const char *que)
{
	std::set<int> ids;
	for( int i = 0; i < n; i++ )
		REVISAR(lista[i].id > 0 && ids.insert(lista[i].id).second, "%s: id %d repetido", que, lista[i].id);
}

// Lo que tiene que cumplir cualquier foto, sin mirar la simulación
static void revisar(const SimFoto *f, std::map<int, SimUnidad> &antes)
{
	const SimEstado &e = f->estado;

	for( int y = 0; y < SIM_MAPA; y++ )
		for( int x = 0; x < SIM_MAPA; x++ )
		{
			bool visto = byte_de(f, SIM_CAPA_VISTA, x, y) > 0;
			int algo = 0;
			for( int c = 0; c < SIM_CAPA_ALTURA; c++ )
				for( int b = 0; b < f->capas[c].bytes; b++ )
					algo |= f->capas[c].datos[(y*SIM_MAPA + x)*f->capas[c].bytes + b];
			REVISAR(visto || !algo, "cuadro %d: %d,%d no está explorado y se ve algo", e.cuadro, x, y);
			REVISAR(!visto || (byte_de(f, SIM_CAPA_SUELO, x, y) & 7), "cuadro %d: %d,%d sin suelo", e.cuadro, x, y);
			int bloque = byte_de(f, SIM_CAPA_COSAS, x, y) & 15;
			REVISAR(bloque || !(((const uint32_t *) f->capas[SIM_CAPA_DATO].datos)[y*SIM_MAPA + x] & 0xffff),
				"cuadro %d: %d,%d no tiene nada y trae un recno: delata a una unidad", e.cuadro, x, y);
		}

	for( int i = 0; i < f->cantidad_unidades; i++ )
	{
		const SimUnidad &u = f->unidades[i];
		int x = (u.x+16)/32, y = (u.y+16)/32;
		REVISAR(u.x >= 0 && u.y >= 0 && x < SIM_MAPA && y < SIM_MAPA, "unidad %d en %d,%d", u.recno, u.x, u.y);
		REVISAR(byte_de(f, SIM_CAPA_VISTA, x, y) > 0, "cuadro %d: unidad %d en lo no explorado", e.cuadro, u.recno);
		REVISAR(u.cuadro >= 1 && u.cuadro <= u.cuadros, "cuadro %d: unidad %d tipo %d acción %d, cuadro %d de %d",
			e.cuadro, u.recno, u.tipo, u.accion, u.cuadro, u.cuadros);
		REVISAR(u.vida <= u.vida_max && u.dir >= 0 && u.dir < 8, "unidad %d: vida %d de %d, dir %d", u.recno, u.vida, u.vida_max, u.dir);
		REVISAR(abs(u.x - u.ocupa_x) <= 64 && abs(u.y - u.ocupa_y) <= 64 && u.ocupa_x % 32 == 0 && u.ocupa_y % 32 == 0,
			"cuadro %d: unidad %d en %d,%d ocupa %d,%d", e.cuadro, u.recno, u.x, u.y, u.ocupa_x, u.ocupa_y);
		REVISAR(u.propia || !e.jugador || (u.va_x == u.ocupa_x && u.va_y == u.ocupa_y), "cuadro %d: se ve a dónde va la unidad ajena %d",
			e.cuadro, u.recno);
		REVISAR(e.jugador || (!u.propia && !u.espia), "unidad %d propia de nadie", u.recno);
		REVISAR(!u.espia || u.propia, "unidad %d espía y no propia", u.recno);
		if( u.seguida )
		{
			// nunca se vio un avance de más de dos veces la velocidad (análisis 10, sección 4); la velocidad cambia una
			// vez por día con el clima, así que se compara con la mayor de las dos fotos
			auto a = antes.find(u.id);
			REVISAR(a != antes.end() && a->second.x == u.x_antes && a->second.y == u.y_antes, "cuadro %d: unidad %d no estaba en %d,%d",
				e.cuadro, u.recno, u.x_antes, u.y_antes);
			int tope = 2*std::max(u.velocidad, a != antes.end() ? a->second.velocidad : 0);
			REVISAR(abs(u.x - u.x_antes) <= tope && abs(u.y - u.y_antes) <= tope, "cuadro %d: unidad %d tipo %d saltó de %d,%d a %d,%d",
				e.cuadro, u.recno, u.tipo, u.x_antes, u.y_antes, u.x, u.y);
		}
		else
			REVISAR(u.x == u.x_antes && u.y == u.y_antes, "unidad %d apareció con un antes", u.recno);
	}
	antes.clear();
	for( int i = 0; i < f->cantidad_unidades; i++ )
		antes[f->unidades[i].id] = f->unidades[i];

	for( int i = 0; i < f->cantidad_edificios; i++ )
	{
		const SimEdificio &d = f->edificios[i];
		REVISAR(!d.en_obra || (d.etapa >= 0 && d.etapa < d.etapas), "edificio %d etapa %d de %d", d.recno, d.etapa, d.etapas);
		for( int y = d.y1; y <= d.y2; y++ )
			for( int x = d.x1; x <= d.x2; x++ )
				if( byte_de(f, SIM_CAPA_VISTA, x, y) )
					REVISAR((byte_de(f, SIM_CAPA_COSAS, x, y) & 15) == 4 && ((const uint32_t *) f->capas[SIM_CAPA_DATO].datos)[y*SIM_MAPA + x] % 65536
						== (uint32_t) d.recno, "cuadro %d: el mapa no tiene al edificio %d en %d,%d", e.cuadro, d.recno, x, y);
	}
	int lugares = 0;
	for( int i = 0; i < f->cantidad_pueblos; i++ )
	{
		const SimPueblo &p = f->pueblos[i];
		REVISAR(p.primer_lugar == lugares && p.lugares > 0, "pueblo %d: lugares desde %d", p.recno, p.primer_lugar);
		lugares += p.lugares;
		int casas = 0;
		for( int n = p.primer_lugar; n < lugares && n < f->cantidad_lugares; n++ )
		{
			const SimLugar &l = f->lugares[n];
			casas += l.tipo == 1;
			REVISAR(l.pueblo == p.id && l.tipo >= 1 && l.tipo <= 4, "pueblo %d: lugar de %d, tipo %d", p.recno, l.pueblo, l.tipo);
			REVISAR(l.tipo != 1 || (l.raza >= 1 && l.raza <= 10), "pueblo %d: casa de la raza %d", p.recno, l.raza);
			REVISAR(l.x >= p.x1*32-32 && l.x <= p.x2*32+64 && l.y >= p.y1*32-32 && l.y <= p.y2*32+64, "pueblo %d: lugar en %d,%d", p.recno, l.x, l.y);
		}
		REVISAR(casas >= 1 && casas <= 10, "pueblo %d con %d casas", p.recno, casas);
	}
	REVISAR(lugares == f->cantidad_lugares, "%d lugares y se usan %d", f->cantidad_lugares, lugares);
	revisar_ids(f->unidades, f->cantidad_unidades, "unidades");
	revisar_ids(f->edificios, f->cantidad_edificios, "edificios");
	revisar_ids(f->pueblos, f->cantidad_pueblos, "pueblos");
	revisar_ids(f->proyectiles, f->cantidad_proyectiles, "proyectiles");
	revisar_ids(f->rocas, f->cantidad_rocas, "rocas");
}

// Los proyectiles y efectos duran poco: se miran en todas las fotos
static void revisar_pasajeros(const SimFoto *f)
{
	int cuadro = f->estado.cuadro;
	for( int i = 0; i < f->cantidad_proyectiles; i++ )
	{
		const SimProyectil &p = f->proyectiles[i];
		// va de origen a destino en línea recta; al pegar, salta a la esquina del casillero del blanco (03, sección 1.5)
		int margen = p.accion == 3 ? 32 : 64;
		REVISAR(p.x >= std::min(p.origen_x, p.destino_x)-margen && p.x <= std::max(p.origen_x, p.destino_x)+margen
			&& p.y >= std::min(p.origen_y, p.destino_y)-margen && p.y <= std::max(p.origen_y, p.destino_y)+margen,
			"cuadro %d: proyectil %d en %d,%d y va de %d,%d a %d,%d", cuadro, p.recno, p.x, p.y, p.origen_x, p.origen_y, p.destino_x, p.destino_y);
		REVISAR(p.cuadro <= p.cuadros && p.altura >= 0 && p.paso <= p.pasos+1, "cuadro %d: proyectil %d, cuadro %d de %d, altura %d, paso %d de %d",
			cuadro, p.recno, p.cuadro, p.cuadros, p.altura, p.paso, p.pasos);
	}
	for( int i = 0; i < f->cantidad_efectos; i++ )
		REVISAR(f->efectos[i].cuadro <= f->efectos[i].cuadros, "cuadro %d: efecto %d, cuadro %d de %d", cuadro, f->efectos[i].sprite,
			f->efectos[i].cuadro, f->efectos[i].cuadros);
	for( int i = 0; i < f->cantidad_bajas; i++ )
		REVISAR(f->bajas[i].motivo >= SIM_BAJA_DESTRUIDO && f->bajas[i].motivo <= SIM_BAJA_CERRADO, "cuadro %d: un edificio se fue por %d", cuadro, f->bajas[i].motivo);
	for( int i = 0; i < f->cantidad_ruinas; i++ )
		REVISAR(f->ruinas[i].cuadro >= 1 && f->ruinas[i].cuadro <= 6, "cuadro %d: ruina en el cuadro %d", cuadro, f->ruinas[i].cuadro);
}

// Guarda cada capa y la rehace sólo con los parches que dicen haber cambiado: tiene que quedar igual
static void revisar_cambios(const SimFoto *f, std::vector<std::vector<uint8_t>> &copia, int &vista)
{
	for( int c = 0; c < SIM_CANTIDAD_CAPAS; c++ )
	{
		const SimCapa &k = f->capas[c];
		int fila = k.lado*k.bytes;
		copia[c].resize(fila*k.lado);
		if( k.cambio > vista )
			for( int p = 0; p < SIM_PARCHES*SIM_PARCHES; p++ )
				if( k.parches[p] > vista )
				{
					int px = p % SIM_PARCHES, py = p / SIM_PARCHES;
					int hasta_x = px == SIM_PARCHES-1 ? k.lado : (px+1)*SIM_PARCHE, hasta_y = py == SIM_PARCHES-1 ? k.lado : (py+1)*SIM_PARCHE;
					for( int y = py*SIM_PARCHE; y < hasta_y; y++ )
						memcpy(&copia[c][y*fila + px*SIM_PARCHE*k.bytes], k.datos + y*fila + px*SIM_PARCHE*k.bytes, (hasta_x - px*SIM_PARCHE)*k.bytes);
				}
		REVISAR(!memcmp(copia[c].data(), k.datos, copia[c].size()), "cuadro %d: la capa %d cambió en un parche que no lo dice", f->estado.cuadro, c);
	}
	vista = f->numero;
}

static void volcar(const SimFoto *f, const char *ruta)
{
	FILE *s = fopen(ruta, "w");
	fprintf(s, "{");
#define SIM_CAMPO(n) fprintf(s, "%s\"%s\": %d", coma++ ? ", " : "", #n, r.n);
#define SIM_LISTA(plural, Tipo, X) \
	fprintf(s, "\"" #plural "\": ["); \
	for( int i = 0; i < f->cantidad_##plural; i++ ) { const Sim##Tipo &r = f->plural[i]; int coma = 0; \
		fprintf(s, "%s{", i ? ",\n" : ""); SIM_CAMPOS_##X(SIM_CAMPO) fprintf(s, "}"); } \
	fprintf(s, "],\n");
	SIM_LISTAS(SIM_LISTA)
	{
		const SimEstado &r = f->estado;
		int coma = 0;
		fprintf(s, "\"estado\": {");
		SIM_CAMPOS_ESTADO(SIM_CAMPO)
		fprintf(s, "},\n");
	}
	static const char *nombres[] = {
#define SIM_CAPA(nombre, bytes) #nombre,
		SIM_CAPAS(SIM_CAPA)
	};
	for( int c = 0; c < SIM_CANTIDAD_CAPAS; c++ )
	{
		const SimCapa &k = f->capas[c];
		fprintf(s, "%s\"%s\": \"", c ? ",\n" : "", nombres[c]);
		for( int i = 0; i < k.lado*k.lado*k.bytes; i++ )
			fprintf(s, "%02x", k.datos[i]);
		fprintf(s, "\"");
	}
	fprintf(s, "}\n");
	fclose(s);
}

// Lo que da el puente para que se lea en la interfaz. No están las noticias, los mensajes, la Enciclopedia, los escenarios ni las lecciones: son los textos
// largos del 2D, y dependen de lo que haya pasado en la partida
static const SimApi *de_verdad;
static std::set<std::string> escrito;

static const char *anotado(const char *s)
{
	escrito.insert(s);
	return s;
}

static const SimApi *que_anota(const SimApi *sim)
{
	static SimApi copia;
	de_verdad = sim;
	copia = *sim;
	copia.nombre = [](int32_t clase, int32_t recno) { return strchr("nmF", clase) ? de_verdad->nombre(clase, recno) : anotado(de_verdad->nombre(clase, recno)); };
	copia.dialogo = [](int32_t reino, int32_t tema, int32_t dato1) { return anotado(de_verdad->dialogo(reino, tema, dato1)); };
	copia.texto = [](const char *cual) { return anotado(de_verdad->texto(cual)); };
	copia.rotulo = [](int32_t cual, int32_t de) { return anotado(de_verdad->rotulo(cual, de)); };
	copia.reporte = [](int32_t cual, int32_t modo, int32_t elegido) {
		return cual == SIM_REPORTE_CARTAS ? de_verdad->reporte(cual, modo, elegido) : anotado(de_verdad->reporte(cual, modo, elegido)); };
	return &copia;
}

enum { DIOSES = 12 };

// Los nombres que no son de una cosa de la partida, haya o no de eso: tipos, tecnologías, oficios, motivos, los botones de las órdenes y los rótulos
static void nombrar_todo(const SimApi *sim)
{
	enum { DE_SOBRA = 80 };
	for( const char *c = "tfxzhovlai"; *c; c++ )
		for( int i = 0; i < DE_SOBRA; i++ )
			sim->nombre(*c, i);
	for( int orden = 1; orden < SIM_CANTIDAD_ORDENES; orden++ )
		sim->nombre('b', orden), sim->nombre('b', orden+1000);
	for( int dios = 1; dios <= DIOSES; dios++ )
		sim->nombre('b', SIM_ORDEN_PODER_DIVINO + 1000*dios + 100), sim->nombre('b', SIM_ORDEN_PODER_DIVINO + 1000*dios + 200);
	for( int cual = 0; cual < SIM_CANTIDAD_ROTULOS; cual++ )
		for( int de = 0; de < DE_SOBRA; de++ )
			sim->rotulo(cual, de);
}

// Un renglón por idioma, dios y poder: cuáles son, y el botón y su ayuda, separados por tabuladores
static void poderes(const SimApi *sim, const char *ruta)
{
	FILE *a = fopen(ruta, "w");
	static std::string codigos = texto("codigos");
	for( char *c = strtok(&codigos[0], ","); c; c = strtok(NULL, ",") )
	{
		REVISAR(sim->idioma(c), "no está el idioma %s", c);
		for( int dios = 1; dios <= DIOSES; dios++ )
			for( int cual = 1; cual <= 2; cual++ )
			{
				std::string dice = sim->nombre('b', SIM_ORDEN_PODER_DIVINO + 1000*dios + 100*cual);
				std::replace(dice.begin(), dice.end(), '\n', '\t');
				fprintf(a, "%s\t%d\t%d\t%s\n", c, dios, cual, dice.c_str());
			}
	}
	fclose(a);
}

static const char *const ORDENES[] = { "",
#define SIM_ORDEN(NOMBRE, nombre, ...) #nombre,
	SIM_ORDENES(SIM_ORDEN)
};
static const char *const MOTIVOS[] = {
#define SIM_MOTIVO(NOMBRE, nombre) #nombre,
	SIM_MOTIVOS(SIM_MOTIVO)
};

// Lo que el panel del 2D escribe para cada cosa, sacado del puente: "O clase recno" y, debajo, un renglón por grupo de textos
// seguidos, separados por tabuladores. Lo compara prueba_paneles, en sk
static std::string separador = ",";		// el del idioma elegido, como TemaInterfaz.separar_como

static std::string plata(int v)
{
	std::string s = std::to_string(abs(v));
	for( int i = s.size() - 3; i > 0; i -= 3 )
		s.insert(i, separador);
	return v < 0 ? "($" + s + ")" : "$" + s;
}

static std::string miles(int v)
{
	std::string s = plata(abs(v)).substr(1);
	return v < 0 ? "-" + s : s;
}

static std::string con_cambio(int v, int cambio)
{
	return std::to_string(v) + (cambio ? " (" + std::string(cambio > 0 ? "+" : "-") + std::to_string(abs(cambio)) + ")" : "");
}

// Un reporte, con el dibujo de una persona o de un pueblo cambiado por de qué etnia es, en su propia celda, como lo anota paneles.cpp en el 2D
static std::string con_etnias(const SimApi *sim, std::string reporte)
{
	enum { ETNIAS = 10 };
	for( size_t a = 0, b; (a = reporte.find('\x01', a)) != std::string::npos && (b = reporte.find('\x01', a+1)) != std::string::npos; )
	{
		char que = reporte[a+1];
		int cual = atoi(reporte.c_str()+a+2);
		std::string raza;
		for( int r = 1; r <= ETNIAS; r++ )		// una persona, como tipo de unidad, se llama como su etnia
		{
			std::string esta = sim->nombre('z', r);
			if( que == 'z' ? cual == r : que == 't' && esta == sim->nombre('t', cual/10) )
				raza = esta;
		}
		size_t fin = b+1 + raza.size();
		if( que == 'z' && !reporte.compare(b+1, raza.size(), raza) && (fin == reporte.size() || strchr("\t\n", reporte[fin])) )
			raza.clear();		// un pergamino: el 2D dibuja el rollo y escribe de quién es
		std::string va = raza.empty() ? reporte.substr(a, b+1-a) : "\tetnia " + raza + "\t";
		reporte.replace(a, b+1-a, va);
		a += va.size();
	}
	return reporte;
}

static void paneles(const SimApi *sim, const SimFoto *f, const char *ruta)
{
	FILE *s = fopen(ruta, "w");
	int32_t n;
	auto decir = [&](const std::string &t) { fprintf(s, "%s\n", t.c_str()); };
	auto con_meta = [](int v, int meta) { return std::to_string(v) + (v != meta ? "\t" + std::to_string(meta) : ""); };

	const std::string mil = sim->texto("mil");
	separador = mil.substr(1, mil.size() - 4);
	decir("O barra 0");
	for( int i = 0; i < f->cantidad_reinos; i++ )
	{
		const SimReino &r = f->reinos[i];
		if( !r.propio )
			continue;
		decir(sim->nombre('c', 0));
		decir(con_cambio(r.comida, r.comida_anio) + "\t" + con_cambio(r.caja, r.caja_anio) + "\t" + con_cambio(r.reputacion, r.reputacion_anio));
	}
	auto es_puerto = [&](int recno) {
		for( int i = 0; i < f->cantidad_edificios; i++ )
			if( f->edificios[i].recno == recno )
				return f->edificios[i].tipo == 9;
		return false;
	};
	auto de_uno = [&](int clase, int recno) {
		fprintf(s, "O %c %d\n", clase, recno);
		const SimDato *d = (const SimDato *) sim->detalle(SIM_DETALLE_DATO, clase, recno, &n);
		std::vector<SimDato> filas(d, d+n);
		std::string carga;
		for( const SimDato &x : filas )
		{
			std::string r = sim->rotulo(x.cual, x.de);
			if( x.cual == SIM_ROTULO_CARGA )		// el 2D pone sólo el dibujo de cada bien y cuánto hay
				carga += (carga.empty() ? "" : "\t") + miles(x.valor);
			else if( x.cual == SIM_ROTULO_ENTRENA || (x.cual == SIM_ROTULO_FABRICA && es_puerto(recno)) )
				decir("#" + std::to_string(x.valor));
			else switch( x.forma )
			{
			case SIM_FORMA_TEXTO: decir(r); break;
			case SIM_FORMA_NUMERO: decir(r + "\t" + miles(x.valor)); break;
			case SIM_FORMA_PLATA: decir(r + "\t" + plata(x.valor)); break;
			case SIM_FORMA_META: decir(r + "\t" + con_meta(x.valor, x.otro)); break;
			case SIM_FORMA_LUGAR: decir(r + "\t" + std::to_string(x.valor) + "/" + std::to_string(x.otro)); break;
			case SIM_FORMA_AVANCE: decir(r + "\t#" + std::to_string(x.valor)); break;
			case SIM_FORMA_NOMBRE: decir(r + "\t" + sim->rotulo(x.cual, 1+x.valor)); break;
			}
		}
		if( !carga.empty() )
			decir(carga);
	};
	auto etnia = [&](int raza) { return std::string("etnia ") + sim->nombre('z', raza); };
	for( int i = 0; i < f->cantidad_pueblos; i++ )
	{
		int r = f->pueblos[i].recno;
		de_uno('p', r);
		const SimEnCola *c = (const SimEnCola *) sim->detalle(SIM_DETALLE_ENCOLA, 'p', r, &n);
		if( n && c->en_marcha )
			decir(etnia(c->raza));
		const SimRaza *z = (const SimRaza *) sim->detalle(SIM_DETALLE_RAZA, 0, r, &n);
		for( int k = 0; k < n && k < 4; k++ )		// las que entran sin mover la lista
			decir(etnia(z[k].raza) + "\t" + miles(z[k].poblacion) + "\t" + miles(z[k].sin_trabajo) + "\t" + std::to_string(z[k].lealtad)
				+ (z[k].lealtad != z[k].lealtad_meta ? " " + std::to_string(z[k].lealtad_meta) : ""));
	}
	std::string nd = sim->texto("nd"), lealtad = sim->texto("lealtad"), combate = sim->texto("combate"), vida = sim->texto("vida");
	for( int i = 0; i < f->cantidad_edificios; i++ )
	{
		const SimEdificio &e = f->edificios[i];
		de_uno('e', e.recno);
		const SimTrabajador *t = (const SimTrabajador *) sim->detalle(SIM_DETALLE_TRABAJADOR, 0, e.recno, &n);
		std::vector<SimTrabajador> gente(t, t+n);
		for( const SimTrabajador &w : gente )		// su retrato y, menos en un espía del jugador, su número
			if( w.raza )
				decir(etnia(w.raza) + (w.cual && !w.espia ? "\t" + std::to_string(e.tipo == 5 ? w.combate : w.nivel) : ""));
		const SimContratable *c = (const SimContratable *) sim->detalle(SIM_DETALLE_CONTRATABLE, 0, e.recno, &n);
		std::vector<SimContratable> esperan(c, c+n);
		for( const SimContratable &x : esperan )
		{
			std::string sabe = x.nivel ? sim->nombre('h', x.oficio) : combate;
			decir(etnia(x.raza) + "\t" + sabe + "\t" + std::to_string(x.nivel ? x.nivel : x.combate) + "\t" + plata(x.costo));
		}
		for( const SimTrabajador &w : gente )
		{
			bool fuerte = e.tipo == 5;
			std::string v = std::to_string(w.vida) + "/" + std::to_string(w.vida_max);
			if( w.cual )
				fprintf(s, "T %d %d\n", e.recno, w.cual);
			if( w.cual && w.pueblo )
				decir(std::string(sim->texto("reside")) + "\t" + sim->nombre('p', w.pueblo));
			else if( !w.cual )
				decir(sim->nombre('j', e.recno));
			if( w.rango != 2 || w.cual )
				decir(lealtad + "\t" + (w.lealtad < 0 ? nd : con_meta(w.lealtad, w.lealtad_meta)));
			decir(std::string(sim->nombre('h', w.oficio)) + "\t" + (w.raza ? std::to_string(w.nivel) : nd));
			if( fuerte )
				decir(combate + "\t" + (w.raza ? std::to_string(w.combate) : nd));
			if( fuerte || !w.cual )
				decir(vida + "\t" + v);
		}
	}
	for( int i = 0; i < f->cantidad_unidades; i++ )
	{
		const SimUnidad &u = f->unidades[i];
		de_uno('u', u.recno);
		std::string que = sim->nombre('k', u.recno), nombre = sim->nombre('U', u.recno);
		if( !que.empty() )
			decir((u.clase == 'H' ? etnia(u.raza) + "\t" : "") + que + "\t" + nombre);
		else if( u.clase == 'H' )
			decir(etnia(u.raza));
		const SimABordo *b = (const SimABordo *) sim->detalle(SIM_DETALLE_ABORDO, 'u', u.recno, &n);
		std::vector<SimABordo> gente(b, b+n);
		for( const SimABordo &x : gente )
			if( x.raza )
				decir(etnia(x.raza) + "\t" + std::to_string(x.vida));
	}
	fclose(s);
}

// Donde el 2D pinta el color de un reino no pueden quedar dos espacios, ni uno antes del punto o la coma
static void sin_huecos(const char *dice)
{
	REVISAR(!strstr(dice, "  ") && !strstr(dice, " .") && !strstr(dice, " ,"), "le sobra un espacio a «%s»", dice);
}

// Pide todas las consultas sobre algunas cosas de la partida, cada vez otras. No puede cambiar nada, ni caerse con un recno
// cualquiera. Lo que ofrece acciones() tiene que ser lo mismo que contesta puedo().
static int pedidas;
static void consultar(const SimApi *sim, int paso)
{
	static const char clases[] = { 'u', 'e', 'p', 'r' };
	int32_t n;

	for( int i = 0; i < 40; i++ )
	{
		int32_t recno = (paso*13 + i*7) % 160 - 2, clase = clases[(paso+i) % 4];
		const SimAccion *a = sim->acciones(clase, &recno, 1, &n);
		std::vector<SimAccion> filas(a, a+n);
		for( const SimAccion &f : filas )
		{
			pedidas++;
			SimOrden o = { f.orden, { f.dato1, f.dato2, f.dato3, f.dato4, f.dato5 }, &recno, 1 };
			if( !f.falta )
				REVISAR(sim->puedo(&o) == f.motivo, "orden %d sobre %c%d: el botón dice %d", f.orden, clase, recno, f.motivo);
		}
		for( int d = 0; d < SIM_CANTIDAD_DETALLES; d++ )
			sim->detalle(d, clases[(paso+i+d) % 4], recno, &n);
		const SimDato *dato = (const SimDato *) sim->detalle(SIM_DETALLE_DATO, clase, recno, &n);
		std::vector<SimDato> datos(dato, dato+n);
		for( const SimDato &x : datos )
			REVISAR(*sim->rotulo(x.cual, x.de) && (x.forma != SIM_FORMA_NOMBRE || *sim->rotulo(x.cual, 1+x.valor)), "%c%d: el dato %d no dice qué es", clase, recno, x.cual);
		sim->nombre('W', recno*100 + i % 10);
		sim->nombre('P', recno*100 + i % 12);
		sim->nombre('F', i % 12 + paso % 12 * 100);
		sim->dibujo('f', i % 12, paso % 12, &n, &n);
		for( const char *c = "UkjbvlcqyaixtfzhUkdw"; *c; c++ )
			sim->nombre(*c, (*c == 'b' ? i*1000 : 0) + (paso*7+i) % 120 - 2);
		// una orden sin sentido tiene que volver con un motivo, no caerse
		SimOrden mala = { 1 + (paso*31 + i) % (SIM_CANTIDAD_ORDENES-1), { recno, (paso+i*3) % 20 - 1, i-3, paso % 9 - 1, i }, &recno, 1 };
		REVISAR(sim->puedo(&mala) >= 0, "orden %d", mala.tipo);
		SimOrden clic = { SIM_ORDEN_MANDAR, { (paso*3+i) % 200, (paso+i*5) % 200, i % 3 ? clases[i % 3] : 0, (paso+i) % 60, 0 }, &recno, 1 };
		REVISAR((sim->que_haria(&clic) > 0) == (sim->puedo(&clic) == 0), "clic de la unidad %d", recno);
	}
	const int32_t *u = sim->unidades_en(paso % 150, paso*3 % 150, paso % 150 + 50, paso*3 % 150 + 50, &n);
	std::vector<int32_t> elegidas(u, u+n);
	for( int32_t una : elegidas )
	{
		int32_t cuantas;
		const int32_t *tropa = sim->tropa_de(una, &cuantas);
		REVISAR(cuantas > 0 && std::find(tropa, tropa+cuantas, una) != tropa+cuantas, "la tropa de %d", una);
	}
	sim->acciones('u', elegidas.data(), n, &n);
	if( !elegidas.empty() && paso % 50 == 0 )
		for( int t = 0; t <= 9; t++ )
			sim->donde_construir(elegidas[0], t);
	static const int32_t datos[] = { 0, 1, 7, 50, 500, -1, 999, 32767, -32768, 2000000000 };		// uno que no se ofreció no puede tirar el juego
	for( int r = 1; r <= 7; r++ )
		sin_huecos(sim->dialogo(r, paso % 21, datos[paso/21 % 10]));
	for( int i = 0; i < 10; i++ )
		sim->detalle(SIM_DETALLE_ENLACE, 'f', (paso+i) % 12 * SIM_MAPA*SIM_MAPA + (paso*7919 + i*10007) % (SIM_MAPA*SIM_MAPA), &n);
	int espia = paso % 40, robado = 1 + paso/40 % 8;		// sin un espía ahí, el reporte tiene que seguir siendo el propio
	const SimSecreto *x = (const SimSecreto *) sim->detalle(SIM_DETALLE_SECRETO, 0, espia, &n);
	bool alcanza = false;
	for( int i = 0; i < n; i++ )
		alcanza = alcanza || (x[i].reporte == robado && x[i].alcanza);
	if( !alcanza )		// si alcanzara, al cerrarlo podría delatarlo, y esto sólo consulta
	{
		std::string propio = sim->reporte(robado, 0, 0);
		REVISAR(!sim->mirar_secretos(espia, robado) && !sim->mirando() && propio == sim->reporte(robado, 0, 0), "el espía %d no puede ver el reporte %d", espia, robado);
	}
	int cual = paso % (SIM_CANTIDAD_REPORTES+1);
	sim->reporte(cual, paso/7 % 2 * 10 + paso/3 % 4, cual == SIM_REPORTE_COMERCIO ? paso % 250 - 100 : paso/10 % 9);
	sim->enciclopedia(paso % 10, paso/10 % 14);		// el menú la abre en medio de la partida
	const SimMensaje *m = (const SimMensaje *) sim->detalle(SIM_DETALLE_MENSAJE, 0, 0, &n);
	for( int i = 0; i < n; i++ )
	{
		REVISAR(*sim->nombre('m', m[i].recno), "el mensaje %d no tiene texto", m[i].recno);
		sin_huecos(sim->nombre('m', m[i].recno));
	}
	const SimNoticia *v = (const SimNoticia *) sim->detalle(SIM_DETALLE_NOTICIA, 0, 0, &n);
	for( int i = 0; i < n && (i < 5 || texto("huecos")); i++ )
	{
		REVISAR(*sim->nombre('n', v[i].cual), "la noticia %d no tiene texto", v[i].cual);
		sin_huecos(sim->nombre('n', v[i].cual));
	}
}

// Lo que pasó en el paso. Las órdenes de una grabación entraron cuando se la grabó: tienen que volver a entrar
static void mirar_eventos(const SimApi *sim, int cuadro)
{
	int32_t n;
	const SimEvento *e = sim->eventos(&n);
	for( int i = 0; i < n; i++ )
	{
		REVISAR(e[i].tipo >= SIM_EV_OBJETO && e[i].tipo <= SIM_EV_NO_SE_PUDO, "evento %d", e[i].tipo);
		REVISAR(e[i].tipo != SIM_EV_NO_SE_PUDO, "cuadro %d: %s ya no se pudo dar, por %s", cuadro, ORDENES[e[i].recno], MOTIVOS[e[i].dato1]);
	}
}

// Cada renglón: el motivo, y el pedido escrito como en una grabación. Lo que no se puede no deja rastro
static int probar_pedidos(const SimApi *sim, const char *ruta)
{
	FILE *a = fopen(ruta, "r");
	char s[400], motivo[40], orden[40];
	int cuantos = 0;

	while( a && fgets(s, sizeof(s), a) )
	{
		int leido, tipo = 1, esperado = 0;
		REVISAR(sscanf(s, "%39s %39s%n", motivo, orden, &leido) == 2, "no se entiende: %s", s);
		while( tipo < SIM_CANTIDAD_ORDENES && strcmp(orden, ORDENES[tipo]) )
			tipo++;
		while( esperado < SIM_CANTIDAD_MOTIVOS && strcmp(motivo, MOTIVOS[esperado]) )
			esperado++;
		REVISAR(tipo < SIM_CANTIDAD_ORDENES && esperado < SIM_CANTIDAD_MOTIVOS, "no se entiende: %s", s);
		SimOrden o = { tipo, {}, NULL, 0 };
		std::vector<int32_t> lista;
		bool en_lista = false;
		int n = 0;
		for( char *p = strtok(s+leido, " \n"); p; p = strtok(NULL, " \n") )
			if( !strcmp(p, ":") )
				en_lista = true;
			else if( en_lista )
				lista.push_back(atoi(p));
			else if( n < 5 )
				o.dato[n++] = atoi(p);
		o.unidades = lista.data();
		o.cantidad = lista.size();
		std::string pedido = orden;
		for( int i = 0; i < n; i++ )
			pedido += " " + std::to_string(o.dato[i]);
		for( int32_t u : lista )
			pedido += (u == lista[0] ? " : " : " ") + std::to_string(u);
		int m = sim->puedo(&o);
		REVISAR(m == esperado, "%s: tenía que ser %s, y puedo() dice %s", pedido.c_str(), motivo, m < 0 ? sim->error() : MOTIVOS[m]);
		if( esperado && (m = sim->ordenar(&o)) != esperado )
			REVISAR(false, "%s: tenía que ser %s, y ordenar() dice %s", pedido.c_str(), motivo, m < 0 ? sim->error() : MOTIVOS[m]);
		cuantos++;
	}
	REVISAR(cuantos, "no hay pedidos en %s", ruta);
	for( int32_t tipo : { -1, 0, int(SIM_CANTIDAD_ORDENES) } )
	{
		SimOrden o = { tipo, {}, NULL, 0 };
		REVISAR(sim->ordenar(&o) == SIM_MOTIVO_MAL_PEDIDA, "la orden %d no existe", tipo);
	}
	if( a )
		fclose(a);
	return cuantos;
}

static bool trae_ordenes(const char *ruta)		// o sólo dice qué partida es
{
	FILE *a = fopen(ruta, "r");
	char s[4000];
	bool alguna = false;
	while( a && fgets(s, sizeof(s), a) )
		alguna = alguna || (strncmp(s, "7ksim", 5) && !strchr(s, '=') && s[0] != '\n');
	if( a )
		fclose(a);
	return alguna;
}

static std::string leer(const std::string &ruta)
{
	std::string todo;
	char s[4096];
	size_t n;
	FILE *f = fopen(ruta.c_str(), "rb");
	while( f && (n = fread(s, 1, sizeof(s), f)) > 0 )
		todo.append(s, n);
	if( f )
		fclose(f);
	return todo;
}

// Guarda ahí mirando a "mira=x,y", y prueba que no pise nada sin permiso y que si falla no se pierda lo que había
static void probar_guardar(const SimApi *sim, const std::string &ruta)
{
	int32_t x = 100, y = 100;
	if( texto("mira") )
		sscanf(texto("mira"), "%d,%d", &x, &y);
	int32_t modo = 0, suelo = 0;
	if( texto("minimapa") )
		sscanf(texto("minimapa"), "%d,%d", &modo, &suelo);
	sim->minimapa(modo, suelo);
	std::string carpeta = ruta.substr(0, ruta.rfind('/')), nuevo = sim->nombre_para_guardar(carpeta.c_str());
	REVISAR(nuevo.size() == 12 && nuevo.substr(5) == "001.SAV", "propone el nombre \"%s\"", nuevo.c_str());
	REVISAR(sim->guardar(ruta.c_str(), x, y, 0) == SIM_SIGUE, "no se pudo guardar: %s", sim->error());
	std::string una = leer(ruta);
	REVISAR(una.size() > 100000, "la partida guardada tiene %d bytes", int(una.size()));
	REVISAR(sim->guardar(ruta.c_str(), 0, 0, 0) == SIM_ERROR && leer(ruta) == una, "pisó una partida guardada sin permiso");
	REVISAR(sim->guardar((carpeta + "/no-existe/X.SAV").c_str(), x, y, 1) == SIM_ERROR, "guardó en una carpeta que no existe");
	std::string otra = carpeta + "/" + nuevo;
	REVISAR(sim->guardar(otra.c_str(), x, y, 0) == SIM_SIGUE && nuevo != sim->nombre_para_guardar(carpeta.c_str()), "propone dos veces el mismo nombre");
	std::string parte = ruta + ".parte";		// no se puede escribir: es una carpeta
#ifdef _WIN32
	mkdir(parte.c_str());
#else
	mkdir(parte.c_str(), 0777);
#endif
	REVISAR(sim->guardar(ruta.c_str(), 0, 0, 1) == SIM_ERROR && leer(ruta) == una, "al fallar, se perdió la que había");
	rmdir(parte.c_str());
	REVISAR(sim->guardar(ruta.c_str(), x, y, 1) == SIM_SIGUE && leer(ruta).size() == una.size(), "no la reemplazó con permiso");
}

static std::string sustituir(std::string s)		// para JSON
{
	std::replace(s.begin(), s.end(), '\t', '|');
	return s;
}

static int falla_de(const SimApi *sim, const char *que)
{
	printf("{\"error\": \"%s\"}\n", que);
	fprintf(stderr, "%s: %s\n", que, sim->error());
	return 1;
}

// Las teclas de ir a algo y los grupos. Al final, lo que figura en la foto: el 2D también va a lo que está en la niebla
static void teclas(const SimApi *sim, const char *ruta)
{
	FILE *s = fopen(ruta, "w");
	const SimFoto *f = sim->foto();
	auto desde = [&](int clase, int recno) {
		for( const char *t = "KGYHFJ+-><"; *t; t++ )
		{
			const SimBuscado *b = sim->buscar(*t, clase == '0' ? 0 : clase, recno, 0);
			if( b )
				fprintf(s, "V %c %d %c | %c %d %d %d\n", clase, recno, *t, b->clase ? b->clase : '0', b->recno, b->x, b->y);
			else
				fprintf(s, "V %c %d %c | nada\n", clase, recno, *t);
		}
	};
	for( int i = 0; i < f->cantidad_pueblos; i++ )
		if( f->pueblos[i].espia )
			fprintf(s, "E p %d\n", f->pueblos[i].recno);
	for( int i = 0; i < f->cantidad_edificios; i++ )
		if( f->edificios[i].espia )
			fprintf(s, "E e %d\n", f->edificios[i].recno);
	int32_t cuantas;
	const SimNoticia *n = (const SimNoticia *) sim->detalle(SIM_DETALLE_NOTICIA, 0, 0, &cuantas);
	for( int i = 0; i < cuantas; i++ )
		fprintf(s, "C %d %d %d %d\n", n[i].cual, n[i].tipo, n[i].color1, n[i].color2);
	std::vector<int32_t> propias;
	desde('0', 0);
	for( int i = 0; i < f->cantidad_unidades; i++ )
		if( f->unidades[i].propia )
			desde('u', f->unidades[i].recno), propias.push_back(f->unidades[i].recno);
	for( int i = 0; i < f->cantidad_edificios; i++ )
		if( f->edificios[i].propio )
			desde('e', f->edificios[i].recno);
	for( int i = 0; i < f->cantidad_pueblos; i++ )
		if( f->pueblos[i].propio )
			desde('p', f->pueblos[i].recno);
	for( int i = 0; i < f->cantidad_sitios; i++ )
		desde('s', f->sitios[i].recno);
	for( int32_t r : propias )
	{
		const int32_t *suya = sim->tropa_de(r, &cuantas);
		std::vector<int32_t> tropa(suya, suya+cuantas);
		std::sort(tropa.begin(), tropa.end());
		fprintf(s, "T %d |", r);
		for( int32_t una : tropa )
			fprintf(s, " %d", una);
		fprintf(s, "\n");
	}
	auto armar = [&](int grupo, int cada, int resto) {
		std::vector<int32_t> van;
		for( size_t k = resto; k < propias.size(); k += cada )
			van.push_back(propias[k]);
		sim->agrupar(grupo, van.data(), van.size());
		f = sim->foto();
		fprintf(s, "G");
		std::string llama = " |";
		for( int32_t r : propias )
			for( int i = 0; i < f->cantidad_unidades; i++ )
				if( f->unidades[i].recno == r )
				{
					fprintf(s, " %d:%d", r, f->unidades[i].grupo);
					llama += f->unidades[i].grupo == grupo ? " " + std::to_string(r) : "";
				}
		fprintf(s, "%s\n", llama.c_str());
	};
	armar(1, 3, 0), armar(2, 3, 1), armar(9, 3, 2), armar(1, 2, 1), armar(2, 1, 0);
	for( int i = 0; i < f->cantidad_unidades; i++ )
		fprintf(s, "F u %d\n", f->unidades[i].recno);
	fclose(s);
}

// Lo que deja el menú al elegir "que=valor" uno detrás de otro
static bool tocar(const SimApi *sim, SimOpciones &o, SimAjustes &a, const char *toques)
{
	static const char *del_nivel = " reinos explorado niebla tesoro tesoro_rivales agresividad fryhtans reinos_al_azar recursos recursos_cerca pueblos resistencia "
		"surgen_pueblos surgen_reinos sucesos ";
	std::string todos = toques;

	sim->ajustar(&a, 0);
	o.ajustes = &a;
	for( char *t = strtok(&todos[0], " "); t; t = strtok(NULL, " ") )
	{
		std::string nombre(t, strcspn(t, "="));
		int32_t valor = atoi(t+nombre.size()+1), *donde = nombre == "raza" ? &o.raza : nombre == "color" ? &o.color : NULL;
#define SIM_AJUSTE(ajuste, desde, hasta) if( nombre == #ajuste ) donde = &a.ajuste;
		SIM_AJUSTES(SIM_AJUSTE)
#undef SIM_AJUSTE
		if( !donde )
			return false;
		if( nombre == "dificultad" )
			sim->ajustar(&a, valor);
		else
		{
			if( *donde != valor && strstr(del_nivel, (" " + nombre + " ").c_str()) )
				a.dificultad = 6;
			*donde = valor;
		}
	}
	return true;
}

static uint32_t suma_crc(const uint8_t *p, size_t largo)		// el CRC-32 de siempre, el de zlib
{
	static uint32_t tabla[256];
	if( !tabla[1] )
		for( uint32_t i = 0; i < 256; i++ )
		{
			uint32_t c = i;
			for( int k = 0; k < 8; k++ )
				c = c & 1 ? 0xEDB88320u ^ (c >> 1) : c >> 1;
			tabla[i] = c;
		}
	uint32_t c = ~0u;
	while( largo-- )
		c = tabla[(c ^ *p++) & 255] ^ (c >> 8);
	return ~c;
}

static std::vector<std::string> partir(const std::string &s, char donde)
{
	std::vector<std::string> r;
	size_t desde = 0;
	for( size_t i; (i = s.find(donde, desde)) != std::string::npos; desde = i+1 )
		r.push_back(s.substr(desde, i-desde));
	r.push_back(s.substr(desde));
	return r;
}

// "C clase" y la lista de temas; "E clase cual" y lo que dice esa lámina; "S lugar", y de ese escenario su renglón, sus dos rótulos y de qué se trata; y con
// fotos, "F clase cual ancho alto suma", con clase 0 las de los escenarios y 9 las de las lecciones. "T lugar", una lección: su renglón y de qué se trata; y
// "P lección página", cada una
static std::string lo_de_aprender(const SimApi *sim, bool fotos)
{
	std::string s;
	std::vector<std::string> escenarios = partir(sim->escenarios(""), '\n');
	std::string rotulos = std::string(sim->texto("dificultad")) + "\t";		// lo que devuelve vale hasta la próxima llamada
	rotulos += sim->texto("puntos_extra");
	for( size_t i = 0; i+1 < escenarios.size(); i++ )
	{
		std::string cual = partir(escenarios[i], '\t')[0], trata = sim->escenarios(cual.c_str());
		int ancho = 0, alto = 0;
		REVISAR(!trata.empty() && trata.find('\n') == std::string::npos, "%s: de qué se trata: \"%s\"", cual.c_str(), trata.c_str());
		s += "S " + std::to_string(i+1) + "\n" + escenarios[i] + "\n" + rotulos + "\n" + trata + "\n";
		const uint8_t *foto = fotos ? sim->dibujo('S', i+1, 0, &ancho, &alto) : NULL;
		if( foto )
			s += "F 0 " + std::to_string(i+1) + " " + std::to_string(ancho) + " " + std::to_string(alto) + " " + std::to_string(suma_crc(foto, ancho*alto*4)) + "\n";
	}
	std::vector<std::string> lecciones = partir(sim->lecciones(""), '\n');
	for( size_t i = 0; i+1 < lecciones.size(); i++ )
	{
		std::string cual = partir(lecciones[i], '\t')[0], trata = sim->lecciones(cual.c_str()), numero_ = std::to_string(i+1);
		std::vector<std::string> paginas = partir(sim->paginas(cual.c_str()), '\n');
		int ancho = 0, alto = 0;
		REVISAR(!trata.empty() && trata.find('\n') == std::string::npos && paginas.size() > 1, "la lección %s: \"%s\", %d páginas", cual.c_str(), trata.c_str(), int(paginas.size())-1);
		s += "T " + numero_ + "\n" + lecciones[i] + "\n" + trata + "\n";
		const uint8_t *foto = fotos ? sim->dibujo('T', i+1, 0, &ancho, &alto) : NULL;
		if( foto )
			s += "F 9 " + numero_ + " " + std::to_string(ancho) + " " + std::to_string(alto) + " " + std::to_string(suma_crc(foto, ancho*alto*4)) + "\n";
		for( size_t k = 1; k < paginas.size(); k++ )
		{
			std::string p = paginas[k-1];
			std::replace(p.begin(), p.end(), '\v', '\x1f');
			s += "P " + numero_ + " " + std::to_string(k) + "\n" + p + "\n";
			std::vector<std::string> partes = partir(p, '\t');
			bool con_boton = sim->dibujo('B', (i+1)*100 + k, 0, &ancho, &alto) != NULL;
			REVISAR((partes.size() == 3 || partes.size() == 5) && partes[0].empty() == partes[1].empty() && partes[0].empty() != con_boton, "la página %d de %s: %s", int(k), cual.c_str(), p.c_str());
		}
	}
	int32_t nada;
	REVISAR(lecciones.size() > 1 && !*sim->lecciones("NADA") && !*sim->paginas("NADA") && !*sim->paginas("") && !sim->dibujo('T', 0, 0, &nada, &nada)
		&& !sim->dibujo('T', lecciones.size(), 0, &nada, &nada) && !sim->dibujo('B', 9999, 0, &nada, &nada), "lecciones de más");
	REVISAR(escenarios.size() > 1 && !*sim->escenarios("SCENARIO/NADA.SCN") && !sim->dibujo('S', 0, 0, &nada, &nada) && !sim->dibujo('S', escenarios.size(), 0, &nada, &nada), "escenarios de más");
	for( int c = 0; c <= 9; c++ )
	{
		std::string temas = sim->enciclopedia(c, 0);
		int cuantos = std::count(temas.begin(), temas.end(), '\n') - 1, ancho = 0, alto = 0;
		REVISAR((c >= 1 && c <= 8) == (cuantos > 0), "la clase %d tiene %d temas", c, cuantos);
		REVISAR(!*sim->enciclopedia(c, cuantos+1) && !*sim->enciclopedia(c, -1) && !sim->dibujo('E', c*100 + cuantos+1, 0, &ancho, &alto), "la clase %d tiene temas de más", c);
		s += "C " + std::to_string(c) + "\n" + temas;
		for( int k = 1; k <= cuantos; k++ )
		{
			std::string cual = std::to_string(c) + " " + std::to_string(k);
			s += "E " + cual + "\n" + sim->enciclopedia(c, k);
			const uint8_t *foto = fotos ? sim->dibujo('E', c*100 + k, 0, &ancho, &alto) : NULL;
			REVISAR(foto || !fotos, "la lámina %s no tiene foto", cual.c_str());
			if( foto )
				s += "F " + cual + " " + std::to_string(ancho) + " " + std::to_string(alto) + " " + std::to_string(suma_crc(foto, ancho*alto*4)) + "\n";
		}
	}
	return s;
}

// ------------------------------------------------------------------ en red: red=crear, red=lan o red=DIRECCIÓN, con jugadores=2

#ifndef _WIN32
#include "por_internet.h"
static PorInternet internet;
#endif

static std::string etapa_de(const SimApi *sim)
{
	return partir(partir(sim->red_sala(), '\n')[0], '\t')[1];
}

// Sala, listos y a empezar. Los errores de la red son fallas: acá no hay nadie que mire
static bool hasta_empezar(const SimApi *sim, const SimOpciones &o)
{
	std::string como = texto("red");
	bool creo = como == "crear";
#ifndef _WIN32
	if( texto("internet") )		// el puerto del servidor de la sala, en esta PC. red=crear, unirse o mirar
	{
		internet.sim = sim, internet.puerto = texto("internet");
		internet.demora = numero("demora");
		if( texto("grabar") )
			internet.graba = fopen(texto("grabar"), "wb");
		if( texto("sala") )
			internet.nombre = texto("sala");
		internet.abierta = numero("abierta");
		int yo = internet.entrar(como, texto("clave") ? texto("clave") : "");
		if( !yo || sim->red_internet(&o, creo ? SIM_RED_CREA : como == "mirar" ? SIM_RED_MIRA : como == "entrar" ? SIM_RED_ENTRA : SIM_RED_INVITADO, yo, "La de Ana") != SIM_SIGUE )
			return false;
		if( como == "entrar" && numero("pueblo") )
			REVISAR(sim->red_elegir("raza", numero("pueblo")) == SIM_SIGUE && sim->red_elegir("color", 1) == SIM_SIGUE, "no se pudo elegir el pueblo");
		internet.andar();
	}
	else
#endif
	if( (creo ? sim->red_crear(&o, "La de Ana", texto("clave")) : sim->red_buscar(&o)) != SIM_SIGUE )
		return false;
	double limite = reloj() + 40e6;
	bool entro = creo || texto("internet"), puse = false, hable = false, mala = texto("clave") != NULL && !texto("internet");
	while( reloj() < limite )
	{
		if( sim->red_atender() != SIM_SIGUE )
			return false;
		std::vector<std::string> filas = partir(sim->red_sala(), '\n'), yo = partir(filas[0], '\t');
		int cuantos = filas.size() - 1 - (filas.back().empty() ? 1 : 0);
		if( yo[1] == "empieza" )
			return true;
		if( yo[1] == "cortada" )
		{
			fprintf(stderr, "se cortó: %s\n", yo[6].c_str());
			return false;
		}
		if( yo[1] == "conectando" && yo[6] == "clave" )
		{
			REVISAR(mala, "pidió una contraseña que no hacía falta");
			mala = false;
			sim->red_clave(texto("clave"));
		}
		if( !entro && (como != "lan" || *sim->red_partidas()) )
		{
			fprintf(stderr, "partidas a la vista: %s\n", sim->red_partidas());
			entro = true;
			if( sim->red_unirse(1, como == "lan" ? "" : como.c_str(), mala ? "no es ésta" : "") != SIM_SIGUE )
				return false;
		}
		if( yo[1] == "sala" && cuantos == numero("jugadores", 2) )
		{
			if( !hable )
			{
				hable = true;
				for( int i = 0; i < 100; i++, usleep(10000) )		// con tres o más, que terminen de conectarse entre ellos
					sim->red_atender();
				sim->red_elegir("raza", numero("raza", 3));
				sim->red_elegir("color", 7);		// los demás no lo consiguen
				REVISAR(sim->red_decir("¡Hola!") == SIM_SIGUE, "no se pudo hablar");
				if( creo )
				{
					SimAjustes a;
					sim->red_ajustes(&a);
					a.reinos = numero("reinos", 4);
					a.explorado = numero("explorado", 1), a.niebla = !a.explorado, a.surgen_reinos = 0;
					a.meta_aliados = texto("aliados") != NULL;
					REVISAR(sim->red_poner_ajustes(&a) == SIM_SIGUE && sim->red_elegir("mapa", numero("semilla", 1234)) == SIM_SIGUE, "no se pudieron cambiar los ajustes");
					if( numero("abierta") )
						REVISAR(sim->red_elegir("abierta", 1) == SIM_SIGUE, "no se pudo dejar abierta");
					if( texto("rango") )		// 100*la más lenta + la más rápida
						REVISAR(sim->red_elegir("velocidades", 2412) == SIM_ERROR && sim->red_elegir("velocidades", numero("rango")) == SIM_SIGUE, "no se pudo elegir entre qué velocidades");
				}
			}
			else if( !puse && partir(sim->red_charla(), '\n').size() > size_t(std::min(numero("jugadores", 2), 4)) && yo[7] == std::to_string(numero("semilla", 1234)) )
			{
				usleep(300000);		// que lleguen la raza y el color
				sim->red_atender();
				puse = sim->red_elegir("listo", 1) == SIM_SIGUE;
				fprintf(stderr, "%s%s", sim->red_sala(), sim->red_charla());
			}
			if( creo && yo[3] == "1" )
				REVISAR(sim->red_elegir("empezar", 1) == SIM_SIGUE, "no dejó empezar");
		}
		usleep(2000);
	}
	fprintf(stderr, "no se llegó a empezar: %s", sim->red_sala());
	return false;
}

static void (*atacar_red)(unsigned semilla, int cual) = NULL;

// Órdenes de todas las clases, al azar, sobre lo que haya. Las que se pueden, se dan
static int ordenar_al_azar(const SimApi *sim, const SimFoto *f, unsigned &azar)
{
	static const struct { int lista, cantidad; std::vector<const char *> datos; } TABLA[] =
	{
		{ 0, 0, {} },
#define SIM_ORDEN(NOMBRE, metodo, lista, cantidad, ...) { lista, cantidad, { __VA_ARGS__ } },
		SIM_ORDENES(SIM_ORDEN)
#undef SIM_ORDEN
	};
	auto dado = [&](int n) { azar = azar * 1103515245u + 12345u; return n > 0 ? int((azar >> 8) % n) : 0; };
	std::vector<int> mias, casas, pueblos;
	std::vector<std::pair<int,int>> donde;
	for( int i = 0; i < f->cantidad_unidades; i++ )
		if( f->unidades[i].propia )
			mias.push_back(f->unidades[i].recno), donde.push_back({ f->unidades[i].x/32, f->unidades[i].y/32 });
	for( int i = 0; i < f->cantidad_edificios; i++ )
		if( f->edificios[i].propio || !dado(4) )
			casas.push_back(f->edificios[i].recno);
	for( int i = 0; i < f->cantidad_pueblos; i++ )
		if( f->pueblos[i].propio || !dado(6) )
			pueblos.push_back(f->pueblos[i].recno);
	auto una = [&](const std::vector<int> &v) { return v.empty() ? 0 : v[dado(v.size())]; };

	int dadas = 0;
	for( int vez = 0; vez < 300 && dadas < 3; vez++ )
	{
		SimOrden o = {};
		o.tipo = 1 + dado(SIM_CANTIDAD_ORDENES-1);
		if( o.tipo == SIM_ORDEN_RETIRARSE || o.tipo == SIM_ORDEN_RENDIRSE || o.tipo == SIM_ORDEN_DESBANDAR || (o.tipo == SIM_ORDEN_VENDER && dado(20)) )
			continue;
		if( o.tipo == SIM_ORDEN_CONTESTAR && atacar_red && texto("internet") )		// nadie vende su reino: contra un tramposo hay que llegar hasta el final. Contestar lo prueban las partidas sin red
			continue;
		std::vector<int32_t> grupo;
		for( int n = 1 + dado(5); TABLA[o.tipo].lista && n--; )
			if( int u = una(mias) )
				if( std::find(grupo.begin(), grupo.end(), u) == grupo.end() )
					grupo.push_back(u);
		o.unidades = grupo.data();
		o.cantidad = grupo.size();
		int cual = mias.empty() ? 0 : dado(mias.size()), x = mias.empty() ? 100 : donde[cual].first, y = mias.empty() ? 100 : donde[cual].second, i = 0;
		for( std::string d : TABLA[o.tipo].datos )
		{
			int &v = o.dato[i++];
			if( d == "x" ) v = std::min(199, std::max(0, x + dado(31) - 15));
			else if( d == "y" ) v = std::min(199, std::max(0, y + dado(31) - 15));
			else if( d == "unidad" ) v = mias.empty() ? 0 : dado(5) ? mias[cual] : una(mias);
			else if( d == "barco" || d == "modelo" ) v = una(mias);
			else if( d == "pueblo" || d == "destino" ) v = una(pueblos);
			else if( d == "edificio" || d == "otro" || d == "fuerte" || d == "posada" || d == "mercado" || d == "torre" || d == "fabrica" || d == "sede" || d == "puerto" ) v = una(casas);
			else if( d == "espia" ) v = 1 + dado(20);
			else if( d == "tipo" || d == "tecnologia" ) v = 1 + dado(20);
			else if( d == "tema" ) v = 1 + dado(20);
			else if( d == "raza" ) v = 1 + dado(10);
			else if( d == "cantidad" ) v = 1 + dado(3);
			else if( d == "lealtad" ) v = 10 * dado(11);
			else if( d == "monto" ) v = 500 * (1 + dado(4));
			else if( d == "clase" )
			{
				int k = dado(4);
				v = k ? "uep"[k-1] : 0;
				o.dato[i] = k == 1 && f->cantidad_unidades ? f->unidades[dado(f->cantidad_unidades)].recno : k == 2 ? una(casas) : k == 3 ? una(pueblos) : 0;
				break;
			}
			else v = dado(8);
		}
		if( sim->puedo(&o) == SIM_MOTIVO_SE_PUEDE && sim->ordenar(&o) == SIM_MOTIVO_SE_PUEDE )
			dadas++;
	}
	return dadas;
}

// La biblioteca de ataque.mk: manda lo que no mandaría el juego. Con la de siempre no están, y las opciones no hacen nada
static void (*atacar)(unsigned semilla, int cuantas, int en_la_cola) = NULL;
static void (*contar_ataque)() = NULL;
static void (*sin_los_demas)(int desde) = NULL;

#ifndef _WIN32
#include <sys/wait.h>

// Lo que recibió alguien al entrar a una partida (grabar=), otra vez y sin servidor, con algunos números cambiados. Es lo que puede hacer un
// desconocido que crea una partida o que entra a la de uno. Cada vez en un proceso aparte: ninguno se puede romper ni colgar
static int entrada_rota(const SimApi *sim, const SimOpciones &o)
{
	std::vector<std::string> tramas;		// [clase] [de quién] [número, 4] datos
	FILE *a = fopen(texto("entrada"), "rb");
	for( uint32_t mide; a && fread(&mide, 4, 1, a) == 1; )
	{
		std::string t(mide, 0);
		if( fread(&t[0], 1, mide, a) != mide )
			break;
		for( size_t van = 0; van+4 <= t.size(); )
		{
			uint32_t n;
			memcpy(&n, &t[van], 4);
			tramas.push_back(t.substr(van+4, n));
			van += 4 + n;
		}
	}
	std::string papel = texto("papel");
	int veces = numero("veces", 100), mal = 0, empezadas = 0, cortadas = 0;
	std::vector<size_t> de_sala;		// hasta que empieza la partida
	size_t comienzo = tramas.size();
	for( size_t i = 0; i < tramas.size(); i++ )
	{
		uint32_t cual = 0;
		if( tramas[i][0] == 1 && tramas[i].size() >= 10 )
			memcpy(&cual, &tramas[i][6], 4);
		if( (cual >> 8) == 0x1f5a00 )
			de_sala.push_back(i);
		if( cual == 0x1f5a0001 )
			comienzo = i;
	}
	REVISAR(!de_sala.empty() && (papel == "crear" || comienzo < tramas.size()), "la grabación no sirve: %d tramas, %d de la sala", int(tramas.size()), int(de_sala.size()));
	for( int vez = 0; vez < veces && !de_sala.empty(); vez++ )
	{
		fflush(stdout), fflush(stderr);
		pid_t hijo = fork();
		if( !hijo )
		{
			alarm(40);
			uint64_t azar = (numero("azar", 1)*100003ull + vez) * 2654435761ull + 77;
			auto dado = [&](int n) { azar = azar*6364136223846793005ull + 1442695040888963407ull; return int((azar >> 33) % n); };
			static const int32_t bordes[] = { -2147483647-1, -32768, -129, -128, -100, -2, -1, 0, 1, 2, 3, 7, 8, 9, 10, 11, 20, 45, 100, 127, 128, 255, 256, 1000, 9999, 32767, 65535, 65536, 0x7fffffff };
			std::vector<std::string> son = tramas;
			for( int n = vez ? 1 + dado(3) : 0; n > 0; n-- )		// la primera, tal cual: tiene que empezar
			{
				std::string &t = son[papel != "crear" && dado(2) ? comienzo : de_sala[dado(de_sala.size())]];
				if( t.size() <= 10 || !dado(25) )
				{
					t.resize(6 + dado(t.size()-5));
					continue;
				}
				int ancho = 1 << dado(3), donde = 6 + (dado(8) ? 4 : 0) + dado(dado(2) ? std::min<int>(t.size()-10, 90) : t.size()-10);
				int32_t v = dado(6) ? bordes[dado(sizeof(bordes)/4)] : int32_t(azar >> 20);
				if( donde + ancho <= int(t.size()) )
					memcpy(&t[donde], &v, ancho);
			}
			fprintf(stderr, "vez %d\n", vez);
			if( sim->red_internet(&o, papel == "crear" ? SIM_RED_CREA : papel == "mirar" ? SIM_RED_MIRA : SIM_RED_INVITADO, papel == "crear" ? 1 : papel == "mirar" ? 255 : 2, "La de Ana") != SIM_SIGUE )
				_exit(3);
			auto entran = [&](size_t desde, size_t hasta) {
				for( size_t i = desde; i < hasta; i++ )
				{
					uint32_t n = son[i].size();
					std::string t((const char *) &n, 4);
					t += son[i];
					uint8_t *justo = (uint8_t *) malloc(t.size());		// justo: si se lee de más, el detector lo ve
					memcpy(justo, t.data(), t.size());
					sim->red_entra(justo, t.size());
					free(justo);
				}
			};
			size_t corte = papel == "crear" ? de_sala.back()+1 : son.size();		// lo de la partida, recién cuando quien la creó la empezó
			entran(0, corte);
			std::string etapa;
			for( int i = 0; i < 300 && etapa != "empieza" && etapa != "cortada"; i++ )
			{
				sim->red_atender();
				sim->red_charla();
				etapa = etapa_de(sim);
				if( papel == "crear" && i == 5 )
					sim->red_elegir("listo", 1);
				if( papel == "crear" && i > 5 )
					sim->red_elegir("empezar", 1);
				SimAjustes aj;
				sim->red_ajustes(&aj);
				usleep(500);
			}
			if( etapa != "empieza" )
				_exit(4);
			SimOpciones con = o;
			con.modo = SIM_RED;
			con.raza = con.reinos = con.terreno = con.tierra = con.dificultad = con.semilla = 0;
			if( sim->iniciar(&con) != SIM_SIGUE )
				_exit(4);
			entran(corte, son.size());
			int dados = 0;
			for( double desde = reloj(); dados < 150 && reloj() - desde < 300e3; )
			{
				int que = sim->paso();
				if( que == SIM_SIGUE )
				{
					desde = reloj();
					if( dados++ % 50 == 0 )
						sim->foto();
				}
				else if( que != SIM_ESPERA )
					break;
				else
					usleep(200);
			}
			_exit(dados >= 20 ? 0 : 4);
		}
		int fin = 0;
		waitpid(hijo, &fin, 0);
		int rc = WIFEXITED(fin) ? WEXITSTATUS(fin) : -WTERMSIG(fin);
		empezadas += rc == 0;
		cortadas += rc == 4;
		if( rc != 0 && rc != 4 )
			mal++, fprintf(stderr, "FALLA la vez %d (%s): %d%s\n", vez, papel.c_str(), rc, rc == -SIGALRM ? ", se colgó" : "");
		REVISAR(vez || rc == 0, "la entrada sin cambiar no llegó a jugar");
	}
	printf("{\"veces\": %d, \"jugadas\": %d, \"rechazadas\": %d, \"rotas\": %d}\n", veces, empezadas, cortadas, mal);
	return fallas || mal ? 1 : 0;
}
#endif

// Le propone la alianza a los demás y acepta las que llegan
static void aliarse(const SimApi *sim)
{
	int32_t cuantas;
	SimEstado e;
	sim->estado(&e);
	const SimMensaje *m = (const SimMensaje *) sim->detalle(SIM_DETALLE_MENSAJE, 0, 0, &cuantas);
	std::vector<int> contesta;
	for( int i = 0; i < cuantas; i++ )
		if( m[i].tema == 3 )		// TALK_PROPOSE_ALLIANCE_TREATY
			contesta.push_back(m[i].recno);
	for( int recno : contesta )
	{
		SimOrden si = { SIM_ORDEN_CONTESTAR, { recno, 1 }, NULL, 0 };
		sim->ordenar(&si);
	}
	for( int r = 1; r <= 7 && contesta.empty() && e.jugador == 1; r++ )
	{
		SimOrden pide = { SIM_ORDEN_PROPONER, { r, 3 }, NULL, 0 };
		if( r != e.jugador && sim->puedo(&pide) == SIM_MOTIVO_SE_PUEDE )
			sim->ordenar(&pide);
	}
}

static int en_red(const SimApi *sim, SimOpciones o)
{
	if( !hasta_empezar(sim, o) )
		return falla_de(sim, "la sala");
	o.modo = SIM_RED;
	o.raza = o.reinos = o.terreno = o.tierra = o.dificultad = o.semilla = 0;
	if( sim->iniciar(&o) != SIM_SIGUE )
		return falla_de(sim, "no empezó");
	unsigned azar = numero("azar", 1);
	int entrada = sim->red_entrada(), lugares = -1, sigue = SIM_SIGUE, dadas = 0, pasos = 0, amigos = 0, avisos = 0, espero = 0, avisaron_la_velocidad = 0;
	bool surgio = false;
	int morir_en = -1;
	double t0 = reloj(), desde = 0, peor = 0, al_dia = 0;
	SimEstado e;
	sim->estado(&e);
	fprintf(stderr, "soy el reino %d, velocidad %d\n", e.jugador, e.velocidad);
	while( sigue == SIM_SIGUE || sigue == SIM_ESPERA )
	{
		if( sigue == SIM_ESPERA )
		{
			if( !desde )
				desde = reloj(), espero++;
			peor = std::max(peor, reloj() - desde);
			std::string a = sim->red_aviso();
			if( texto("avisa") && strstr(a.c_str(), texto("avisa")) )
				avisaron_la_velocidad++;
			if( !a.empty() && avisos++ == 0 )
				fprintf(stderr, "aviso: %s", a.c_str());
			if( reloj() - desde > 60e6 )
				return falla_de(sim, "nadie contestó en un minuto");
			usleep(100);
		}
		else
		{
			desde = 0;
			if( !entrada && numero("ordenar", 5) && pasos % numero("ordenar", 5) == 0 )
				if( const SimFoto *f = sim->foto() )
					dadas += ordenar_al_azar(sim, f, azar);
			if( numero("aliarse") && pasos >= numero("aliarse") && pasos % 20 == 0 )
			{
				aliarse(sim);
				if( const SimFoto *f = sim->foto() )
				{
					amigos = 0;
					for( int i = 0; i < f->cantidad_reinos; i++ )
						amigos += !f->reinos[i].propio && f->reinos[i].relacion == 4;
				}
			}
			if( sin_los_demas && numero("solos") && pasos == numero("solos") )
				sin_los_demas(3);
			if( atacar && numero("atacar") )		// bien armadas, pero con cualquier cosa adentro: a todos les tiene que pasar lo mismo
				atacar(numero("azar", 1)*100000 + pasos, numero("atacar"), 1);
			if( atacar_red && texto("roto") && pasos == numero("en", 100) )
				atacar_red(numero("azar", 1), numero("roto"));
			if( numero("pausa") && pasos == numero("pausa") )		// en pausa no llega ningún cuadro, y vuelve sólo si alguien la saca
			{
				REVISAR(sim->red_velocidad(0) == SIM_SIGUE, "no hay pausa");
				for( int i = 0; i < numero("pausa_ms", 300); i++ )
				{
					REVISAR(sim->paso() == SIM_ESPERA, "anduvo en pausa");
					usleep(1000);
				}
				sim->red_velocidad(18);
			}
			if( numero("cambiar") && pasos == numero("cambiar") )		// a una que entra en las que eligió quien creó la partida, y antes a las que no
			{
				int lenta = numero("rango") / 100, rapida = numero("rango") % 100;
				sim->estado(&e);
				REVISAR(e.velocidad >= lenta && e.velocidad <= rapida, "empezó a %d", e.velocidad);
				REVISAR(sim->red_velocidad(rapida+1) == SIM_ERROR && sim->red_velocidad(lenta-1) == SIM_ERROR, "se pudo poner una velocidad de afuera");
				REVISAR(sim->red_velocidad(rapida) == SIM_SIGUE, "no se pudo cambiar la velocidad");
			}
			if( texto("avisa") && strstr(sim->red_aviso(), texto("avisa")) )
				avisaron_la_velocidad++;
			if( numero("retirarse") && pasos == numero("retirarse") )
			{
				SimOrden r = { SIM_ORDEN_RETIRARSE, {}, NULL, 0 };
				REVISAR(sim->ordenar(&r) == SIM_MOTIVO_SE_PUEDE, "no se puede retirar");
			}
#ifndef _WIN32
			if( numero("cortar") && pasos % numero("cortar") == numero("cortar")-1 )
				internet.cortar = true;
#endif
			if( numero("ritmo") && !entrada && pasos >= numero("frenar") )		// pasos por segundo, como al jugar
				usleep(1000000/numero("ritmo"));
			if( numero("morir") && pasos == numero("morir") )
				_exit(9);
		}
		sigue = sim->paso();
		pasos += sigue == SIM_SIGUE;
		mirar_eventos(sim, 0);
		if( sigue == SIM_ERROR )
			break;
		if( sim->red_entrada() == SIM_ENTRA_AL_DIA )		// como el 3D, que entre que la alcanza y que pide su reino arma el mundo
		{
			if( entrada != SIM_ENTRA_AL_DIA )
				al_dia = reloj();
			if( atacar_red && numero("basura") && entrada != SIM_ENTRA_AL_DIA )
				atacar_red(numero("azar", 1), 15 + numero("basura"));
			if( reloj() - al_dia >= numero("arma_ms")*1000.0 )
				sim->red_surgir();
		}
		if( entrada == SIM_ENTRA_PIDIO && numero("pide_y_se_va") )
		{
			usleep(400000);		// que salga
			_exit(9);
		}
		if( entrada && !sim->red_entrada() && numero("surge_y_se_va") )
			morir_en = pasos + numero("surge_y_se_va") - 1;
		if( pasos == morir_en )
			_exit(9);
		if( entrada && !sim->red_entrada() && sigue == SIM_TERMINADA )
			;
		else if( entrada && !sim->red_entrada() )
		{
			sim->estado(&e);
			surgio = true;
			fprintf(stderr, "surgió mi reino, el %d, en el cuadro %d, a los %.1f segundos\n", e.jugador, e.cuadro, (reloj()-t0)/1e6);
			int explorados = 0;
			if( const SimFoto *f = sim->foto() )
				for( int i = 0; i < SIM_MAPA*SIM_MAPA; i++ )
					explorados += f->capas[SIM_CAPA_VISTA].datos[i] != 0;
			if( texto("explorado") )		// ve lo que rodea a su pueblo, y nada de lo que pasó mientras repasaba
				REVISAR(numero("explorado") ? explorados == SIM_MAPA*SIM_MAPA : explorados > 50 && explorados < 4000, "ve %d casilleros", explorados);
			int mios = 0, rey = 0, fuertes = 0, raza = 0;
			if( const SimFoto *f = sim->foto() )
			{
				for( int i = 0; i < f->cantidad_pueblos; i++ )
					mios += f->pueblos[i].propio;
				for( int i = 0; i < f->cantidad_edificios; i++ )
					fuertes += f->edificios[i].propio;
				for( int i = 0; i < f->cantidad_reinos; i++ )
					if( f->reinos[i].propio && f->reinos[i].recno == e.jugador )
						rey++, raza = f->reinos[i].raza;
			}
			REVISAR(e.jugador && mios == 1 && fuertes == 1 && rey == 1, "surgió el reino %d con %d pueblos y %d edificios", e.jugador, mios, fuertes);
			REVISAR(numero("pueblo") == 0 || raza == numero("pueblo"), "surgió de la raza %d", raza);
			REVISAR(strstr(sim->nombre('r', e.jugador), texto("jugador")) != NULL, "mi rey se llama %s", sim->nombre('r', e.jugador));
		}
		entrada = sim->red_entrada();
		if( entrada == SIM_ENTRA_NO || entrada == SIM_ENTRA_NADIE )
		{
			fprintf(stderr, entrada == SIM_ENTRA_NO ? "no quedaba lugar\n" : "ya no juega nadie\n");
			sim->terminar();
#ifndef _WIN32
			internet.cerrar();
#endif
			return entrada == SIM_ENTRA_NO ? 7 : 8;
		}
		if( lugares != sim->red_lugares() && (lugares = sim->red_lugares()) >= 0 )
		{
			fprintf(stderr, "quedan %d lugares\n", lugares);
#ifndef _WIN32
			if( numero("abierta") || texto("red") == std::string("entrar") )
				internet.avisar_lugares = lugares;
#endif
		}
	}
	if( sigue == SIM_ERROR )
		return falla_de(sim, "se cortó");
	sim->estado(&e);
	REVISAR(!texto("avisa") || (avisaron_la_velocidad == 1 && e.velocidad == numero("rango") % 100), "del cambio de velocidad avisaron %d veces, y quedó en %d", avisaron_la_velocidad, e.velocidad);
	REVISAR(!texto("amigos") || amigos == numero("amigos"), "terminó con %d aliados", amigos);
	REVISAR(texto("red") != std::string("entrar") || surgio == (numero("basura") != 2), surgio ? "surgió un reino para quien mandó basura" : "no surgió mi reino");
	REVISAR(!texto("gana") || e.resultado == numero("gana"), "terminó en %d, y no en %d: %s", e.resultado, numero("gana"), sim->nombre('y', 0));
	REVISAR(!strstr(sim->red_aviso(), "distinta") && (!*sim->error() || (numero("tramposo") && strstr(sim->error(), "quedó afuera"))), "%s", sim->error());
#ifndef _WIN32
	if( texto("internet") )
		fprintf(stderr, "mensajes mandados: %d en %d pasos, %d cortes\n", int(internet.mandados), pasos, int(internet.cortes));
#endif
	printf("{\"cuadro\": %d, \"resultado\": %d, \"azar\": %d, \"jugador\": %d, \"dadas\": %d, \"esperas\": %d, \"peor_ms\": %.0f, \"segundos\": %.1f, \"velocidad\": %d, \"fallas\": %d}\n",
		e.cuadro, e.resultado, e.azar, e.jugador, dadas, espero, peor/1000, (reloj()-t0)/1e6, e.velocidad, fallas);
	sim->terminar();
#ifndef _WIN32
	internet.cerrar();
#endif
	return fallas ? 1 : 0;
}

int main(int argc, char **argv)
{
	for( int i = 2; i < argc; i++ )
	{
		const char *igual = strchr(argv[i], '=');
		if( igual )
			opciones[std::string(argv[i], igual - argv[i])] = igual+1;
	}
	void *lib = argc > 1 ? dlopen(argv[1], RTLD_NOW | RTLD_LOCAL) : NULL;
	if( !lib )
	{
		fprintf(stderr, "%s\n", argc > 1 ? dlerror() : "falta la biblioteca");
		return 2;
	}
	const SimApi *sim = ((const SimApi *(*)(void)) dlsym(lib, "sim_api"))();
	*(void **) &atacar = dlsym(lib, "atacar");
	*(void **) &atacar_red = dlsym(lib, "atacar_red");
	*(void **) &contar_ataque = dlsym(lib, "contar_ataque");
	*(void **) &sin_los_demas = dlsym(lib, "sin_los_demas");
	if( sim->version != SIM_VERSION || chdir("/") )		// la carpeta actual no puede importar
		return 2;

	if( texto("escrito") )
		sim = que_anota(sim);

	SimOpciones o;
	memset(&o, 0, sizeof(o));
	o.datos = texto("datos");
	o.config = texto("config");
	o.partida = texto("partida");
	o.ordenes = texto("ordenes");
	o.idiomas = texto("idiomas");
	o.idioma = texto("idioma");
	o.modo = numero("modo");
	o.semilla = numero("semilla", 1234);
	o.dificultad = numero("dificultad");
	o.reinos = numero("reinos");
	o.raza = numero("raza");
	o.terreno = numero("terreno");
	o.tierra = numero("tierra");
	o.informe = texto("informe");
	o.partes = texto("partes");
	o.cada = numero("cada");
	o.cuadros = numero("cuadros");
	o.jugador = texto("jugador");
	SimAjustes ajustes = {};
	if( texto("toques") && !tocar(sim, o, ajustes, texto("toques")) )
		return falla_de(sim, "no se entienden los toques");

#ifndef _WIN32
	if( texto("entrada") )
		return entrada_rota(sim, o);
#endif
	if( texto("red") )
		return en_red(sim, o);

	std::string aprender;
	if( texto("aprender") )
	{
		REVISAR(!*sim->enciclopedia(1, 1), "hay Enciclopedia antes de preparar()");
		if( sim->preparar(&o) != SIM_SIGUE )
			return falla_de(sim, "no se preparó");
		FILE *a = fopen(texto("aprender"), "w");
		static std::string codigos = texto("codigos");		// la partida empieza en el último
		for( char *c = strtok(&codigos[0], ","); c; c = strtok(NULL, ",") )
		{
			REVISAR(sim->idioma(c), "no está el idioma %s", c);
			fprintf(a, "I %s\n%s", c, lo_de_aprender(sim, !o.idioma).c_str());		// las fotos, una vez
			o.idioma = c;
		}
		fclose(a);
	}

	for( const std::string &otra : partir(texto("antes") ? texto("antes") : "", ',') )
	{
		if( otra.empty() )
			continue;
		SimOpciones a = {};
		std::string cual = otra.substr(2);
		a.datos = o.datos;
		a.config = o.config;
		a.idiomas = o.idiomas;
		a.idioma = o.idioma;
		a.modo = atoi(otra.c_str());
		a.partida = cual.c_str();
		a.jugador = "Ana";
		REVISAR(sim->iniciar(&a) == SIM_SIGUE, "%s: %s", otra.c_str(), sim->error());
		for( int i = 0; i < 100; i++ )
			sim->paso();
		sim->terminar();
	}
	if( texto("aprender") )		// después de "antes": un escenario queda como jugado
		aprender = lo_de_aprender(sim, false);

	for( int vez = 0; vez < numero("veces", 1); vez++ )
	{
		double t0 = ahora();
		if( sim->iniciar(&o) != SIM_SIGUE )
			return falla_de(sim, "no empezó");
		double arranque = ahora() - t0;
		if( texto("poderes") )
			poderes(sim, texto("poderes"));

		Medida pasos, fotos, solas;
		std::map<int, SimUnidad> antes;
		std::vector<std::vector<uint8_t>> copia(SIM_CANTIDAD_CAPAS);
		int vista = 0, sigue = SIM_SIGUE, faltan = numero("pasos", -1), unidades = 0, edificios = 0, vistas = 0;
		int proyectiles = 0, efectos = 0, ruinas = 0, seguidas = 0;
		SimEstado e;
		bool con_foto = numero("foto", 1);
		const SimFoto *f = sim->foto();
		if( texto("pedidos") )
			pedidas = probar_pedidos(sim, texto("pedidos"));
		if( texto("ordenes") )		// mientras se repite una grabación no manda nadie más. Una orden que no existe: así nunca entra
		{
			SimOrden o = { SIM_ORDEN_NINGUNA, {}, NULL, 0 };
			REVISAR(sim->ordenar(&o) == (trae_ordenes(texto("ordenes")) ? SIM_MOTIVO_REPITIENDO : SIM_MOTIVO_MAL_PEDIDA), "se puede mandar en medio de una repetición");
		}
		if( texto("mandar") )
		{
			SimOrden o = {};
			while( ++o.tipo < SIM_CANTIDAD_ORDENES && strncmp(texto("mandar"), ORDENES[o.tipo], strcspn(texto("mandar"), " ")) ) {}
			if( const char *dato = strchr(texto("mandar"), ' ') )
				o.dato[0] = atoi(dato);
			REVISAR(sim->ordenar(&o) == SIM_MOTIVO_SE_PUEDE, "no se puede %s", texto("mandar"));
		}
		int32_t nada;
		REVISAR(!*sim->reporte(SIM_REPORTE_FINAL, 0, 0) && !sim->dibujo('L', 0, 0, &nada, &nada) && !*sim->salon(""), "hay un final antes de terminar");
		while( sigue == SIM_SIGUE && faltan-- )
		{
			sim->estado(&e);
			if( texto("guardar") && int(pasos.us.size()) == numero("guardar_en") )
			{
				if( numero("traspasar") )
					REVISAR(sim->traspasar(texto("guardar"), 100, 100) == SIM_SIGUE, "no se pudo traspasar: %s", sim->error());
				else
					probar_guardar(sim, texto("guardar"));
			}
			if( texto("dejar") && int(pasos.us.size()) == numero("dejar") )
			{
				int32_t pagina;
				REVISAR(sim->leccion(&pagina) > 0 && pagina == 1, "no está en una lección");
				sim->pasar_pagina(3), sim->pasar_pagina(0), sim->pasar_pagina(1000);
				REVISAR(sim->leccion(&pagina) > 0 && pagina == 3, "está en la página %d", pagina);
				REVISAR(sim->dejar_leccion() == SIM_SIGUE && !sim->leccion(&pagina), "no se salió de la lección");
			}
			if( atacar && numero("atacar") )
				atacar(numero("azar", 1)*100000 + pasos.us.size(), numero("atacar"), 0);
			double t1 = ahora();
			sigue = sim->paso();
			if( sigue == SIM_TERMINADA && numero("seguir") && sim->seguir() == SIM_SIGUE )
			{
				seguidas++;
				int antes = e.cuadro;
				sim->estado(&e);
				sigue = e.cuadro == antes ? sim->paso() : int(SIM_SIGUE);		// si se rindió, el paso quedó por dar
			}
			double t2 = ahora();
			pasos.us.push_back(t2-t1);
			if( sigue == SIM_ERROR )
				return falla_de(sim, "se cortó");
			if( numero("consultas") && sigue == SIM_SIGUE )
				consultar(sim, pasos.us.size());
			mirar_eventos(sim, e.cuadro);
			SimEstado ahora_;
			if( texto("solas") && sim->estado(&ahora_) == SIM_SIGUE && ahora_.toca_guardar )
			{
				double t = ahora();
				REVISAR(sim->guardar_sola(texto("solas"), 100, 100) == SIM_SIGUE, "no guardó sola: %s", sim->error());
				solas.us.push_back(ahora() - t);
			}
			if( !con_foto )
				continue;
			t2 = ahora();
			if( !(f = sim->foto()) )
				return falla_de(sim, "sin foto");
			fotos.us.push_back(ahora()-t2);
			vistas++;
			unidades = std::max(unidades, f->cantidad_unidades);
			edificios = std::max(edificios, f->cantidad_edificios);
			proyectiles += f->cantidad_proyectiles;
			efectos += f->cantidad_efectos;
			ruinas += f->cantidad_ruinas;
			revisar_pasajeros(f);
			if( vistas % 97 == 1 || vistas % 97 == 2 )		// dos seguidas, para comprobar "antes"
			{
				if( vistas % 97 == 1 )
				{
					antes.clear();
					for( int i = 0; i < f->cantidad_unidades; i++ )
						antes[f->unidades[i].id] = f->unidades[i];
				}
				else
					revisar(f, antes);
				revisar_cambios(f, copia, vista);
			}
		}
		if( contar_ataque && numero("atacar") )
			contar_ataque();
		REVISAR(aprender.empty() || lo_de_aprender(sim, false) == aprender, "en medio de una partida, la Enciclopedia es otra");
		if( texto("escrito") )
			nombrar_todo(sim);
		if( f && texto("volcar") )
			volcar(f, texto("volcar"));
		if( f && texto("paneles") )
			paneles(sim, f, texto("paneles"));
		if( texto("teclas") )
			teclas(sim, texto("teclas"));
		if( texto("final") )
		{
			FILE *a = fopen(texto("final"), "w");
			fprintf(a, "%s\nW\n", sim->nombre('y', 0));
			fprintf(a, "%s\nW\n", sim->reporte(SIM_REPORTE_FINAL, 0, 0));
			fprintf(a, "%s\n", sim->reporte(SIM_REPORTE_FINAL, 1, 0));
			fclose(a);
			a = fopen((std::string(texto("final")) + ".salon").c_str(), "w");
			fprintf(a, "%sW\n", sim->salon(""));
			fputs(sim->salon((std::string(texto("config")) + "/HALLFAME.DAT").c_str()), a);
			fclose(a);
			int32_t ancho = 0, alto = 0;
			if( const uint8_t *puntos = sim->dibujo('L', 0, 0, &ancho, &alto) )
			{
				a = fopen((std::string(texto("final")) + ".lamina").c_str(), "wb");
				fwrite(puntos, 4, ancho*alto, a);
				fclose(a);
			}
		}
		if( texto("dicen") )
		{
			std::string cuales = texto("dicen");
			for( char *r = strtok(&cuales[0], ","); r; r = strtok(NULL, ",") )
				printf("{\"archivo\": \"%s\"}\n", sustituir(sim->que_partida(r)).c_str());
		}
		if( texto("sorteos") )		// abrir y cerrar un informe secreto muchas veces: cuándo delata al espía
		{
			std::string salio;
			size_t van = 0;
			for( int i = 0; i < 40; i++ )
			{
				REVISAR(sim->mirar_secretos(numero("sorteos"), SIM_REPORTE_PUEBLOS) && sim->mirando() == numero("sorteos"), "el espía %d no puede mirar", numero("sorteos"));
				sim->mirar_secretos(0, 0);
				sim->aplicar();
				std::string g = sim->grabacion();
				size_t ahora_ = 0;
				for( size_t k = 0; (k = g.find(" delatar ", k)) != std::string::npos; k++ )
					ahora_++;
				salio += ahora_ > van ? '1' : '0';
				van = ahora_;
			}
			printf("{\"sorteos\": \"%s\"}\n", salio.c_str());
		}
		if( texto("reportes") )		// renglones "cual modo elegido espía"
		{
			FILE *a = fopen(texto("reportes"), "r"), *b = fopen((std::string(texto("reportes")) + ".puente").c_str(), "w");
			int cual, modo, elegido, espia;
			while( fscanf(a, "%d %d %d %d", &cual, &modo, &elegido, &espia) == 4 )
			{
				if( espia )		// las cartas son otra solapa del de reinos
					REVISAR(sim->mirar_secretos(espia, cual == SIM_REPORTE_CARTAS ? int(SIM_REPORTE_REINOS) : cual), "el espía %d no puede mirar el reporte %d", espia, cual);
				fprintf(b, "R %d %d %d %d\n%s\n", cual, modo, elegido, espia, con_etnias(sim, sim->reporte(cual, modo, elegido)).c_str());
				sim->mirar_secretos(0, 0);
			}
			fclose(a);
			fclose(b);
		}
		sim->estado(&e);
		int32_t vista_x = -1, vista_y = -1;
		sim->vista(&vista_x, &vista_y);
		printf("{\"cuadro\": %d, \"fecha\": \"%04d-%02d-%02d\", \"resultado\": %d, \"azar\": %d, \"jugador\": %d, \"altura_exacta\": %d, "
			"\"unidades\": %d, \"edificios\": %d, \"proyectiles\": %d, \"efectos\": %d, \"ruinas\": %d, \"arranque_ms\": %.0f, \"paso_us\": %s, \"foto_us\": %s, \"seguidas\": %d, \"consultadas\": %d, \"solas_us\": %s, \"vista\": [%d, %d], \"minimapa\": [%d, %d], \"puntaje\": %d, \"fallas\": %d}\n",
			e.cuadro, e.anio, e.mes, e.dia, e.resultado, e.azar, e.jugador, e.altura_exacta, unidades, edificios, proyectiles, efectos, ruinas, arranque/1000,
			pasos.json().c_str(), fotos.json().c_str(), seguidas, pedidas, solas.json().c_str(), vista_x, vista_y, e.minimapa, e.minimapa_en_el_suelo, sim->dificultad(&ajustes), fallas);
		fflush(stdout);
		if( texto("despues") )
			pedidas += probar_pedidos(sim, texto("despues"));
		if( texto("grabar") )		// lo que se jugó, para compararlo con lo que se repitió
		{
			FILE *g = fopen(texto("grabar"), "w");
			fputs(sim->grabacion(), g);
			fclose(g);
		}
		sim->terminar();
		REVISAR(aprender.empty() || lo_de_aprender(sim, false) == aprender, "después de una partida, la Enciclopedia es otra");
	}
	if( texto("escrito") )
	{
		FILE *a = fopen(texto("escrito"), "w");
		for( const std::string &s : escrito )
			fprintf(a, "%s\n", s.c_str());
		fclose(a);
	}
	return fallas ? 1 : 0;
}
