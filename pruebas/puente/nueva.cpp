// Empieza una partida nueva en el 2D como una persona: del menú principal a las cuatro hojas de opciones, con clics y teclas, y Comenzar
// (7k-moderno, GPL-2.0-or-later). Se enlaza con los .o ya compilados usando --wrap: no toca juego/. La usa "./sk probar puente" para
// comprobar que con las mismas opciones y el mismo número de mapa el 3D empieza la misma partida.
//
//   TOQUES="raza=4 color=3 dificultad=3 niebla=0" NOMBRE="Ana" MAPA="12.345" SALIDA=ruta 7kaa-nueva -win -noaudio -speed 99 ...
//
// TOQUES: qué se elige, en ese orden. Los nombres y los valores son los de SIM_AJUSTES (frente3d/puente/sim/sim.h), más raza y color.
// SALIDA: con qué empezó, "nombre=valor" por renglón. Sale con 3 si un clic no hizo lo que tenía que hacer.
#include <ALL.h>
#define private public
#define protected public
#include <OMOUSE.h>
#undef private
#undef protected
#include <OBATTLE.h>
#include <OCONFIG.h>
#include <OGAME.h>
#include <OINFO.h>
#include <ORACERES.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <string>
#include <functional>
#include <vector>

enum { BASICAS, AVANZADAS, AVANZADAS_2, OBJETIVOS };
enum { DE_NIVEL = 1 };		// tocarla deja la dificultad a medida

static Config va;		// lo que tendría que quedar

// Dónde está cada cosa en OGAMSING.cpp
static const struct
{
	const char *nombre;
	std::function<int()> ahora;
	std::function<void(int)> poner;
	int hoja, x, y;		// del valor "primero"; si es de sumar y restar, de «+»
	int paso, primero;		// cuánto se corre por cada valor. 0: se suma y se resta, y «-» está al lado
	int de_nivel;
}
cosas[] =
{
#define CAMPO(c) [] { return int(va.c); }, [](int v) { va.c = v; }
	{ "color",           CAMPO(player_nation_color),         BASICAS, 195, 287, 35, 1, 0 },
	{ "reinos",          [] { return va.ai_nation_count+1; }, [](int v) { va.ai_nation_count = v-1; }, BASICAS, 595, 287, 0, 0, DE_NIVEL },
	{ "terreno",         CAMPO(terrain_set),                 BASICAS, 168, 399, 78, 1, 0 },
	{ "tierra",          CAMPO(land_mass),                   BASICAS, 439, 399, 78, 1, 0 },
	{ "explorado",       CAMPO(explore_whole_map),           AVANZADAS, 335, 227, -78, 1, DE_NIVEL },
	{ "niebla",          CAMPO(fog_of_war),                  AVANZADAS, 335, 259, -78, 1, DE_NIVEL },
	{ "tesoro",          CAMPO(start_up_cash),               AVANZADAS, 335, 291, 78, 1, DE_NIVEL },
	{ "tesoro_rivales",  CAMPO(ai_start_up_cash),            AVANZADAS, 335, 323, 78, 1, DE_NIVEL },
	{ "agresividad",     CAMPO(ai_aggressiveness),           AVANZADAS, 335, 355, 78, 1, DE_NIVEL },
	{ "fryhtans",        CAMPO(monster_type),                AVANZADAS, 335, 387, 78, 0, DE_NIVEL },
	{ "reinos_al_azar",  CAMPO(random_start_up),             AVANZADAS, 335, 419, -78, 1, DE_NIVEL },
	{ "recursos",        CAMPO(start_up_raw_site),           AVANZADAS_2, 368, 224, 0, 0, DE_NIVEL },
	{ "recursos_cerca",  CAMPO(start_up_has_mine_nearby),    AVANZADAS_2, 332, 256, -78, 1, DE_NIVEL },
	{ "pueblos",         CAMPO(start_up_independent_town),   AVANZADAS_2, 332, 288, 78, 0, DE_NIVEL },
	{ "resistencia",     CAMPO(independent_town_resistance), AVANZADAS_2, 332, 320, 78, 1, DE_NIVEL },
	{ "surgen_pueblos",  CAMPO(new_independent_town_emerge), AVANZADAS_2, 332, 352, -78, 1, DE_NIVEL },
	{ "surgen_reinos",   CAMPO(new_nation_emerge),           AVANZADAS_2, 332, 384, -78, 1, DE_NIVEL },
	{ "sucesos",         CAMPO(random_event_frequency),      AVANZADAS_2, 332, 416, 78, 0, DE_NIVEL },
	{ "meta_fryhtans",   CAMPO(goal_destroy_monster),        OBJETIVOS, 214, 302, 1, 0, 0 },
	{ "meta_poblacion",  CAMPO(goal_population_flag),        OBJETIVOS, 214, 335, 1, 0, 0 },
	{ "cuanta_poblacion", CAMPO(goal_population),            OBJETIVOS, 529, 330, 0, 0, 0 },
	{ "meta_economia",   CAMPO(goal_economic_score_flag),    OBJETIVOS, 214, 368, 1, 0, 0 },
	{ "cuanta_economia", CAMPO(goal_economic_score),         OBJETIVOS, 529, 362, 0, 0, 0 },
	{ "meta_puntaje",    CAMPO(goal_total_score_flag),       OBJETIVOS, 214, 401, 1, 0, 0 },
	{ "cuanto_puntaje",  CAMPO(goal_total_score),            OBJETIVOS, 529, 394, 0, 0, 0 },
	{ "meta_plazo",      CAMPO(goal_year_limit_flag),        OBJETIVOS, 214, 433, 1, 0, 0 },
	{ "cuantos_anios",   CAMPO(goal_year_limit),             OBJETIVOS, 529, 426, 0, 0, 0 },
};

static void clic(int x, int y)
{
	mouse.cur_x = x;
	mouse.cur_y = y;
	mouse.click_buffer[LEFT_BUTTON].count = 0;		// que dos seguidos no sean un doble clic
	mouse.add_event(LEFT_BUTTON);
}

static std::vector<std::function<void()>> pasos;		// uno cada tantas vueltas
static size_t van;

static void a_la_hoja(int cual)
{
	static const int x[] = { 157, 300, 440, 585 };
	static int esta = BASICAS;
	if( cual != esta )
		pasos.push_back([=] { clic(x[cual], 157); });
	esta = cual;
}

static void salir(const char *por, const char *que)
{
	fprintf(stderr, "MAL %s: %s\n", por, que);
	_Exit(3);
}

static void tocar(const std::string &nombre, int valor)
{
	static const char razas[MAX_RACE] = { RACE_CHINESE, RACE_EGYPTIAN, RACE_GREEK, RACE_JAPANESE, RACE_MAYA, RACE_INDIAN, RACE_NORMAN, RACE_PERSIAN, RACE_VIKING, RACE_ZULU };

	if( nombre == "raza" )
	{
		int i = std::string(razas, MAX_RACE).find(char(valor));
		a_la_hoja(BASICAS);
		pasos.push_back([=] { clic(222+i%5*78+39, 205+i/5*32+16); });
		va.race_id = valor;
		return;
	}
	if( nombre == "dificultad" )
	{
		a_la_hoja(BASICAS);
		pasos.push_back([=] { clic(205+(valor-1)*78+39, 335+16); });
		va.change_difficulty(valor-1);
		return;
	}
	for( const auto &c : cosas )
	{
		if( nombre != c.nombre )
			continue;
		a_la_hoja(c.hoja);
		if( c.hoja == OBJETIVOS && c.paso )
		{
			if( c.ahora() != valor )
				pasos.push_back([=] { clic(c.x+9, c.y+9); });
		}
		else if( c.paso )
		{
			int lugar = nombre == "pueblos" ? (valor == 30) + (valor >= 15) : abs(valor - c.primero);
			if( c.ahora() != valor )
				pasos.push_back([=] { clic(c.x + lugar*abs(c.paso) + abs(c.paso)/2, c.y+16); });
		}
		else
			for( int n = c.ahora(); n != valor; )		// de a uno, como lo hace cada botón
			{
				int mas = n < valor, cuanto = nombre == "cuantos_anios" ? (n >= 20+!mas ? 5 : 1) : nombre == "cuanto_puntaje" ? (n >= 2000+!mas ? 500 : 100)
					: c.hoja == OBJETIVOS ? 100 : 1;
				pasos.push_back([=] { clic(c.x + (mas ? 0 : 35) + 17, c.y+16); });
				n += mas ? cuanto : -cuanto;
				if( pasos.size() > 1000 )
					salir(c.nombre, "a ese número no se llega de a pasos");
			}
		if( c.de_nivel && c.ahora() != valor )
			va.difficulty_level = OPTION_CUSTOM;
		c.poner(valor);
		return;
	}
	salir(nombre.c_str(), "no existe");
}

static void escribir(int hoja, const char *que)
{
	a_la_hoja(hoja);
	pasos.push_back([=] { mouse.add_typing_event(const_cast<char *>(que), misc.get_time()); });
	pasos.insert(pasos.end(), strlen(que)/4 + 1, [] {});		// el campo lee una letra por vuelta
}

static void preparar()
{
	pasos.push_back([] { clic(400, 230); });		// un jugador
	pasos.push_back([] { clic(400, 285); });		// partida nueva
	pasos.push_back([] { va = config; if( va.difficulty_level != OPTION_CUSTOM ) va.change_difficulty(va.difficulty_level); });
}

extern "C" {

int __real__ZN5Mouse9get_eventEv(Mouse *);
int __wrap__ZN5Mouse9get_eventEv(Mouse *self)
{
	static int vueltas;
	if( pasos.empty() )
		preparar();
	if( ++vueltas % 4 == 2 && mouse.left_press )
		mouse.add_event(LEFT_BUTTON_RELEASE);
	if( vueltas % 4 == 0 && van < pasos.size() )
	{
		pasos[van++]();
		if( van == 3 )		// recién ahí se sabe de dónde se parte
		{
			std::string toques = getenv("TOQUES") ? getenv("TOQUES") : "";
			if( *getenv("NOMBRE") )
				escribir(BASICAS, getenv("NOMBRE"));
			for( char *t = strtok(&toques[0], " "); t; t = strtok(NULL, " ") )
				tocar(std::string(t, strcspn(t, "=")), atoi(strchr(t, '=')+1));
			if( *getenv("MAPA") )
				escribir(AVANZADAS, getenv("MAPA"));
			pasos.push_back([] { clic(275, 555); });		// comenzar
		}
	}
	if( vueltas > 20000 && van )
		salir("el menú", "no empezó la partida");
	return __real__ZN5Mouse9get_eventEv(self);
}

void __real__ZN6Battle3runEP13NewNationParai(Battle *, NewNationPara *, int);
void __wrap__ZN6Battle3runEP13NewNationParai(Battle *self, NewNationPara *red, int cuantos)
{
	FILE *f = fopen(getenv("SALIDA"), "w");
	Config quedo = config;
	fprintf(f, "semilla=%d\nraza=%d\njugador=%s\npuntaje=%d\ndificultad=%d\n", info.random_seed, config.race_id, config.player_name, config.difficulty_rating,
		config.difficulty_level+1);
	if( quedo.race_id != va.race_id || quedo.difficulty_level != va.difficulty_level )
		salir("raza o dificultad", "no quedó la que se eligió");
	for( const auto &c : cosas )
	{
		int espera = c.ahora();
		std::swap(va, quedo);
		fprintf(f, "%s=%d\n", c.nombre, c.ahora());
		if( c.ahora() != espera )
			salir(c.nombre, (std::to_string(c.ahora()) + ", y se eligió " + std::to_string(espera)).c_str());
		std::swap(va, quedo);
	}
	fclose(f);
	van = pasos.size();
	__real__ZN6Battle3runEP13NewNationParai(self, red, cuantos);
}

}
