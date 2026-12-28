// Dos etnias frente a frente, para mirar cómo pelea la gente (7k-moderno, GPL-2.0-or-later). Se enlaza con ../eventos/sonda.cpp y ordenes.cpp, que llaman a preparar().
// Sobre la partida avanzada deja, en el descampado más cercano al pueblo grande del jugador, una partida por cada par de PAREJAS ("1-10 7-5": números de raza):
// 1-10.SAV, con FILAS por bando (8), pegados y con la orden de atacarse; unos más sanos que otros, para que alguno caiga enseguida. Y en QUIENES, el casillero del medio. Lo arma pruebas/unidades/pelea.sh.
#include <ALL.h>
#include <stdlib.h>
#define private public
#define protected public
#include <OGAME.h>
#include <OGFILE.h>
#include <ONATION.h>
#include <ORACERES.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OUNITRES.h>
#include <OWORLD.h>
#undef private
#undef protected

static const int ANCHO = 16, ALTO = 12;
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

static short poner(int raza, int de, int x, int y)
{
	Unit *u = unit_array[unit_array.add_unit(race_res[raza]->basic_unit_id, de, RANK_SOLDIER, 80, x, y)];
	u->skill.skill_id = SKILL_LEADING;		// es lo que hace a un soldado
	u->skill.skill_level = 20;
	u->set_combat_level(60);
	return u->sprite_recno;
}

extern "C" void preparar(int vuelta)
{
	static int otro = 0;
	const int yo = nation_array.player_recno, filas = getenv("FILAS") ? atoi(getenv("FILAS")) : 8;
	if( vuelta == 3 )
	{
		if( !buscar_campo() )
		{
			fprintf(stderr, "preparar: no hay un descampado\n");
			_Exit(1);
		}
		for( int i = 1; i <= nation_array.size() && !otro; i++ )
			if( !nation_array.is_deleted(i) && i != yo && nation_array[yo]->get_relation(i)->has_contact )
				otro = i;
		nation_array[yo]->set_relation_status(otro, NATION_HOSTILE);
		nation_array[yo]->set_relation_should_attack(otro, 1, COMMAND_AUTO);
		nation_array[otro]->set_relation_should_attack(yo, 1, COMMAND_AUTO);
		if( FILE *f = fopen(getenv("QUIENES"), "w") )
		{
			fprintf(f, "campo %d %d\n", campo_x+ANCHO/2, campo_y+ALTO/2);
			fclose(f);
		}
	}
	if( vuelta != 4 )
		return;
	char *lista = strdup(getenv("PAREJAS"));
	for( char *p = strtok(lista, " "); p; p = strtok(NULL, " ") )
	{
		int a = 0, b = 0;
		sscanf(p, "%d-%d", &a, &b);
		short mias[64], suyas[64];
		int n = 0;
		for( int k = 0; k < filas && n < 64; k++, n++ )
		{
			const int x = campo_x+ANCHO/2-MIN(filas, 8)/2+k%8, y = campo_y+ALTO/2, atras = k/8;
			mias[n] = poner(a, yo, x, y+1+atras);
			suyas[n] = poner(b, otro, x, y-atras);
		}
		for( int i = 0; i < n; i++ )
		{
			unit_array[mias[i]]->hit_points = unit_array[mias[i]]->max_hit_points * (3 + i*5%8*6) / 100;
			unit_array[suyas[i]]->hit_points = unit_array[suyas[i]]->max_hit_points * (3 + (i*3+4)%8*6) / 100;
			unit_array[mias[i]]->attack_unit(suyas[i]);
			unit_array[suyas[i]]->attack_unit(mias[i]);
		}
		char archivo[40];
		snprintf(archivo, sizeof(archivo), "%s.SAV", p);
		if( !game_file.save_game(archivo) )
			fprintf(stderr, "preparar: %s: %s\n", archivo, game_file.status_str());
		for( int i = 0; i < n; i++ )
		{
			unit_array.del(mias[i]);
			unit_array.del(suyas[i]);
		}
	}
	free(lista);
}
