// Los monstruos en una partida, para mirarlos (7k-moderno, GPL-2.0-or-later). Se enlaza con ../eventos/sonda.cpp y ordenes.cpp, que llaman a preparar().
// MONSTRUOS = los UNIT_* de OUNITRES.h, hasta trece. Sobre la partida avanzada deja, en el descampado más cercano al pueblo grande del jugador que tenga lugar:
//   QUIETOS.SAV   en filas de siete, cada uno con un soldado del jugador al lado; si son hasta cuatro, más separados y con su guarida atrás
//   ANDAN.SAV     los mismos, cruzando el campo: unos hacia acá y otros de costado. Si son hasta cuatro, por detrás de sus guaridas: para ver la silueta
//   PELEAN.SAV    cada uno contra un soldado, ya a tiro y con la orden de atacar
//   CAEN.SAV      lo mismo, y cada monstruo a punto de caer
// y en QUIENES, el casillero del medio: "campo X Y". Lo arma pruebas/unidades/monstruos.sh.
#include <ALL.h>
#include <stdlib.h>
#define private public
#define protected public
#include <OF_MONS.h>
#include <OFIRMA.h>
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

static const int TOPE = 13, POR_FILA = 7;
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

extern "C" void preparar(int vuelta)
{
	static int cuales[TOPE], son, ancho, x[TOPE], y[TOPE];
	static short monstruo[TOPE], soldado[TOPE];
	if( vuelta == 3 )
	{
		for( char *p = getenv("MONSTRUOS"); p && *p && son < TOPE; )
		{
			char *q;
			const int n = strtol(p, &q, 10);
			if( q == p )
				break;
			if( ficha(n) )
				cuales[son++] = n;
			p = q;
		}
		if( !son || !buscar_campo() )
		{
			fprintf(stderr, "preparar: faltan MONSTRUOS o un descampado\n");
			_Exit(1);
		}
		for( int dy = -8; dy < ALTO+8; dy++ )
			for( int dx = -8; dx < ANCHO+8; dx++ )
				if( campo_x+dx > 0 && campo_y+dy > 0 && campo_x+dx < MAX_WORLD_X_LOC-1 && campo_y+dy < MAX_WORLD_Y_LOC-1 )
					world.get_loc(campo_x+dx, campo_y+dy)->explored_on();
		const bool pocos = son <= 4;
		ancho = pocos ? 6 : 3;
		for( int i = 0; i < son; i++ )
		{
			x[i] = campo_x+2+i%POR_FILA*ancho;
			y[i] = campo_y+7+i/POR_FILA*5;
			if( pocos )
				ficha(cuales[i])->build_firm_monster(x[i]-1, campo_y+2);
			monstruo[i] = poner(cuales[i], x[i], y[i], i%2 ? 4 : 3);		// al sur y al sudeste: se les ve la cara
			soldado[i] = poner(UNIT_NORMAN, x[i]+1, y[i]+1, 4);
		}
		if( FILE *f = fopen(getenv("QUIENES"), "w") )
		{
			fprintf(f, "campo %d %d\n", campo_x+2+(MIN(son, POR_FILA)-1)*ancho/2+(pocos ? 1 : 0), campo_y+7+(son-1)/POR_FILA*5/2+1);
			fclose(f);
		}
		guardar("QUIETOS.SAV");
	}
	if( vuelta == 4 )
	{
		for( int i = 0; i < son; i++ )
		{
			unit_array.del(soldado[i]);
			unit_array.del(monstruo[i]);
		}
		for( int i = 0; i < son; i++ )		// los de atrás, hacia acá; los de adelante, de costado; si son pocos, por detrás de las guaridas, que los tapan
		{
			if( son <= 4 )
			{
				monstruo[i] = poner(cuales[i], x[i]-2, campo_y+1, 2);
				unit_array[monstruo[i]]->move_to(x[i]+3, campo_y+1);
				continue;
			}
			const bool atras = i < POR_FILA;
			monstruo[i] = atras ? poner(cuales[i], campo_x+2+i*3, campo_y+2, 4) : poner(cuales[i], campo_x+(i%2 ? 1 : 4), campo_y+13+(i-POR_FILA), 2);
			unit_array[monstruo[i]]->move_to(atras ? campo_x+2+i*3 : campo_x+(i%2 ? 18 : 22), atras ? campo_y+11 : campo_y+13+(i-POR_FILA));
		}
		guardar("ANDAN.SAV");
	}
	if( vuelta == 5 )
	{
		for( int i = 0; i < son; i++ )
		{
			unit_array.del(monstruo[i]);
			monstruo[i] = poner(cuales[i], x[i], y[i], 4);
			soldado[i] = poner(UNIT_NORMAN, x[i], y[i]+(cuales[i] == UNIT_GREMJERM ? 3 : 1), 0);		// Doink es el único que pelea de lejos
			unit_array[soldado[i]]->hit_points = unit_array[soldado[i]]->max_hit_points = 1000;
			unit_array[monstruo[i]]->attack_unit(soldado[i]);
			unit_array[soldado[i]]->attack_unit(monstruo[i]);
		}
		guardar("PELEAN.SAV");
		for( int i = 0; i < son; i++ )
			unit_array[monstruo[i]]->hit_points = 1;
		guardar("CAEN.SAV");
		_Exit(0);
	}
}
