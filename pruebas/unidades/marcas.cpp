// Una partida para mirar las marcas y lo que queda tirado en el suelo (7k-moderno, GPL-2.0-or-later). Se enlaza con ../eventos/sonda.cpp y ordenes.cpp, que
// llaman a preparar(). Sobre la partida avanzada deja JEFES.SAV, en el descampado más cercano al pueblo grande del jugador que tenga lugar: el rey, el general
// y un soldado de cada una de las diez naciones, en tres filas y heridos, y adelante un pergamino y un tesoro. Es para verla en pausa: el jugador queda con
// diez reyes. En QUIENES, "campo X Y" (el medio) y "suelo X Y" (entre el pergamino y el tesoro). Lo arma pruebas/unidades/marcas.sh.
#include <ALL.h>
#include <stdlib.h>
#define private public
#define protected public
#include <OFIRMA.h>
#include <OGAME.h>
#include <OGFILE.h>
#include <ONATION.h>
#include <OTOWN.h>
#include <ORACERES.h>
#include <OSITE.h>
#include <OUNIT.h>
#include <OUNITRES.h>
#include <OWORLD.h>
#undef private
#undef protected

static const int ANCHO = 24, ALTO = 20;
static int campo_x, campo_y;

static bool libre(int x0, int y0)
{
	if( x0 < 3 || y0 < 3 || x0+ANCHO > MAX_WORLD_X_LOC-3 || y0+ALTO > MAX_WORLD_Y_LOC-3 )
		return false;
	for( int y = y0; y < y0+ALTO; y++ )
		for( int x = x0; x < x0+ANCHO; x++ )
		{
			Location *l = world.get_loc(x, y);
			if( !l->can_move(UNIT_LAND) || l->has_unit(UNIT_LAND) || l->region_id != world.get_loc(x0, y0)->region_id )
				return false;
		}
	return true;
}

static bool buscar_campo()
{
	Town *casa = NULL;
	for( int i = 1; i <= town_array.size(); i++ )
		if( !town_array.is_deleted(i) && town_array[i]->nation_recno == nation_array.player_recno && (!casa || town_array[i]->population > casa->population) )
			casa = town_array[i];
	for( int r = 4; r < 160; r++ )
		for( int y = casa->center_y-r; y <= casa->center_y+r; y++ )
			for( int x = casa->center_x-r; x <= casa->center_x+r; x++ )
				if( MAX(abs(x-casa->center_x), abs(y-casa->center_y)) == r && libre(x, y) )
				{
					campo_x = x;
					campo_y = y;
					return true;
				}
	return false;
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
	if( !buscar_campo() )
	{
		fprintf(stderr, "preparar: falta un descampado\n");
		_Exit(1);
	}
	for( int dy = -8; dy < ALTO+8; dy++ )
		for( int dx = -8; dx < ANCHO+8; dx++ )
			if( campo_x+dx > 0 && campo_y+dy > 0 && campo_x+dx < MAX_WORLD_X_LOC-1 && campo_y+dy < MAX_WORLD_Y_LOC-1 )
				world.get_loc(campo_x+dx, campo_y+dy)->explored_on();
	static const char RANGOS[] = {RANK_KING, RANK_GENERAL, RANK_SOLDIER};
	for( int f = 0; f < 3; f++ )
		for( int r = 1; r <= MAX_RACE; r++ )
		{
			Unit *u = unit_array[unit_array.add_unit(race_res[r]->basic_unit_id, nation_array.player_recno, RANK_SOLDIER, 60, campo_x+1+(r-1)*2, campo_y+4+f*3)];
			u->skill.skill_id = SKILL_LEADING;
			u->skill.skill_level = 60;
			u->set_combat_level(60);
			u->rank_id = RANGOS[f];
			u->hit_points = u->max_hit_points * .7f;
			u->final_dir = u->cur_dir = 4;
		}
	site_array.add_site(campo_x+9, campo_y+14, SITE_SCROLL, RACE_PERSIAN);
	site_array.add_site(campo_x+11, campo_y+14, SITE_GOLD_COIN, 988);
	if( FILE *f = fopen(getenv("QUIENES"), "w") )
	{
		fprintf(f, "campo %d %d\nsuelo %d %d\n", campo_x+10, campo_y+7, campo_x+10, campo_y+14);
		fclose(f);
	}
	guardar("JEFES.SAV");
	_Exit(0);
}
