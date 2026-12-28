// El dragón, Thor y el Fénix en una partida (7k-moderno, GPL-2.0-or-later). Se enlaza con ../eventos/sonda.cpp y ordenes.cpp, que llaman a preparar(). Sale de dioses_sol.cpp.
// Sobre la partida avanzada deja, en el descampado más cercano al pueblo grande del jugador:
//   CIELO.SAV      los tres quietos, y uno más de cada uno que se va volando
//   FUEGO.SAV      el dragón, con la orden de atacar un cuartel enemigo que está a cinco casilleros
//   TORMENTA.SAV   Thor, con la orden de hacer llover
//   TORNADO.SAV    Thor, con la orden de soltar un tornado
//   RAYOS.SAV      Thor quieto y una tormenta de casi un año: caen más de cien rayos por todo el mapa, para ver que se los dibuja donde pegan
//   SE_FUERON.SAV  los tres sin las sedes que los sostienen: en el primer paso se mueren
// y en QUIENES, "campo X Y" y "blanco X Y". Lo arma pruebas/unidades/dioses_cielo.sh.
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
#include <OWEATHER.h>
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

static void despejar(const short *cuales, int n)
{
	for( int i = 0; i < n; i++ )
		unit_array.del(cuales[i]);
}

extern "C" void preparar(int vuelta)
{
	static short quietos[3], vuelan[3], sedes[3], blanco;
	static const int TIPOS[] = {UNIT_DRAGON, UNIT_VIKING_GOD, UNIT_PHOENIX}, DIOSES[] = {GOD_NORMAN, GOD_VIKING, GOD_GREEK}, RAZAS[] = {RACE_NORMAN, RACE_VIKING, RACE_GREEK};
	const int yo = nation_array.player_recno;
	if( vuelta == 3 )
	{
		for( int i = 1; i <= town_array.size(); i++ )
			if( !town_array.is_deleted(i) && town_array[i]->nation_recno == yo && (!casa || town_array[i]->population > casa->population) )
				casa = town_array[i];
		FirmBase *s[3];
		for( int i = 0; i < 3; i++ )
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
		for( int i = 0; i < 3; i++ )
		{
			quietos[i] = dios(TIPOS[i], DIOSES[i], s[i], campo_x+3+i*5, campo_y+4)->sprite_recno;
			s[i]->god_unit_recno = quietos[i];
			Unit *u = dios(TIPOS[i], DIOSES[i], s[i], campo_x+2+i*4, campo_y+9);
			u->move_to(campo_x+17, campo_y+9);
			vuelan[i] = u->sprite_recno;
		}
		for( int i = 0; i < 5; i++ )
		{
			Unit *u = unit_array[unit_array.add_unit(race_res[RACE_NORMAN]->basic_unit_id, yo, RANK_SOLDIER, 100, campo_x+5+i*2, campo_y+7)];
			u->final_dir = u->cur_dir = 3;
		}
		if( FILE *f = fopen(getenv("QUIENES"), "w") )
		{
			fprintf(f, "campo %d %d\n", campo_x+ANCHO/2, campo_y+ALTO/2);
			fclose(f);
		}
		guardar("CIELO.SAV");
	}
	if( vuelta == 4 )
	{
		despejar(vuelan, 3);
		unit_array[quietos[1]]->go_cast_power(campo_x+8, campo_y+4, 1, COMMAND_AUTO);
		guardar("TORMENTA.SAV");
	}
	if( vuelta == 5 )
	{
		unit_array[quietos[1]]->stop2();
		{
			const MagicWeather antes = magic_weather;
			magic_weather.cast_lightning(300);
			guardar("RAYOS.SAV");
			magic_weather = antes;
		}
		unit_array[quietos[1]]->go_cast_power(campo_x+8, campo_y+4, 2, COMMAND_AUTO);
		guardar("TORNADO.SAV");
		unit_array[quietos[1]]->stop2();
		// un cuartel de otro reino, para que el dragón le tire
		int otro = 0;
		for( int i = 1; i <= nation_array.size() && !otro; i++ )
			if( !nation_array.is_deleted(i) && i != yo )
				otro = i;
		blanco = firm_array.build_firm(campo_x+9, campo_y+9, otro, FIRM_CAMP, race_res[RACE_PERSIAN]->code);
		if( !blanco )
		{
			fprintf(stderr, "preparar: no se pudo poner el cuartel\n");
			_Exit(1);
		}
		firm_array[blanco]->complete_construction();
		firm_array[blanco]->hit_points = firm_array[blanco]->max_hit_points;
		nation_array[yo]->set_relation_status(otro, NATION_HOSTILE);
		nation_array[otro]->set_relation_status(yo, NATION_HOSTILE);
		unit_array[quietos[0]]->attack_firm(campo_x+9, campo_y+9);
		if( FILE *f = fopen(getenv("QUIENES"), "a") )
		{
			fprintf(f, "blanco %d %d\n", campo_x+8, campo_y+8);
			fclose(f);
		}
		guardar("FUEGO.SAV");
		for( int s : sedes )
		{
			((FirmBase *) firm_array[s])->god_unit_recno = 0;
			firm_array.del_firm(s);
		}
		guardar("SE_FUERON.SAV");
		_Exit(0);
	}
}
