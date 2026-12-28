// Un monstruo peleando de siete maneras a la vez, para mirarlo de cerca (7k-moderno, GPL-2.0-or-later). Se enlaza con ../eventos/sonda.cpp y ordenes.cpp, que llaman a preparar().
// MONSTRUOS = los UNIT_* de OUNITRES.h. Por cada uno deja NUMERO.SAV, en el descampado más cercano al pueblo grande del jugador; y en QUIENES, un renglón por
// escena: "nombre X Y", el casillero del medio (el mismo en todas las partidas). Lo arma pruebas/unidades/pelea_monstruo.sh. Las escenas:
//   perfil     mira al este, contra un soldado que se la devuelve; ninguno de los dos se muere
//   diagonal   lo mismo, al sudeste
//   cae        al monstruo le queda un punto de vida
//   mata       al soldado, uno
//   rodeado    tres soldados contra él: de frente, de espaldas y de costado
//   flechas    un egipcio le tira desde lejos, y él va a buscarlo
//   guarida    dos soldados atacan su guarida, y salen los suyos
#include <ALL.h>
#include <stdlib.h>
#define private public
#define protected public
#include <OF_MONS.h>
#include <OFIRMA.h>
#include <OSITE.h>
#include <OGAME.h>
#include <OGFILE.h>
#include <OMONSRES.h>
#include <ONATION.h>
#include <OTOWN.h>
#include <OU_MONS.h>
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

static MonsterInfo *ficha(int tipo)
{
	for( int i = 1; i <= monster_res.monster_count; i++ )
		if( monster_res[i]->unit_id == tipo )
			return monster_res[i];
	return NULL;
}

static short poner(int tipo, int x, int y, int mira)
{
	MonsterInfo *m = ficha(tipo);
	Unit *u = unit_array[unit_array.add_unit(tipo, m ? 0 : nation_array.player_recno, RANK_SOLDIER, 60, x, y)];
	u->set_combat_level(60);
	if( m )
	{
		((UnitMonster *) u)->set_monster_id(m->monster_id);
		((UnitMonster *) u)->set_monster_action_mode(MONSTER_ACTION_STOP);
	}
	u->final_dir = u->cur_dir = mira;
	return u->sprite_recno;
}

static void guardar(const char *archivo)
{
	if( !game_file.save_game(archivo) )
		fprintf(stderr, "preparar: %s: %s\n", archivo, game_file.status_str());
}

static const int ESCENAS = 7;
static const char *COMO[ESCENAS] = { "perfil", "diagonal", "cae", "mata", "rodeado", "flechas", "guarida" };
static short puestos[40];
static int son;

static short sumar(int tipo, int x, int y, int mira, int vida)
{
	const short r = puestos[son++] = poner(tipo, x, y, mira);
	unit_array[r]->hit_points = vida;
	if( vida > unit_array[r]->max_hit_points )
		unit_array[r]->max_hit_points = vida;
	return r;
}

static void pelean(short a, short b)
{
	unit_array[a]->attack_unit(b);
	unit_array[b]->attack_unit(a);
}

extern "C" void preparar(int vuelta)
{
	if( vuelta < 3 )
		return;
	if( !buscar_campo() )
	{
		fprintf(stderr, "preparar: no hay un descampado\n");
		_Exit(1);
	}
	for( int dy = -8; dy < ALTO+8; dy++ )
		for( int dx = -8; dx < ANCHO+8; dx++ )
			if( campo_x+dx > 0 && campo_y+dy > 0 && campo_x+dx < MAX_WORLD_X_LOC-1 && campo_y+dy < MAX_WORLD_Y_LOC-1 )
				world.get_loc(campo_x+dx, campo_y+dy)->explored_on();
	int x[ESCENAS], y[ESCENAS];
	FILE *f = fopen(getenv("QUIENES"), "w");
	for( int i = 0; i < ESCENAS; i++ )
	{
		x[i] = campo_x+2+(i%4+i/6)*6;		// el que tira de lejos necesita lugar
		y[i] = campo_y+3+i/4*8;
		if( f )
			fprintf(f, "%s %d %d\n", COMO[i], x[i]+(i == 5 ? 2 : 0), y[i]);
	}
	if( f )
		fclose(f);
	char *lista = strdup(getenv("MONSTRUOS"));
	for( char *p = strtok(lista, " "); p; p = strtok(NULL, " ") )
	{
		const int tipo = atoi(p), lejos = tipo == UNIT_GREMJERM ? 3 : 1;		// Doink es el único que tira
		son = 0;
		pelean(sumar(tipo, x[0], y[0], 2, 1000), sumar(UNIT_NORMAN, x[0]+lejos, y[0], 6, 1000));
		pelean(sumar(tipo, x[1], y[1], 3, 1000), sumar(UNIT_NORMAN, x[1]+lejos, y[1]+lejos, 7, 1000));
		pelean(sumar(tipo, x[2], y[2], 2, 1), sumar(UNIT_NORMAN, x[2]+1, y[2], 6, 1000));
		pelean(sumar(tipo, x[3], y[3], 2, 1000), sumar(UNIT_NORMAN, x[3]+lejos, y[3], 6, 1));
		const short r = sumar(tipo, x[4], y[4], 2, 1000);
		unit_array[sumar(UNIT_NORMAN, x[4]-1, y[4], 2, 1000)]->attack_unit(r);
		unit_array[sumar(UNIT_NORMAN, x[4], y[4]+1, 0, 1000)]->attack_unit(r);
		pelean(r, sumar(UNIT_NORMAN, x[4]+1, y[4], 6, 1000));
		pelean(sumar(tipo, x[5], y[5], 2, 1000), sumar(UNIT_EGYPTIAN, x[5]+5, y[5], 6, 1000));
		const int de = ficha(tipo)->build_firm_monster(x[6]-1, y[6]-2);
		for( int k = 0; de && k < 2; k++ )
			unit_array[sumar(UNIT_NORMAN, x[6]+k-1, y[6]+2, 0, 1000)]->attack_firm(firm_array[de]->loc_x1, firm_array[de]->loc_y1);
		char archivo[40];
		snprintf(archivo, sizeof(archivo), "%d.SAV", tipo);
		guardar(archivo);
		for( int k = 0; k < son; k++ )
			unit_array.del(puestos[k]);
		if( de )
			firm_array.del_firm(de);
		for( int k = unit_array.size(); k > 0; k-- )		// los que salieron de la guarida al sacarla: si quedan ahí, la que sigue no entra
			if( !unit_array.is_deleted(k) && !unit_array[k]->is_civilian() && unit_array[k]->unit_id == tipo && unit_array[k]->cur_x_loc() >= campo_x-8 && unit_array[k]->cur_x_loc() < campo_x+ANCHO+8 &&
				unit_array[k]->cur_y_loc() >= campo_y-8 && unit_array[k]->cur_y_loc() < campo_y+ALTO+8 )
				unit_array.del(k);
		for( int k = site_array.size(); k > 0; k-- )		// y el oro que deja
			if( !site_array.is_deleted(k) && site_array[k]->map_x_loc >= campo_x-8 && site_array[k]->map_x_loc < campo_x+ANCHO+8 && site_array[k]->map_y_loc >= campo_y-8 && site_array[k]->map_y_loc < campo_y+ALTO+8 )
				site_array.del_site(k);
	}
	_Exit(0);
}
