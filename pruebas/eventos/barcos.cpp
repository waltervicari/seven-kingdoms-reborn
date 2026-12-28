// Tres partidas para mirar los cuatro barcos, armadas sobre la de pruebas/recorrido, al lado de su puerto (7k-moderno, GPL-2.0-or-later). Se enlaza con
// sonda.cpp y ordenes.cpp; la arma arte/unidades/partida_de_barcos.py, que dice dónde mirar cada una. QUE:
//   PUERTO  los cuatro, propios y ajenos, quietos y mirando para todos lados
//   MARCHA  los cuatro andando al este, y un galeón y una carabela que entran al puerto
//   PELEA   dos y dos tirándose de costado, y un mercante y un transporte a punto de hundirse
#include <ALL.h>
#include <stdlib.h>
#define private public
#define protected public
#include <OF_HARB.h>
#include <OFIRM.h>
#include <OGAME.h>
#include <OGFILE.h>
#include <ONATION.h>
#include <OUNIT.h>
#include <OUNITRES.h>
#include <OU_MARI.h>
#include <OWORLD.h>
#undef private
#undef protected
static bool sitio(int x0, int y0, int *x, int *y)
{
	int region = world.get_loc(x0, y0)->can_move(UNIT_SEA) ? world.get_loc(x0, y0)->region_id : 0;
	x0 = x0/2*2; y0 = y0/2*2;
	for( int r = 0; r < 100; r += 2 )
		for( *y = y0-r; *y <= y0+r; *y += 2 )
			for( *x = x0-r; *x <= x0+r; *x += 2 )
				if( MAX(abs(*x-x0), abs(*y-y0)) == r && *x >= 2 && *y >= 2 && *x < MAX_WORLD_X_LOC-3 && *y < MAX_WORLD_Y_LOC-3
					 && world.get_loc(*x, *y)->can_move(UNIT_SEA) && (!region || world.get_loc(*x, *y)->region_id == region) )
					return true;
	return false;
}
static Unit *poner(int tipo, int de, int x0, int y0, int dir)
{
	int x, y;
	if( !sitio(x0, y0, &x, &y) ) return NULL;
	Unit *u = unit_array[unit_array.add_unit(tipo, de, RANK_SOLDIER, 80, x, y)];
	u->set_dir(dir);
	fprintf(stderr, "barco %d de %d en %d,%d\n", tipo, de, x, y);
	return u;
}
extern "C" void preparar(int vuelta)
{
	static Unit *suyo[2], *mio[2];
	const int yo = nation_array.player_recno;
	int otro = 0;
	for( int i = 1; i <= nation_array.size(); i++ )
		if( !nation_array.is_deleted(i) && i != yo && !otro ) otro = i;
	const char *que = getenv("QUE");
	if( vuelta == 3 )
	{
		const int t[4] = {UNIT_VESSEL, UNIT_TRANSPORT, UNIT_CARAVEL, UNIT_GALLEON};
		if( !strcmp(que, "PUERTO") )
		{
			for( int i = 0; i < 4; i++ )
			{
				poner(t[i], yo, 50, 82 + 4*i, DIR_E);
				poner(t[i], i%2 ? otro : yo, 46, 82 + 4*i, i*2);
			}
			for( int i = 0; i < 4; i++ )
				poner(t[i], otro, 42, 82 + 4*i, (i*3+1)%8);
		}
		else if( !strcmp(que, "MARCHA") )
		{
			for( int i = 0; i < 4; i++ )
				poner(t[i], yo, 40, 78 + 4*i, DIR_E)->move_to(56, 76 + 4*i);
			Firm *puerto = NULL;
			for( int i = 1; i <= firm_array.size(); i++ )
				if( !firm_array.is_deleted(i) && firm_array[i]->firm_id == FIRM_HARBOR && firm_array[i]->nation_recno == yo ) puerto = firm_array[i];
			Unit *u = poner(UNIT_GALLEON, yo, 46, 90, DIR_E);
			u->assign(puerto->loc_x1, puerto->loc_y1);
			u = poner(UNIT_CARAVEL, yo, 44, 86, DIR_E);
			u->assign(puerto->loc_x1, puerto->loc_y1);
		}
		else
		{
			nation_array[yo]->set_relation_status(otro, NATION_HOSTILE);
			nation_array[otro]->set_relation_status(yo, NATION_HOSTILE);
			for( int i = 0; i < 2; i++ )
			{
				mio[i] = poner(t[2+i], yo, 48, 84 + 4*i, DIR_W);
				suyo[i] = poner(t[2+i], otro, 42, 84 + 4*i, DIR_E);
			}
			Unit *victima[2] = { poner(UNIT_TRANSPORT, otro, 42, 92, DIR_W), poner(UNIT_VESSEL, yo, 48, 80, DIR_W) };
			for( int i = 0; i < 2; i++ )
			{
				victima[i]->hit_points = 15;
				mio[i]->attack_unit(i ? suyo[i]->sprite_recno : victima[0]->sprite_recno);
				suyo[i]->attack_unit(i ? mio[i]->sprite_recno : victima[1]->sprite_recno);
			}
		}
	}
	if( vuelta == 8 )
	{
		char f[20];
		sprintf(f, "%s.SAV", que);
		if( !game_file.save_game(f) ) fprintf(stderr, "no guardó: %s\n", game_file.status_str());
		_Exit(0);
	}
}
