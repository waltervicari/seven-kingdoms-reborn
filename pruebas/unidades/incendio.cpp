// Incendios para mirar en el 3D (7k-moderno, GPL-2.0-or-later). Se enlaza con ../eventos/sonda.cpp y ordenes.cpp, que llaman a preparar(). Sale de dioses_cielo.cpp.
// Sobre la partida avanzada deja:
//   INCENDIO.SAV   el monte más tupido cerca del pueblo grande del jugador, ardiendo en 9x9; y en un descampado, dos cuarteles muy dañados (uno por caer), con
//                  fuego en el pasto de alrededor y soldados al lado
//   MUCHOS.SAV     lo mismo, y arde medio monte: 24x24 casilleros. Para medir lo que cuesta
// y en QUIENES, "monte X Y" y "cuartel X Y". Lo arma pruebas/unidades/incendio.sh.
#include <ALL.h>
#include <stdlib.h>
#define private public
#define protected public
#include <OGAME.h>
#include <OGFILE.h>
#include <OCONFIG.h>
#include <ONATION.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OUNITRES.h>
#include <ORACERES.h>
#include <OFIRM.h>
#include <OWORLD.h>
#include <OWEATHER.h>
#undef private
#undef protected

static Town *casa;

static bool libre(int x0, int y0, int ancho, int alto)
{
	if( x0 < 3 || y0 < 3 || x0+ancho > MAX_WORLD_X_LOC-3 || y0+alto > MAX_WORLD_Y_LOC-3 )
		return false;
	for( int y = y0; y < y0+alto; y++ )
		for( int x = x0; x < x0+ancho; x++ )
			if( !world.get_loc(x, y)->can_move(UNIT_LAND) || world.get_loc(x, y)->has_unit(UNIT_LAND) )
				return false;
	return true;
}

static int plantas(int cx, int cy, int r)
{
	int n = 0;
	for( int y = cy-r; y <= cy+r; y++ )
		for( int x = cx-r; x <= cx+r; x++ )
			n += world.get_loc(x, y)->is_plant() != 0;
	return n;
}

// "cuanto" de cada 100 casilleros que pueden arder. El combustible es poco, para que se apaguen entre los 20 y los 60 segundos
static void prender(int cx, int cy, int r, int cuanto)
{
	for( int y = cy-r; y <= cy+r; y++ )
		for( int x = cx-r; x <= cx+r; x++ )
		{
			Location *l = world.get_loc(x, y);
			unsigned azar = (x*7919u + y*104729u) * 2654435761u >> 8;
			if( !l->can_set_fire() || l->fire_src() < -50 || (x-cx)*(x-cx)+(y-cy)*(y-cy) > r*r+r || int(azar % 100) >= cuanto )
				continue;
			l->set_fire_src(2 + azar/100 % 16);
			l->set_fire_str(35 + azar/3000 % 55);
		}
}

static void guardar(const char *archivo)
{
	if( !game_file.save_game(archivo) )
		fprintf(stderr, "preparar: %s: %s\n", archivo, game_file.status_str());
}

extern "C" void preparar(int vuelta)
{
	if( vuelta != 3 )
		return;
	const int yo = nation_array.player_recno;
	for( int i = 1; i <= town_array.size(); i++ )
		if( !town_array.is_deleted(i) && town_array[i]->nation_recno == yo && (!casa || town_array[i]->population > casa->population) )
			casa = town_array[i];
	int mx = 0, my = 0, mejor = 0;
	for( int y = 16; y < MAX_WORLD_Y_LOC-16; y++ )
		for( int x = 16; x < MAX_WORLD_X_LOC-16; x++ )
		{
			int n = plantas(x, y, 5)*40 - MAX(abs(x-casa->center_x), abs(y-casa->center_y));
			if( n > mejor )
				mejor = n, mx = x, my = y;
		}
	int cx = 0, cy = 0;
	for( int r = 4; r < 120 && !cx; r++ )
		for( int y = casa->center_y-r; y <= casa->center_y+r; y++ )
			for( int x = casa->center_x-r; x <= casa->center_x+r; x++ )
				if( !cx && MAX(abs(x-casa->center_x), abs(y-casa->center_y)) == r && abs(x-mx)+abs(y-my) > 22 && libre(x, y, 13, 9) )
					cx = x, cy = y;
	if( !mejor || !cx )
	{
		fprintf(stderr, "preparar: no hay monte o descampado\n");
		_Exit(1);
	}
	static const int RAZAS[] = {RACE_NORMAN, RACE_PERSIAN};
	for( int i = 0; i < 2; i++ )
	{
		Firm *f = firm_array[firm_array.build_firm(cx+2+i*6, cy+3, yo, FIRM_CAMP, race_res[RAZAS[i]]->code)];
		f->complete_construction();
		f->hit_points = f->max_hit_points * (i ? 0.02f : 0.18f);
		for( int k = 0; k < 9; k++ )      // y arde el pasto a su alrededor
		{
			static const int EN[][2] = {{-1,0},{-1,1},{-1,2},{0,3},{1,3},{2,3},{3,1},{3,2},{3,3}};
			Location *l = world.get_loc(cx+2+i*6+EN[k][0], cy+3+EN[k][1]);
			l->set_fire_src(2+k);
			l->set_fire_str(40+k*6);
		}
		world.get_loc(cx+3+i*6, cy+4)->set_fire_src(12);
		world.get_loc(cx+3+i*6, cy+4)->set_fire_str(60);
	}
	for( int i = 0; i < 6; i++ )
		unit_array[unit_array.add_unit(race_res[RACE_NORMAN]->basic_unit_id, yo, RANK_SOLDIER, 100, cx+1+i*2, cy+7)]->final_dir = 3;
	for( int x = mx-6, n = 0; x <= mx+6; x++ )      // y algunos entre los árboles que arden
		for( int y = my-6; y <= my+6 && n < 7; y += 3 )
			if( world.get_loc(x, y)->can_move(UNIT_LAND) && !world.get_loc(x, y)->has_unit(UNIT_LAND) )
				unit_array.add_unit(race_res[RACE_NORMAN]->basic_unit_id, yo, RANK_SOLDIER, 100, x, y), n++;
	prender(mx, my, 4, 70);
	for( int i = 0; i < MAX_WORLD_X_LOC*MAX_WORLD_Y_LOC; i++ )
		world.loc_matrix[i].explored_on();
	weather.season_phase = 60;      // en primavera y con sol: la lluvia y la nieve apagan el fuego
	weather.cur_cloud_str = 0;
	weather.cur_cloud_len = 100;
	for( int i = 0; i < MAX_WEATHER_FORECAST; i++ )
		weather_forecast[i] = weather;
	config.explore_whole_map = 1;
	config.fog_of_war = 0;
	if( FILE *f = fopen(getenv("QUIENES"), "w") )
	{
		fprintf(f, "monte %d %d\ncuartel %d %d\n", mx, my, cx+6, cy+4);
		fclose(f);
	}
	guardar("INCENDIO.SAV");
	prender(mx, my, 12, 75);
	guardar("MUCHOS.SAV");
	_Exit(0);
}
