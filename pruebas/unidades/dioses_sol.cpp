// Kukulcán e Isis en una partida (7k-moderno, GPL-2.0-or-later). Se enlaza con ../eventos/sonda.cpp y ordenes.cpp, que llaman a preparar().
// Sobre la partida avanzada deja, en el descampado más cercano al pueblo grande del jugador:
//   DIOSES.SAV   los dos quietos, uno más de cada uno que se va volando, y soldados: seis mayas propios y tres que no son mayas
//   PODER.SAV    lo mismo, con la orden dada: Kukulcán a los soldados, e Isis al pueblo
//   SE_VAN.SAV   lo mismo, sin las sedes que los sostienen: en el primer paso se mueren
// y en QUIENES, dos renglones: "campo X Y" y "pueblo X Y". Lo arma pruebas/unidades/dioses_sol.sh.
#include <ALL.h>
#include <stdlib.h>
#define private public
#define protected public
#include <OGAME.h>
#include <OGFILE.h>
#include <ONATION.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OU_GOD.h>
#include <OUNITRES.h>
#include <ORACERES.h>
#include <OGODRES.h>
#include <OFIRM.h>
#include <OF_BASE.h>
#include <OWORLD.h>
#undef private
#undef protected

static const int ANCHO = 18, ALTO = 13;
static int campo_x, campo_y;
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

static bool buscar(int ancho, int alto, int *px, int *py)
{
	for( int r = 4; r < 120; r++ )
		for( int y = casa->center_y-r; y <= casa->center_y+r; y++ )
			for( int x = casa->center_x-r; x <= casa->center_x+r; x++ )
				if( MAX(abs(x-casa->center_x), abs(y-casa->center_y)) == r && libre(x, y, ancho, alto) )
				{
					*px = x, *py = y;
					return true;
				}
	return false;
}

static UnitGod *dios(int tipo, int cual, FirmBase *sede, int x, int y)
{
	UnitGod *u = (UnitGod *) unit_array[unit_array.add_unit(tipo, nation_array.player_recno, RANK_SOLDIER, 0, x & ~1, y & ~1)];
	u->god_id = cual;
	u->base_firm_recno = sede->firm_recno;
	u->hit_points = 400;
	u->final_dir = u->cur_dir = 3;
	return u;
}

static void guardar(const char *archivo)
{
	if( !game_file.save_game(archivo) )
		fprintf(stderr, "preparar: %s: %s\n", archivo, game_file.status_str());
}

extern "C" void preparar(int vuelta)
{
	static short kukulcan, isis, sedes[2], vuelan[2];
	const int yo = nation_array.player_recno;
	if( vuelta == 3 )
	{
		for( int i = 1; i <= town_array.size(); i++ )
			if( !town_array.is_deleted(i) && town_array[i]->nation_recno == yo && (!casa || town_array[i]->population > casa->population) )
				casa = town_array[i];
		static const int RAZAS[] = {RACE_MAYA, RACE_EGYPTIAN};
		FirmBase *s[2];
		for( int i = 0; i < 2; i++ )
		{
			int x, y;
			if( !buscar(6, 6, &x, &y) )
				_Exit(1);
			sedes[i] = firm_array.build_firm(x+1, y+1, yo, FIRM_BASE, race_res[RAZAS[i]]->code);
			s[i] = (FirmBase *) firm_array[sedes[i]];
			s[i]->complete_construction();
			s[i]->pray_points = MAX_PRAY_POINTS;
		}
		if( !buscar(ANCHO, ALTO, &campo_x, &campo_y) )
		{
			fprintf(stderr, "preparar: no hay un descampado\n");
			_Exit(1);
		}
		kukulcan = dios(UNIT_KUKULCAN, GOD_MAYA, s[0], campo_x+6, campo_y+5)->sprite_recno;
		isis = dios(UNIT_EGYPTIAN_GOD, GOD_EGYPTIAN, s[1], campo_x+12, campo_y+4)->sprite_recno;
		s[0]->god_unit_recno = kukulcan;
		s[1]->god_unit_recno = isis;
		Unit *u = dios(UNIT_KUKULCAN, GOD_MAYA, s[0], campo_x+1, campo_y+9);
		u->move_to(campo_x+17, campo_y+9);
		vuelan[0] = u->sprite_recno;
		u = dios(UNIT_EGYPTIAN_GOD, GOD_EGYPTIAN, s[1], campo_x+1, campo_y+12);
		u->move_to(campo_x+17, campo_y+12);
		vuelan[1] = u->sprite_recno;
		for( int i = 0; i < 9; i++ )
		{
			const int raza = i % 3 == 2 ? RACE_NORMAN : RACE_MAYA;
			Unit *u = unit_array[unit_array.add_unit(race_res[raza]->basic_unit_id, yo, RANK_SOLDIER, 100, campo_x+3+(i%3)*2+i/3%2, campo_y+5+i/3*2)];
			u->skill.combat_level = 40;
			u->final_dir = u->cur_dir = 3;
		}
		if( FILE *f = fopen(getenv("QUIENES"), "w") )
		{
			fprintf(f, "campo %d %d\npueblo %d %d\n", campo_x+ANCHO/2, campo_y+ALTO/2, casa->center_x, casa->center_y);
			fclose(f);
		}
		guardar("DIOSES.SAV");
	}
	if( vuelta == 4 )
	{
		for( int v : vuelan )
			unit_array.del(v);
		// un dios sólo puede salir de sus casilleros pares: Isis ya queda al lado del pueblo
		Unit *u = unit_array[isis];
		u->next_x = u->go_x = u->cur_x = (casa->center_x & ~1) * ZOOM_LOC_WIDTH;
		u->next_y = u->go_y = u->cur_y = ((casa->center_y-2) & ~1) * ZOOM_LOC_HEIGHT;
		unit_array[kukulcan]->go_cast_power(campo_x+5, campo_y+7, 1, COMMAND_AUTO);
		u->go_cast_power(casa->center_x, casa->center_y, 1, COMMAND_AUTO);
		guardar("PODER.SAV");
		for( int s : sedes )
		{
			((FirmBase *) firm_array[s])->god_unit_recno = 0;
			firm_array.del_firm(s);
		}
		guardar("SE_VAN.SAV");
		_Exit(0);
	}
}
