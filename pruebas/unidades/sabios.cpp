// Los tres dioses sabios (Jing Nung, el Gran Sanador y el Dominamentes) en una partida (7k-moderno, GPL-2.0-or-later). Se enlaza con ../eventos/sonda.cpp y ordenes.cpp, que
// llaman a preparar(). Sobre la partida avanzada deja, en el descampado más cercano al pueblo grande del jugador:
//   SABIOS.SAV   los tres quietos, y otros tres que se van volando
//   PODERES.SAV  el Sanador entre soldados propios lastimados y el Dominamentes frente a soldados de otro, a punto de usar su poder; y el dragón, que le tira fuego a unas catapultas
//   SE_VAN.SAV   los tres, a punto de irse: a la sede se le acaban los rezos
// y en QUIENES, el casillero del medio: "campo X Y". Lo arma pruebas/unidades/sabios.sh.
#include <ALL.h>
#include <stdlib.h>
#define private public
#define protected public
#include <OGAME.h>
#include <OGFILE.h>
#include <ONATION.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OUNITRES.h>
#include <OGODRES.h>
#include <OF_BASE.h>
#include <OFIRMA.h>
#include <OU_GOD.h>
#include <OWORLD.h>
#undef private
#undef protected

static const int DIOSES[] = {UNIT_CHINESE_DRAGON, UNIT_PERSIAN_HEALER, UNIT_JAPANESE_GOD}, QUIEN[] = {GOD_CHINESE, GOD_PERSIAN, GOD_JAPANESE};
static const int ANCHO = 26, ALTO = 16;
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
	for( int r = 4; r < 120; r++ )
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

static Unit *poner(int tipo, int de, int x, int y)
{
	Unit *u = unit_array[unit_array.add_unit(tipo, de, RANK_SOLDIER, 80, x, y)];
	if( unit_res[tipo]->unit_class == UNIT_CLASS_WEAPON )
		u->set_weapon_version(1);
	return u;
}

static void guardar(const char *archivo)
{
	if( !game_file.save_game(archivo) )
		fprintf(stderr, "preparar: %s: %s\n", archivo, game_file.status_str());
}

static UnitGod *dios(int cual, int x, int y, int dir)
{
	UnitGod *u = (UnitGod *) poner(DIOSES[cual], nation_array.player_recno, x/2*2, y/2*2);		// lo que vuela va de a dos casilleros
	u->god_id = QUIEN[cual];
	u->hit_points = 400;
	u->final_dir = u->cur_dir = dir;
	for( int i = 1; i <= firm_array.size(); i++ )
		if( !firm_array.is_deleted(i) && firm_array[i]->firm_id == FIRM_BASE && firm_array[i]->nation_recno == nation_array.player_recno )
		{
			u->base_firm_recno = i;
			((FirmBase *) firm_array[i])->pray_points = MAX_PRAY_POINTS;
		}
	return u;
}

extern "C" void preparar(int vuelta)
{
	static short van[3], son[3];
	const int yo = nation_array.player_recno, x = campo_x, y = campo_y;
	if( vuelta == 3 )
	{
		if( !buscar_campo() )
		{
			fprintf(stderr, "preparar: no hay un descampado\n");
			_Exit(1);
		}
		for( int i = 0; i < 3; i++ )
		{
			son[i] = dios(i, campo_x+4+i*8, campo_y+4, 3)->sprite_recno;
			UnitGod *u = dios(i, campo_x+1+i*5, campo_y+12, 2);
			u->move_to(campo_x+15+i*5, campo_y+12);
			van[i] = u->sprite_recno;
		}
		for( int dy = -4; dy < ALTO+4; dy++ )
			for( int dx = -4; dx < ANCHO+4; dx++ )
				world.get_loc(campo_x+dx, campo_y+dy)->explored_on();
		if( FILE *f = fopen(getenv("QUIENES"), "w") )
		{
			fprintf(f, "campo %d %d\n", campo_x+ANCHO/2, campo_y+ALTO/2);
			fclose(f);
		}
		guardar("SABIOS.SAV");
	}
	if( vuelta == 4 )
	{
		int otro = 0;
		for( int i = 1; i <= nation_array.size() && !otro; i++ )
			if( !nation_array.is_deleted(i) && i != yo && nation_array[yo]->get_relation(i)->has_contact )
				otro = i;
		nation_array[yo]->set_relation_status(otro, NATION_HOSTILE);
		nation_array[yo]->set_relation_should_attack(otro, 1, COMMAND_AUTO);
		for( int i = 0; i < 3; i++ )
			unit_array.del(van[i]);
		for( int k = 0; k < 14; k++ )
		{
			Unit *u = poner(UNIT_PERSIAN, yo, x+8+(k*3)%8, y+8+(k*5)%7);
			u->hit_points = u->max_hit_points/3;
			u->final_dir = u->cur_dir = k%8;
			Unit *v = poner(UNIT_NORMAN, otro, x+17+(k*3)%8, y+8+(k*5)%7);
			v->loyalty = 60;
			v->final_dir = v->cur_dir = (k*3)%8;
		}
		short blanco[2];
		for( int k = 0; k < 2; k++ )
		{
			blanco[k] = poner(UNIT_CATAPULT, otro, x+2+k*3, y+10)->sprite_recno;
			unit_array[blanco[k]]->hit_points = 150;
		}
		unit_array[son[0]]->attack_unit(blanco[0]);
		((UnitGod *) unit_array[son[1]])->go_cast_power(x+12, y+11, 1, COMMAND_AUTO);
		((UnitGod *) unit_array[son[2]])->go_cast_power(x+20, y+11, 1, COMMAND_AUTO);
		guardar("PODERES.SAV");
	}
	if( vuelta == 5 )
	{
		for( int i = 0; i < 3; i++ )
		{
			UnitGod *u = (UnitGod *) unit_array[son[i]];
			u->stop();
			u->hit_points = 2;
			((FirmBase *) firm_array[u->base_firm_recno])->pray_points = 5;		// se les acaban los rezos enseguida, y se van
		}
		guardar("SE_VAN.SAV");
		_Exit(0);
	}
}
