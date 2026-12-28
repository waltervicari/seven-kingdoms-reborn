// Cambia una sola cosa en medio de una partida, para comprobar que la prueba de simulación lo nota y
// dice qué parte fue (7k-moderno, GPL-2.0-or-later). Se enlaza con los .o ya compilados usando --wrap:
// no toca juego/. Lo arma y corre "./sk probar simulacion".
// Variables: CUADRO (después de cuál) y ALTERAR: qué parte, con el nombre de StateHash.cpp o "azar"; "todas"
// las cambia de a una, escribe en ALTERADAS qué sumas se movieron con cada una y termina.
#include <ALL.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <OBULLET.h>
#include <OCONFIG.h>
#include <OFIRM.h>
#include <OFIRMRES.h>
#include <OGODRES.h>
#include <OINFO.h>
#include <OMISC.h>
#include <OMONSRES.h>
#include <ONATION.h>
#include <ONEWS.h>
#include <ORACERES.h>
#include <ORAWRES.h>
#include <OREBEL.h>
#include <OREGION.h>
#include <OSITE.h>
#include <OSPATH.h>
#include <OSPY.h>
#include <OSYS.h>
#include <OTALKRES.h>
#include <OTECHRES.h>
#include <OTORNADO.h>
#include <OTOWN.h>
#include <OUNITRES.h>
#include <OUNIT.h>
#include <OWEATHER.h>
#include <OWORLD.h>
#include <StateHash.h>
#include <string>
#include <vector>

template <class T> static int primero(T& a)
{
	for( int i=1 ; i<=a.size() ; i++ )
		if( !a.is_deleted(i) )
			return i;
	fprintf(stderr, "no hay ninguno para cambiar\n");
	exit(3);
}

static const struct { const char *parte; void (*cambiar)(); } cambios[] =
{
	{ "azar",        []() { misc.set_random_seed(12345); } },
	{ "partida",     []() { config.goal_year_limit_flag = 1; info.goal_deadline = 1<<28; } },
	{ "mapa",        []() { world.get_loc(100, 100)->power_nation_recno ^= 1; } },
	{ "clima",       []() { weather.quake_x++; } },
	{ "sitios",      []() { site_array[primero(site_array)]->reserve_qty++; } },
	{ "caminos",     []() { seek_path.total_node_avail--; } },
	{ "tecnologias", []() { tech_res[1]->nation_research_progress_array[0] += 1; } },
	{ "unidades",    []() { unit_array[primero(unit_array)]->hit_points -= 1; } },
	{ "proyectiles", []() { bullet_array.add(new Bullet); } },
	{ "edificios",   []() { firm_array[primero(firm_array)]->hit_points -= 1; } },
	{ "pueblos",     []() { town_array[primero(town_array)]->race_loyalty_array[0] += 1; } },
	{ "reinos",      []() { nation_array[primero(nation_array)]->cash += 1; } },
	{ "rebeldes",    []() { Rebel *r = new Rebel; memset((void*)r, 0, sizeof(*r)); rebel_array.linkin(&r); } },
	{ "espias",      []() { spy_array.add_spy(); } },
	{ "tornados",    []() { tornado_array.create_tornado(); } },
	{ "regiones",    []() { region_array.region_info_array[0].region_size++; } },
	{ "dioses",      []() { god_res[1]->nation_know_array[0] ^= 1; } },
	{ "monstruos",   []() { monster_res.active_monster_array[0]++; } },
	{ "materias",    []() { short n = 1; raw_res.raw_info_array[0].raw_supply_firm_array.linkin(&n); } },
	{ "tipos_unidad",   []() { unit_res.mobile_monster_count++; } },
	{ "tipos_edificio", []() { firm_res[1]->total_firm_count++; } },
	{ "nombres",     []() { race_res.name_used_array[race_res.name_count-1] ^= 1; } },
	{ "mensajes",    []() { talk_res.reply_talk_msg_recno++; } },
	{ "noticias",    []() { news_array.last_clear_recno++; } },
};

static std::vector<uint32_t> sumas()
{
	static StateHash hash;
	std::vector<uint32_t> v(StateHash::part_count()+1);
	for( int i=0 ; i<StateHash::part_count() ; i++ )
		hash.calc(i, &v[i]);
	v.back() = misc.get_random_seed();
	return v;
}

static void cambiar_todas()
{
	FILE *f = fopen(getenv("ALTERADAS"), "w");
	std::vector<uint32_t> antes = sumas();
	for( auto& c : cambios )
	{
		c.cambiar();
		std::vector<uint32_t> ahora = sumas();
		fprintf(f, "%s", c.parte);
		for( size_t i=0 ; i<ahora.size() ; i++ )
			if( ahora[i] != antes[i] )
				fprintf(f, "\t%s", i+1 < ahora.size() ? StateHash::part_name(i) : "azar");
		fprintf(f, "\n");
		antes = ahora;
	}
	fclose(f);
	_exit(0);
}

extern "C" void __real__ZN3Sys7processEv(Sys*);
extern "C" void __wrap__ZN3Sys7processEv(Sys *self)
{
	static int cuadro = 0;
	__real__ZN3Sys7processEv(self);
	if( ++cuadro != atoi(getenv("CUADRO")) )
		return;
	if( !strcmp(getenv("ALTERAR"), "todas") )
		cambiar_todas();
	for( auto& c : cambios )
		if( !strcmp(c.parte, getenv("ALTERAR")) )
			return c.cambiar();
}
