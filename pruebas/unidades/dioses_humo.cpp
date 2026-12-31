// El genio y uNkulunkulu en una partida (7k-moderno, GPL-2.0-or-later). Se enlaza con ../eventos/sonda.cpp y ordenes.cpp, que llaman a preparar().
// Sobre la partida avanzada deja, en el descampado más cercano al pueblo grande del jugador:
//   HUMO.SAV     los dos quietos y uno más de cada uno que se va volando; seis soldados enemigos y tres propios, dos de un reino en guerra al que se mandó no
//                atacar, un enemigo más lejos, y un general zulú propio
//   PODER_HUMO.SAV   lo mismo, con la orden dada: el genio a los soldados, y uNkulunkulu al general
//   VANO_HUMO.SAV    uNkulunkulu usa el suyo donde no hay nadie, al lado del general
//   FUERTE_HUMO.SAV  uNkulunkulu sobre un fuerte propio, y el genio a dos casilleros de donde apunta: lo usa desde ahí, sin moverse
//   SE_VAN_HUMO.SAV  lo mismo, quietos y casi sin rezos en sus sedes: se van a los veinte pasos
// y en QUIENES, "campo X Y" y "fuerte X Y". Lo arma pruebas/unidades/dioses_humo.sh. Está hecho sobre dioses_sol.cpp.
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

static const int ANCHO = 20, ALTO = 15;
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
	static short genio, viejo, general, sedes[2], vuelan[2];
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
		static const int RAZAS[] = {RACE_INDIAN, RACE_ZULU};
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
		genio = dios(UNIT_INDIAN_GOD, GOD_INDIAN, s[0], campo_x+4, campo_y+3)->sprite_recno;
		viejo = dios(UNIT_ZULU_GOD, GOD_ZULU, s[1], campo_x+14, campo_y+3)->sprite_recno;
		s[0]->god_unit_recno = genio;
		s[1]->god_unit_recno = viejo;
		Unit *u = dios(UNIT_INDIAN_GOD, GOD_INDIAN, s[0], campo_x+1, campo_y+12);
		u->move_to(campo_x+19, campo_y+12);
		vuelan[0] = u->sprite_recno;
		u = dios(UNIT_ZULU_GOD, GOD_ZULU, s[1], campo_x+7, campo_y+12);
		u->move_to(campo_x+19, campo_y+10);
		vuelan[1] = u->sprite_recno;
		for( int i = 0; i < 9; i++ )
		{
			const bool mio = i % 3 == 2;
			u = unit_array[unit_array.add_unit(race_res[mio ? RACE_INDIAN : RACE_NORMAN]->basic_unit_id, mio ? yo : otro, RANK_SOLDIER, 100, campo_x+3+(i%3)*2+i/3%2, campo_y+6+i/3*2)];
			u->skill.combat_level = 40;
			u->final_dir = u->cur_dir = 3;
			u->aggressive_mode = 0;
		}
		int neutral = 0;		// uno en guerra, pero al que el jugador mandó no atacar: el poder del genio no lo toca
		for( int i = 1; i <= nation_array.size() && !neutral; i++ )
			if( !nation_array.is_deleted(i) && i != yo && i != otro )
				neutral = i;
		nation_array[yo]->set_relation_status(neutral, NATION_HOSTILE);
		nation_array[yo]->set_relation_should_attack(neutral, 0, COMMAND_AUTO);
		for( int i = 0; i < 3; i++ )		// dos de ése adentro, y uno de los otros un casillero afuera
		{
			u = unit_array[unit_array.add_unit(race_res[RACE_NORMAN]->basic_unit_id, i < 2 ? neutral : otro, RANK_SOLDIER, 100, i < 2 ? campo_x+4+i*2 : campo_x+10, campo_y+(i < 2 ? 11 : 8))];
			u->final_dir = u->cur_dir = 3;
			u->aggressive_mode = 0;
		}
		u = unit_array[unit_array.add_unit(race_res[RACE_ZULU]->basic_unit_id, yo, RANK_GENERAL, 100, campo_x+15, campo_y+7)];
		u->skill.skill_id = SKILL_LEADING;
		u->skill.skill_level = 40;
		u->final_dir = u->cur_dir = 3;
		general = u->sprite_recno;
		if( FILE *f = fopen(getenv("QUIENES"), "w") )
		{
			fprintf(f, "campo %d %d\n", campo_x+ANCHO/2, campo_y+ALTO/2);
			fclose(f);
		}
		guardar("HUMO.SAV");
	}
	if( vuelta == 4 )
	{
		for( int v : vuelan )
			unit_array.del(v);
		unit_array[genio]->go_cast_power(campo_x+5, campo_y+8, 1, COMMAND_AUTO);
		unit_array[viejo]->go_cast_power(unit_array[general]->next_x_loc(), unit_array[general]->next_y_loc(), 1, COMMAND_AUTO);
		guardar("PODER_HUMO.SAV");
		unit_array[viejo]->stop2();
		unit_array[viejo]->go_cast_power(unit_array[general]->next_x_loc()+1, unit_array[general]->next_y_loc()+1, 1, COMMAND_AUTO);
		guardar("VANO_HUMO.SAV");
		Firm *fuerte = NULL;
		for( int i = 1; i <= firm_array.size() && !fuerte; i++ )
			if( !firm_array.is_deleted(i) && firm_array[i]->firm_id == FIRM_CAMP && firm_array[i]->nation_recno == yo && !firm_array[i]->under_construction )
				fuerte = firm_array[i];
		if( fuerte )
		{
			Unit *u = unit_array[viejo], *g = unit_array[genio];
			const int vx = u->cur_x, vy = u->cur_y;
			u->stop2();
			u->next_x = u->go_x = u->cur_x = (fuerte->center_x & ~1) * ZOOM_LOC_WIDTH;		// un dios sólo sale de casilleros pares
			u->next_y = u->go_y = u->cur_y = ((fuerte->center_y-2) & ~1) * ZOOM_LOC_HEIGHT;
			u->go_cast_power(fuerte->center_x, fuerte->center_y, 1, COMMAND_AUTO);
			g->go_cast_power(g->next_x_loc()+2, g->next_y_loc()+2, 1, COMMAND_AUTO);
			guardar("FUERTE_HUMO.SAV");
			if( FILE *f = fopen(getenv("QUIENES"), "a") )
			{
				fprintf(f, "fuerte %d %d\n", fuerte->center_x, fuerte->center_y);
				fclose(f);
			}
			u->next_x = u->go_x = u->cur_x = vx;
			u->next_y = u->go_y = u->cur_y = vy;
		}
		unit_array[genio]->stop2();
		unit_array[viejo]->stop2();
		for( int s : sedes )		// 0,15 por paso: se van a los 20
			((FirmBase *) firm_array[s])->pray_points = 4;
		guardar("SE_VAN_HUMO.SAV");
		_Exit(0);
	}
}
