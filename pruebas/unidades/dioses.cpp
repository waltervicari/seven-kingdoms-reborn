// Los diez dioses en una partida (7k-moderno, GPL-2.0-or-later). Se enlaza con ../eventos/sonda.cpp y ordenes.cpp, que llaman a preparar().
// Sobre la partida avanzada deja, en el descampado más cercano al pueblo grande del jugador que tenga lugar:
//   DIEZ.SAV          los diez quietos, en dos filas, y gente propia y enemiga adelante de cada fila
//   DIEZ_VUELAN.SAV   los diez en vuelo a la vez
//   DIEZ_PODERES.SAV  quietos y con la orden dada: el dragón y Jing Nung tiran, Thor hace llover y los demás usan el suyo sobre la gente
//   DIEZ_SE_VAN.SAV   quietos y casi sin rezos en sus sedes: se van a los treinta pasos
// y en QUIENES, "campo X Y". Lo arma pruebas/unidades/dioses.sh. Está hecho sobre dioses_humo.cpp.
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

static const int ANCHO = 30, ALTO = 22;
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

static UnitGod *dios(int tipo, int cual, int x, int y)
{
	UnitGod *u = (UnitGod *) unit_array[unit_array.add_unit(tipo, nation_array.player_recno, RANK_SOLDIER, 0, x & ~1, y & ~1)];
	u->god_id = cual;
	u->hit_points = 400;
	u->final_dir = u->cur_dir = 3;
	return u;
}

static void guardar(const char *archivo)
{
	if( !game_file.save_game(archivo) )
		fprintf(stderr, "preparar: %s: %s\n", archivo, game_file.status_str());
}

// de izquierda a derecha, y la fila de atrás primero
static const int CUANTOS = 10;
static const int TIPOS[CUANTOS] = {UNIT_DRAGON, UNIT_VIKING_GOD, UNIT_PHOENIX, UNIT_CHINESE_DRAGON, UNIT_KUKULCAN, UNIT_PERSIAN_HEALER, UNIT_JAPANESE_GOD, UNIT_EGYPTIAN_GOD, UNIT_INDIAN_GOD, UNIT_ZULU_GOD};
static const int DIOSES[CUANTOS] = {GOD_NORMAN, GOD_VIKING, GOD_GREEK, GOD_CHINESE, GOD_MAYA, GOD_PERSIAN, GOD_JAPANESE, GOD_EGYPTIAN, GOD_INDIAN, GOD_ZULU};
static const int RAZAS[CUANTOS] = {RACE_NORMAN, RACE_VIKING, RACE_GREEK, RACE_CHINESE, RACE_MAYA, RACE_PERSIAN, RACE_JAPANESE, RACE_EGYPTIAN, RACE_INDIAN, RACE_ZULU};

static Unit *soldado(int raza, int de, int x, int y)
{
	Unit *u = unit_array[unit_array.add_unit(race_res[raza]->basic_unit_id, de, RANK_SOLDIER, 60, x, y)];
	u->skill.combat_level = 40;
	u->hit_points = u->max_hit_points / 2;
	u->final_dir = u->cur_dir = 3;
	u->aggressive_mode = 0;
	return u;
}

extern "C" void preparar(int vuelta)
{
	static short son[CUANTOS], blancos[2], general;
	const int yo = nation_array.player_recno;
	if( vuelta == 3 )
	{
		for( int i = 1; i <= town_array.size(); i++ )
			if( !town_array.is_deleted(i) && town_array[i]->nation_recno == yo && (!casa || town_array[i]->population > casa->population) )
				casa = town_array[i];
		int otro = 0;
		for( int i = 1; i <= nation_array.size() && !otro; i++ )
			if( !nation_array.is_deleted(i) && i != yo && nation_array[yo]->get_relation(i)->has_contact )
				otro = i;
		nation_array[yo]->set_relation_status(otro, NATION_HOSTILE);
		nation_array[yo]->set_relation_should_attack(otro, 1, COMMAND_AUTO);
		if( !buscar(ANCHO, ALTO, &campo_x, &campo_y) )
		{
			fprintf(stderr, "preparar: no hay un descampado\n");
			_Exit(1);
		}
		for( int i = 0; i < CUANTOS; i++ )
		{
			const int gx = campo_x+3+i%5*6, gy = campo_y+4+i/5*10;
			son[i] = dios(TIPOS[i], DIOSES[i], gx, gy)->sprite_recno;
			if( i == 0 || i == 3 )
			{
				Unit *u = unit_array[unit_array.add_unit(UNIT_CATAPULT, otro, RANK_SOLDIER, 80, gx, gy+5)];
				u->set_weapon_version(1);
				u->aggressive_mode = 0;
				blancos[i ? 1 : 0] = u->sprite_recno;
				continue;
			}
			const bool ajeno = DIOSES[i] == GOD_JAPANESE || DIOSES[i] == GOD_INDIAN;
			for( int k = 0; k < 4; k++ )		// adelante de cada uno, a quien le sirve o a quien le duele
			{
				Unit *u = soldado(ajeno ? RACE_NORMAN : RAZAS[i], ajeno ? otro : yo, gx-1+k%2*2+k/2, gy+4+k/2);
				if( DIOSES[i] == GOD_ZULU && k == 0 )
				{
					u->set_rank(RANK_GENERAL);
					u->skill.skill_id = SKILL_LEADING;
					u->skill.skill_level = 40;
					general = u->sprite_recno;
				}
			}
		}
		for( int i = 0; i < CUANTOS; i++ )
		{
			int x, y;
			if( !buscar(6, 6, &x, &y) )
				_Exit(1);
			const int s = firm_array.build_firm(x+1, y+1, yo, FIRM_BASE, race_res[RAZAS[i]]->code);
			FirmBase *f = (FirmBase *) firm_array[s];
			f->complete_construction();
			f->pray_points = MAX_PRAY_POINTS;
			f->god_unit_recno = son[i];
			((UnitGod *) unit_array[son[i]])->base_firm_recno = s;
		}
		for( int dy = -4; dy < ALTO+4; dy++ )
			for( int dx = -4; dx < ANCHO+4; dx++ )
				world.get_loc(campo_x+dx, campo_y+dy)->explored_on();
		if( FILE *f = fopen(getenv("QUIENES"), "w") )
		{
			fprintf(f, "campo %d %d\n", campo_x+ANCHO/2, campo_y+ALTO/2);
			fclose(f);
		}
		guardar("DIEZ.SAV");
	}
	if( vuelta == 4 )
	{
		for( int i = 0; i < CUANTOS; i++ )
			unit_array[son[i]]->move_to(campo_x+3+i%5*6+(i < 5 ? 4 : -4), campo_y+4+i/5*10+(i < 5 ? 4 : -2));
		guardar("DIEZ_VUELAN.SAV");
		for( int i = 0; i < CUANTOS; i++ )
		{
			Unit *u = unit_array[son[i]];
			u->stop2();
			if( i == 0 || i == 3 )
				u->attack_unit(blancos[i ? 1 : 0]);
			else if( DIOSES[i] == GOD_ZULU )
				u->go_cast_power(unit_array[general]->next_x_loc(), unit_array[general]->next_y_loc(), 1, COMMAND_AUTO);
			else if( DIOSES[i] != GOD_GREEK )
				u->go_cast_power(campo_x+3+i%5*6, campo_y+8+i/5*10, 1, COMMAND_AUTO);
		}
		guardar("DIEZ_PODERES.SAV");
		for( short s : son )
		{
			unit_array[s]->stop2();
			((FirmBase *) firm_array[((UnitGod *) unit_array[s])->base_firm_recno])->pray_points = 5;		// 0,15 por paso
		}
		guardar("DIEZ_SE_VAN.SAV");
		_Exit(0);
	}
}
