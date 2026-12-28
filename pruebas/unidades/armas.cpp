// Las seis armas de guerra juntas, en una partida (7k-moderno, GPL-2.0-or-later). Se enlaza con ../eventos/sonda.cpp y ordenes.cpp, que llaman a preparar().
// Sobre la partida avanzada deja, en el descampado más cercano al pueblo grande del jugador:
//   ARMAS.SAV    las seis en fila, una de cada una, quietas, y otras seis que se van caminando
//   PELEA.SAV    seis contra seis, a tiro y con la orden de atacar; las del otro reino, a punto de romperse, y el carro explosivo, encendido
//   RAMPA.SAV    las seis, una caravana y dos soldados suben en fila por un paso a una meseta
// y en QUIENES, el casillero del medio: "campo X Y". Lo arma pruebas/unidades/armas.sh, y para mirarlas alcanza con abrirlas en partida3d.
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
#include <OTERRAIN.h>
#include <OU_CART.h>
#include <OWORLD.h>
#undef private
#undef protected

static const int ARMAS[] = {UNIT_CATAPULT, UNIT_BALLISTA, UNIT_FLAMETHROWER, UNIT_CANNON, UNIT_EXPLOSIVE_CART, UNIT_F_BALLISTA};
static const int ANCHO = 20, ALTO = 14;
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

// Un paso de una meseta con lugar libre abajo para hacer fila, el más cercano al campo: (x, y), y para dónde baja
static bool buscar_rampa(int &rx, int &ry, int &bx, int &by)
{
	static const int V[4][2] = {{1, 0}, {0, 1}, {-1, 0}, {0, -1}};
	auto alto = [](int x, int y) {
		TerrainInfo *t = terrain_res[world.get_loc(x, y)->terrain_id];
		return MAX(t->average_type, t->secondary_type) < 4 ? 0 : MIN(t->average_type, t->secondary_type) == 4 ? 2 : 1;
	};
	int mejor = 1 << 30;
	for( int y = 12; y < MAX_WORLD_Y_LOC-12; y++ )
		for( int x = 12; x < MAX_WORLD_X_LOC-12; x++ )
			for( int v = 0; v < 4; v++ )
			{
				const int a = V[v][0], b = V[v][1], lejos = (x-campo_x)*(x-campo_x)+(y-campo_y)*(y-campo_y);
				if( lejos >= mejor || alto(x, y) != 1 || alto(x+a, y+b) != 0 || alto(x-a, y-b) != 2 )
					continue;
				bool sirve = true;
				for( int k = -3; k <= 9 && sirve; k++ )
					sirve = world.get_loc(x+a*k, y+b*k)->can_move(UNIT_LAND) && !world.get_loc(x+a*k, y+b*k)->has_unit(UNIT_LAND);
				if( sirve )
				{
					mejor = lejos;
					rx = x, ry = y, bx = a, by = b;
				}
			}
	return mejor < 1 << 30;
}

extern "C" void preparar(int vuelta)
{
	static short mias[6], suyas[6], andan[6];
	if( vuelta == 3 )
	{
		if( !buscar_campo() )
		{
			fprintf(stderr, "preparar: no hay un descampado\n");
			_Exit(1);
		}
		const int yo = nation_array.player_recno;
		for( int i = 0; i < 6; i++ )
		{
			mias[i] = poner(ARMAS[i], yo, campo_x+2+i*3, campo_y+3)->sprite_recno;
			unit_array[mias[i]]->final_dir = unit_array[mias[i]]->cur_dir = i % 2 ? 4 : 3;		// al sur y al sudeste: se les ve la cara
			Unit *u = poner(ARMAS[i], yo, campo_x+1+i*2, campo_y+9);
			u->move_to(campo_x+7+i*2, campo_y+9+i%3);
			andan[i] = u->sprite_recno;
		}
		if( FILE *f = fopen(getenv("QUIENES"), "w") )
		{
			fprintf(f, "campo %d %d\n", campo_x+ANCHO/2, campo_y+ALTO/2);
			fclose(f);
		}
		guardar("ARMAS.SAV");
	}
	if( vuelta == 4 )		// las que andaban se borran, y entran las de enfrente
	{
		const int yo = nation_array.player_recno;
		int otro = 0;
		for( int i = 1; i <= nation_array.size() && !otro; i++ )
			if( !nation_array.is_deleted(i) && i != yo && nation_array[yo]->get_relation(i)->has_contact )
				otro = i;
		nation_array[yo]->set_relation_status(otro, NATION_HOSTILE);
		nation_array[yo]->set_relation_should_attack(otro, 1, COMMAND_AUTO);
		nation_array[otro]->set_relation_should_attack(yo, 1, COMMAND_AUTO);
		for( int i = 0; i < 6; i++ )
			unit_array.del(andan[i]);
		for( int i = 0; i < 6; i++ )
		{
			// el lanzallamas y el carro, casi encima; los demás, a cinco casilleros
			const int lejos = ARMAS[i] == UNIT_FLAMETHROWER || ARMAS[i] == UNIT_EXPLOSIVE_CART ? 2 : 5;
			suyas[i] = poner(i == 4 ? UNIT_CATAPULT : ARMAS[i], otro, campo_x+2+i*3, campo_y+3+lejos)->sprite_recno;
		}
		for( int i = 0; i < 6; i++ )
		{
			unit_array[mias[i]]->attack_unit(suyas[i]);
			unit_array[suyas[i]]->attack_unit(mias[i]);
			unit_array[suyas[i]]->hit_points = 3;
		}
		((UnitExpCart *) unit_array[mias[4]])->trigger_explode();
		guardar("PELEA.SAV");
	}
	if( vuelta == 5 )
	{
		int x, y, a, b;
		if( buscar_rampa(x, y, a, b) )
		{
			static const int FILA[] = {UNIT_CATAPULT, UNIT_CARAVAN, UNIT_CANNON, UNIT_NORMAN, UNIT_BALLISTA, UNIT_FLAMETHROWER, UNIT_EXPLOSIVE_CART, UNIT_F_BALLISTA, UNIT_NORMAN};
			for( int i = 0; i < 9; i++ )
				poner(FILA[i], nation_array.player_recno, x+a*(i-0), y+b*(i-0))->move_to(x-a*3, y-b*3);
			for( int dy = -12; dy <= 12; dy++ )		// que se vea
				for( int dx = -12; dx <= 12; dx++ )
					world.get_loc(x+dx, y+dy)->explored_on();
			if( FILE *f = fopen(getenv("QUIENES"), "a") )
			{
				fprintf(f, "rampa %d %d baja %d %d\n", x, y, a, b);
				fclose(f);
			}
			guardar("RAMPA.SAV");
		}
		_Exit(0);
	}
}
