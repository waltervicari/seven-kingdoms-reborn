// Arma la partida de ejemplo de "./sk recorrer" (7k-moderno, GPL-2.0-or-later).
// Se enlaza con los .o ya compilados usando --wrap, como pruebas/invariantes: no toca juego/.
// La corre "./sk recorrer --rehacer-partida" con: -demo -noif -rnd SEMILLA -speed 99.
//
// La IA maneja el reino del jugador hasta la fecha pedida; ahí se lo devuelve a una persona, se agrega
// lo que falte para tener de todo a mano, se guarda en pausa y se anota dónde quedó cada cosa.
// Después, la normal se guarda también a un día de terminar, de tres maneras: ganando, contra un rival y por plazo.
// Variables: SALIDA (json con las posiciones), SKCONFIG (donde quedan las partidas y HALLFAME.DAT) y EXTREMA: si
// está, la misma partida con los nombres más largos y los números más grandes que puede dar el juego, para
// comprobar que los textos entren también en el peor caso. Las cosas quedan en los mismos lugares.
#include <ALL.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <OBATTLE.h>
#include <OCONFIG.h>
#include <OFIRMALL.h>
#include <OFIRMRES.h>
#include <OFONT.h>
#include <OGAME.h>
#include <OGFILE.h>
#define private public		// hall_fame_array
#include <OGAMHALL.h>
#undef private
#include <OGODRES.h>
#include <OINFO.h>
#include <OMISC.h>
#include <ONEWS.h>
#include <ONATION.h>
#include <OPOWER.h>
#include <ORACERES.h>
#include <OSITE.h>
#include <OSKILL.h>
#include <OSPY.h>
#include <OSYS.h>
#include <OTALKRES.h>
#include <OTECHRES.h>
#include <OTOWN.h>
#include <OUNITALL.h>
#include <OUNITRES.h>
#include <OWORLD.h>

#define ANIO 1006			// "26 de septiembre de 1006" es de las fechas más largas en todos los idiomas
#define MES 9
#define DIA 26
#define ARCHIVO "ELEN_001.SAV"

static FILE* out;
static int yo;				// reino del jugador
static int capital;		// su pueblo más grande
static int anotados;

// La fecha del archivo se ve en la lista de partidas: que no dependa del día en que se armó.
extern "C" time_t __wrap_time(time_t* t)
{
	time_t fija = getenv("EXTREMA") ? 1853953680 : 1767268800;		// 2028-09-30 19:08 y 2026-01-01 12:00 UTC
	if( t )
		*t = fija;
	return fija;
}

static void anotar(const char* nombre, int x, int y)
{
	fprintf(out, "%s\n  \"%s\": [%d, %d]", anotados++ ? "," : "", nombre, x, y);
}

// ---- dónde poner cosas ----

static int libre(int x, int y, int margen, int mar)
{
	for( int j=y-margen ; j<=y+margen ; j++ )
	{
		for( int i=x-margen ; i<=x+margen ; i++ )
		{
			if( i<0 || j<0 || i>=MAX_WORLD_X_LOC || j>=MAX_WORLD_Y_LOC )
				return 0;
			Location* l = world.get_loc(i, j);
			if( l->cargo_recno || l->air_cargo_recno || l->has_site() || l->is_plant() || !(mar ? l->sailable() : l->walkable()) )
				return 0;
		}
	}
	return 1;
}

// El lugar libre más cercano a (cx,cy), en espiral cuadrada. Coordenadas pares: las piden los barcos.
static int buscar(int cx, int cy, int margen, int mar, int& x, int& y)
{
	for( int r=0 ; r<MAX_WORLD_X_LOC ; r++ )
		for( y=cy-r ; y<=cy+r ; y++ )
			for( x=cx-r ; x<=cx+r ; x++ )
				if( (abs(x-cx)==r || abs(y-cy)==r) && x%2==0 && y%2==0 && libre(x, y, margen, mar) )
					return 1;
	return 0;
}

// nombre NULL: hace falta que exista, pero no se visita.
static Unit* unidad(const char* nombre, int unitId, int rango, int mar=0)
{
	Town* t = town_array[capital];
	int x, y;
	if( !buscar(t->center_x, t->center_y, 2, mar, x, y) )
		return NULL;
	int recno = unit_array.add_unit(unitId, yo, rango, 80, x, y);
	if( nombre )
		anotar(nombre, x, y);
	return unit_array[recno];
}

static Firm* edificio(const char* nombre, int firmId, const char* codigo=NULL, int constructor=0)
{
	Town* t = town_array[capital];
	FirmInfo* f = firm_res[firmId];
	for( int r=0 ; r<MAX_WORLD_X_LOC ; r++ )
		for( int y=t->center_y-r ; y<=t->center_y+r ; y++ )
			for( int x=t->center_x-r ; x<=t->center_x+r ; x++ )
			{
				if( (abs(x-t->center_x)!=r && abs(y-t->center_y)!=r) || x<1 || y<1 ||
					 x+f->loc_width>=MAX_WORLD_X_LOC || y+f->loc_height>=MAX_WORLD_Y_LOC || !world.can_build_firm(x, y, firmId) )
					continue;
				int recno = firm_array.build_firm(x, y, yo, firmId, (char*)codigo, constructor);
				if( !recno )
					continue;
				Firm* firma = firm_array[recno];
				anotar(nombre, firma->center_x, firma->center_y);
				return firma;
			}
	return NULL;
}

// ---- lo que ya hay ----

static void anotar_edificio(const char* nombre, int firmId)
{
	Firm* mejor = NULL;
	for( int i=1 ; i<=firm_array.size() ; i++ )
	{
		if( firm_array.is_deleted(i) )
			continue;
		Firm* f = firm_array[i];
		if( f->firm_id!=firmId || f->nation_recno!=(firmId==FIRM_MONSTER ? 0 : yo) || f->under_construction )
			continue;
		if( !mejor || f->worker_count + (f->overseer_recno ? 10 : 0) > mejor->worker_count + (mejor->overseer_recno ? 10 : 0) )
			mejor = f;		// el que más tiene para mostrar
	}
	if( mejor )
		anotar(nombre, mejor->center_x, mejor->center_y);
}

static int anotar_pueblo(const char* nombre, int propio, int nacion)
{
	int mejor = 0;
	for( int i=1 ; i<=town_array.size() ; i++ )
	{
		if( town_array.is_deleted(i) )
			continue;
		Town* t = town_array[i];
		if( propio ? t->nation_recno!=yo : (nacion ? (!t->nation_recno || t->nation_recno==yo) : t->nation_recno!=0) )
			continue;
		if( !mejor || t->population > town_array[mejor]->population )
			mejor = i;
	}
	if( mejor )
		anotar(nombre, town_array[mejor]->center_x, town_array[mejor]->center_y);
	return mejor;
}

// Un espía nuestro metido en un pueblo ajeno o entre los obreros de un edificio ajeno.
static void espia_infiltrado(int lugar, int para, int raza)
{
	int recno = spy_array.add_spy();
	Spy* s = spy_array[recno];
	s->spy_place = 0;
	s->race_id = raza;
	s->name_id = race_res[raza]->get_new_name_id();
	s->true_nation_recno = yo;
	s->spy_skill = 64;
	s->spy_loyalty = 72;
	s->set_place(lugar, para);
	if( lugar==SPY_FIRM )
		firm_array[para]->worker_array[0].spy_recno = recno;
}

static void infiltrar()
{
	int t = anotar_pueblo("pueblo_con_espia", 0, 1);
	espia_infiltrado(SPY_TOWN, t, town_array[t]->majority_race());
	for( int i=1 ; i<=firm_array.size() ; i++ )
	{
		if( firm_array.is_deleted(i) )
			continue;
		Firm* f = firm_array[i];
		if( f->firm_id!=FIRM_CAMP || !f->nation_recno || f->nation_recno==yo || !f->overseer_recno ||
			 !f->worker_count || !f->worker_array[0].race_id || f->worker_array[0].spy_recno )
			continue;
		anotar("fuerte_con_espia", f->center_x, f->center_y);
		espia_infiltrado(SPY_FIRM, i, f->worker_array[0].race_id);
		break;
	}
}

static void devolver_el_reino()
{
	Nation* n = nation_array[yo];
	n->nation_type = NATION_OWN;
	n->nation_name_id = -yo;		// el nombre que eligió la persona, no el de un rey de la IA
	nation_array.ai_nation_count--;
	for( int i=1 ; i<=town_array.size() ; i++ )
		if( !town_array.is_deleted(i) && town_array[i]->nation_recno==yo )
			town_array[i]->ai_town = 0;
	for( int i=1 ; i<=firm_array.size() ; i++ )
		if( !firm_array.is_deleted(i) && firm_array[i]->nation_recno==yo )
			firm_array[i]->firm_ai = 0;
	for( int i=1 ; i<=unit_array.size() ; i++ )
		if( !unit_array.is_deleted(i) && unit_array[i]->nation_recno==yo )
			unit_array[i]->ai_unit = 0;

	// Un reino de una persona tiene vacías las listas de la IA. Nadie las pone al día, y Nation::ai_defend (que el juego llama
	// también para la persona) buscaría en ellas un fuerte que ya no está: la partida se caía a los pocos segundos de andar.
	n->ai_town_count = n->ai_base_count = n->ai_mine_count = n->ai_factory_count = n->ai_camp_count = 0;
	n->ai_research_count = n->ai_war_count = n->ai_harbor_count = n->ai_market_count = n->ai_inn_count = 0;
	n->ai_general_count = n->ai_caravan_count = n->ai_ship_count = 0;
	n->ai_base_town_count = n->ai_region_count = 0;
}

// ---- la partida extrema ----

// El nombre más ancho de una raza. Si `corto`, el que se usa para nombrar a un reino.
static int nombre_largo(int raza, int corto=0)
{
	RaceInfo* r = race_res[raza];
	int mejor=0, ancho=0;
	for( int a=1 ; a<=r->first_name_count ; a++ )
		for( int b=1 ; b<=MAX(r->last_name_count, 3) ; b++ )		// sin apellidos: Nombre, Nombre II, Nombre III
		{
			int id = a<<8 | b;
			int w = font_san.text_width(corto ? r->get_single_name(id) : r->get_name(id));
			if( w > ancho )
			{
				ancho = w;
				mejor = id;
			}
		}
	return mejor;
}

static void exagerar_edificio(Firm* f)
{
	f->cur_year_income = f->nation_recno==yo ? 28450 : 0;
	f->last_year_income = 0;
	for( int i=0 ; i<f->worker_count ; i++ )
	{
		Worker* w = f->worker_array+i;
		if( !w->race_id )
			continue;
		w->name_id = nombre_largo(w->race_id);
		w->skill_level = 100;
		w->combat_level = 100;
		w->worker_loyalty = 100;
	}
	if( f->nation_recno != yo )
		return;
	switch( f->firm_id )
	{
		case FIRM_MINE:
			((FirmMine*)f)->stock_qty = ((FirmMine*)f)->max_stock_qty;
			((FirmMine*)f)->reserve_qty = 98765;
			site_array[((FirmMine*)f)->site_recno]->reserve_qty = 98765;
			((FirmMine*)f)->cur_month_production = 188;
			break;

		case FIRM_FACTORY:
			((FirmFactory*)f)->product_raw_id = 2;		// cobre, el nombre más largo
			((FirmFactory*)f)->stock_qty = ((FirmFactory*)f)->max_stock_qty;
			((FirmFactory*)f)->raw_stock_qty = ((FirmFactory*)f)->max_raw_stock_qty;
			((FirmFactory*)f)->cur_month_production = 188;
			break;

		case FIRM_MARKET:
		{
			FirmMarket* m = (FirmMarket*) f;
			for( int i=0 ; i<MAX_MARKET_GOODS ; i++ )
			{
				MarketGoods* g = m->market_goods_array+i;
				if( !g->raw_id && !g->product_raw_id )
				{
					int bien = i+1;		// un mercado no tiene lo mismo en dos lugares
					while( i==0 ? m->market_raw_array[bien-1] : m->market_product_array[bien-1] )
						bien = bien%MAX_PRODUCT + 1;
					m->set_goods(i==0, bien, i);
				}
				g->stock_qty = m->max_stock_qty;
				g->cur_year_sales = i==1 ? 12888 : 2420;
				g->last_year_sales = 0;
				g->month_demand = 288;
			}
			m->restock_type = RESTOCK_ANY;
			break;
		}

		case FIRM_WAR_FACTORY:
		{
			FirmWar* w = (FirmWar*) f;
			for( int i=0 ; i<MAX_BUILD_QUEUE ; i++ )
				w->build_queue_array[i] = i<10 ? UNIT_FLAMETHROWER : UNIT_EXPLOSIVE_CART;
			w->build_queue_count = MAX_BUILD_QUEUE;
			w->build_unit_id = UNIT_FLAMETHROWER;
			break;
		}

		case FIRM_INN:
		{
			static const char oficios[] = { SKILL_CONSTRUCTION, SKILL_RESEARCH, SKILL_MFT, SKILL_LEADING, SKILL_SPYING, SKILL_MINING };
			FirmInn* p = (FirmInn*) f;
			p->inn_unit_count = MAX_INN_UNIT;
			for( int i=0 ; i<MAX_INN_UNIT ; i++ )
			{
				InnUnit* u = p->inn_unit_array+i;
				u->unit_id = race_res[i%MAX_RACE+1]->basic_unit_id;
				u->skill.skill_id = oficios[i%6];
				u->skill.skill_level = 100;
				u->skill.combat_level = 100;
				u->set_hire_cost();
			}
			break;
		}
	}
}

// Un espía en un pueblo o en un edificio cuenta con su raza: el pueblo sabe cuántos habitantes y cuántos espías tiene de cada una,
// y si no coinciden el juego se cae cuando lo busca (Firm::pull_town_people).
static void cambiar_raza(Spy* s, int raza)
{
	Town* t = NULL;
	int trabaja = 0;

	if( s->spy_place==SPY_TOWN )
	{
		t = town_array[s->spy_place_para];
		t->race_spy_count_array[s->race_id-1]--;
		t->race_spy_count_array[raza-1]++;
		trabaja = t->jobless_race_pop_array[s->race_id-1]==0;
	}
	else if( s->spy_place==SPY_FIRM )
	{
		Firm* f = firm_array[s->spy_place_para];
		Worker* w = NULL;
		for( int i=0 ; i<f->worker_count ; i++ )
			if( f->worker_array[i].spy_recno==s->spy_recno )
				w = f->worker_array+i;
		if( !w || !w->town_recno )
			return;		// es el que manda, o un soldado: cambiarlo es cambiar una unidad
		w->race_id = raza;		// la persona entera: al salir del edificio, la raza y el nombre salen de su cuerpo (unit_id)
		w->unit_id = race_res[raza]->basic_unit_id;
		w->name_id = nombre_largo(raza);
		t = town_array[w->town_recno];
		trabaja = 1;
	}
	t->inc_pop(raza, trabaja, 100);
	t->dec_pop(s->race_id, trabaja);
	s->race_id = raza;
}

static void exagerar(UnitCaravan* caravana, UnitMarine* barco)
{
	int i, j;

	font_san.init("SAN", 0);		// sin pantalla no se cargan

	for( i=1 ; i<=nation_array.size() ; i++ )
	{
		if( nation_array.is_deleted(i) )
			continue;
		Nation* n = nation_array[i];
		n->cash = 987654;
		n->food = 98765;
		n->reputation = i==yo ? -100 : 100;
		if( i != yo )
		{
			if( i == (yo==1 ? 2 : 1) )
			{
				n->race_id = RACE_EGYPTIAN;		// los nombres de reino más largos, en el que se elige en F1
				if( n->king_unit_recno )			// un reino es de la raza de su rey
				{
					Unit* rey = unit_array[n->king_unit_recno];		// si está a mitad de un golpe lo sigue: pararlo cambia el minimapa
					rey->race_id = RACE_EGYPTIAN;
					rey->init_unit_id(race_res[RACE_EGYPTIAN]->basic_unit_id);
				}
			}
			n->nation_name_id = nombre_largo(n->race_id, 1);
		}
		for( j=0 ; j<INCOME_TYPE_COUNT ; j++ )
			n->cur_year_income_array[j] = 123456;
		for( j=0 ; j<EXPENSE_TYPE_COUNT ; j++ )
			n->cur_year_expense_array[j] = 123456;
		n->cur_year_income = n->cur_year_expense = 123456;
		for( j=1 ; j<=nation_array.size() ; j++ )
		{
			if( j==i || nation_array.is_deleted(j) )
				continue;
			NationRelation* r = n->get_relation(j);
			for( int k=0 ; k<IMPORT_TYPE_COUNT ; k++ )
				r->cur_year_import[k] = 12345;
			r->last_change_status_date = info.game_date - 455;		// 1 año y 3 meses
			if( i!=yo && j!=yo )
			{
				static const char estados[] = { NATION_NEUTRAL, NATION_FRIENDLY, NATION_ALLIANCE, NATION_TENSE, NATION_HOSTILE };
				r->status = estados[(i+j)%5];
				n->relation_status_array[j-1] = r->status;
				r->trade_treaty = r->status!=NATION_HOSTILE;
			}
		}
	}
	strcpy(nation_array.human_name_array[yo-1], "Maximiliane");

	for( i=1 ; i<=town_array.size() ; i++ )
	{
		if( town_array.is_deleted(i) )
			continue;
		Town* t = town_array[i];
		for( j=0 ; j<MAX_RACE ; j++ )
		{
			if( t->nation_recno )
			{
				t->race_loyalty_array[j] = 100;
				t->race_target_loyalty_array[j] = 88;
			}
			else
				t->race_resistance_array[j][yo-1] = 100;
		}
	}

	for( i=1 ; i<=firm_array.size() ; i++ )
		if( !firm_array.is_deleted(i) )
			exagerar_edificio(firm_array[i]);

	for( i=1 ; i<=unit_array.size() ; i++ )
	{
		if( unit_array.is_deleted(i) )
			continue;
		Unit* u = unit_array[i];
		if( !u->race_id )
			continue;
		u->name_id = nombre_largo(u->race_id);
		u->skill.combat_level = 100;
		if( u->skill.skill_id )
			u->skill.skill_level = 100;
		u->loyalty = 100;
		u->target_loyalty = 88;
		u->nation_contribution = 188;
	}

	for( i=1 ; i<=spy_array.size() ; i++ )
	{
		if( spy_array.is_deleted(i) )
			continue;
		Spy* s = spy_array[i];
		if( s->true_nation_recno==yo && s->spy_place!=SPY_MOBILE )
			cambiar_raza(s, i%2 ? RACE_VIKING : RACE_NORMAN);		// los nombres más anchos
		s->name_id = nombre_largo(s->race_id);
		s->spy_skill = 100;
		s->spy_loyalty = 100;
	}

	// los espías trajeron otras razas a la capital: sin campesinos de la que queda elegida, no se puede entrenar
	for( i=1 ; i<=MAX_RACE ; i++ )
		if( town_array[capital]->race_pop_array[i-1] && !town_array[capital]->jobless_race_pop_array[i-1] )
			for( j=0 ; j<3 ; j++ )
				town_array[capital]->inc_pop(i, 0, 100);

	static const int armas[] = { UNIT_CATAPULT, UNIT_EXPLOSIVE_CART, UNIT_FLAMETHROWER };
	for( i=1 ; i<=tech_res.tech_count ; i++ )
		for( j=0 ; j<3 ; j++ )
			if( tech_res[i]->unit_id == armas[j] )
				tech_res[i]->set_nation_tech_level(yo, tech_res[i]->max_tech_level);

	//---- caravana con sus tres paradas, barco en el único puerto, y carga ----//

	static const int paradas[] = { FIRM_FACTORY, FIRM_MARKET, FIRM_MINE, FIRM_HARBOR };
	for( i=0 ; i<4 ; i++ )
		for( j=1 ; j<=firm_array.size() ; j++ )
			if( !firm_array.is_deleted(j) && firm_array[j]->firm_id==paradas[i] && firm_array[j]->nation_recno==yo )
			{
				TradeStop* s = i<3 ? (TradeStop*) (caravana->stop_array+i) : barco->stop_array;
				s->firm_recno = j;
				s->firm_loc_x1 = firm_array[j]->loc_x1;
				s->firm_loc_y1 = firm_array[j]->loc_y1;
				s->pick_up_set_auto();
				if( paradas[i]==FIRM_FACTORY )		// ahí hay una sola cosa para levantar, y va elegida
					s->pick_up_toggle(((FirmFactory*)firm_array[j])->product_raw_id + MAX_RAW);
				else if( paradas[i]==FIRM_MINE )
					s->pick_up_toggle(((FirmMine*)firm_array[j])->raw_id);
				if( i<3 )
					caravana->stop_array[i].firm_id = paradas[i];
				break;
			}
	caravana->stop_defined_num = 3;
	barco->stop_defined_num = barco->dest_stop_id = 1;
	barco->stop_array[0].update_pick_up();
	for( i=0 ; i<MAX_RAW ; i++ )
	{
		caravana->raw_qty_array[i] = caravana->product_raw_qty_array[i] = 100;
		barco->raw_qty_array[i] = barco->product_raw_qty_array[i] = 100;
	}

	//---- lo que hay en el suelo, al lado del soldado ----//

	int x, y;
	Town* t = town_array[capital];
	if( buscar(t->center_x+14, t->center_y, 1, 0, x, y) )
	{
		site_array.add_site(x, y, SITE_RAW, 2, 98765);
		anotar("recurso", x, y);
	}
	if( buscar(t->center_x+14, t->center_y, 1, 0, x, y) )
	{
		site_array.add_site(x, y, SITE_SCROLL, RACE_EGYPTIAN);
		anotar("pergamino", x, y);
	}
	if( buscar(t->center_x+14, t->center_y, 1, 0, x, y) )
	{
		site_array.add_site(x, y, SITE_GOLD_COIN, 988);
		anotar("tesoro", x, y);
	}
}

// Los mensajes más largos de cada clase, con los nombres más largos. Va después de cambiar los nombres.
static void exagerar_mensajes()
{
	int otros[MAX_NATION], cuantos=0;
	for( int i=1 ; i<=nation_array.size() ; i++ )
		if( i!=yo && !nation_array.is_deleted(i) )
			otros[cuantos++] = i;
	for( int id=1 ; id<=MAX_TALK_TYPE ; id++ )
		for( int k=0 ; k<2 ; k++ )
		{
			int de = k ? yo : otros[id%cuantos], a = k ? otros[id%cuantos] : yo, tercero = otros[(id+1)%cuantos];
			TalkMsg m;
			memset(&m, 0, sizeof(m));
			m.talk_id = id;
			m.talk_para1 = tercero;
			if( id==TALK_GIVE_TRIBUTE || id==TALK_DEMAND_TRIBUTE || id==TALK_GIVE_AID || id==TALK_DEMAND_AID )
				m.talk_para1 = 4000;
			else if( id==TALK_REQUEST_BUY_FOOD )
			{
				m.talk_para1 = 4000;
				m.talk_para2 = 20;
			}
			else if( id==TALK_GIVE_TECH || id==TALK_DEMAND_TECH )
			{
				m.talk_para1 = 6;
				m.talk_para2 = 3;
			}
			else if( id==TALK_REQUEST_TRADE_EMBARGO || id==TALK_REQUEST_DECLARE_WAR || id==TALK_REQUEST_MILITARY_AID )
				m.talk_para1 = tercero;
			else if( id==TALK_REQUEST_SURRENDER )
				m.talk_para1 = 9000;		// en decenas
			m.date = info.game_date - (id==TALK_REQUEST_TRADE_EMBARGO || id==TALK_REQUEST_DECLARE_WAR ||
				id==TALK_REQUEST_MILITARY_AID || id==TALK_REQUEST_BUY_FOOD ? 0 : 1);		// los más largos, arriba
			m.from_nation_recno = de;
			m.to_nation_recno = a;
			m.reply_type = k ? REPLY_ACCEPT : REPLY_REJECT;
			m.reply_date = m.date;
			talk_res.talk_msg_array.linkin(&m);
		}

	//---- noticias, de las que llevan más nombres ----//

	int general=0, fuerte=0, espia=0, pueblo_ajeno=0, i;
	for( i=1 ; i<=unit_array.size() ; i++ )
		if( !unit_array.is_deleted(i) && unit_array[i]->nation_recno==yo && unit_array[i]->rank_id==RANK_GENERAL )
			general = i;
	for( i=1 ; i<=firm_array.size() ; i++ )
		if( !firm_array.is_deleted(i) && firm_array[i]->nation_recno==yo && firm_array[i]->firm_id==FIRM_MARKET )
			fuerte = i;
	for( i=1 ; i<=spy_array.size() ; i++ )
		if( !spy_array.is_deleted(i) && spy_array[i]->true_nation_recno==yo && spy_array[i]->spy_place==SPY_FIRM )
			espia = i;
	for( i=1 ; i<=town_array.size() ; i++ )
		if( !town_array.is_deleted(i) && !town_array[i]->nation_recno )
			pueblo_ajeno = i;
	for( i=0 ; i<2 ; i++ )
	{
		int otro = otros[i%cuantos];
		news_array.nation_surrender(otro, otros[(i+1)%cuantos]);
		news_array.unit_betray(general, otro);
		news_array.firm_captured(fuerte, otro, i);
		news_array.firm_destroyed(fuerte, NULL, otro);
		news_array.spy_killed(espia);
		news_array.unit_assassinated(general, i);
		news_array.town_surrendered(capital, otro);
		news_array.migrate(capital, pueblo_ajeno, RACE_JAPANESE, 28, fuerte);
		news_array.scroll_acquired(otro, RACE_EGYPTIAN);
		news_array.weapon_ship_worn_out(UNIT_FLAMETHROWER, 3);
	}
}

static void salon_de_la_fama()
{
	static const char* nombres[] = { "Leonor", "Guillermo", "Alexandra", "Ivan" };
	for( int i=0 ; i<4 ; i++ )
	{
		HallFameEntry* h = hall_of_fame.hall_fame_array+i;
		memset(h, 0, sizeof(*h));
		strcpy(h->player_name, nombres[i]);
		h->race_id = i*2+1;
		h->start_year = 1000;
		h->end_year = 1048 - i*7;
		h->score = 400 - i*105;
		h->population = 640 - i*130;
		h->difficulty_rating = 180 - i*40;
	}
	hall_of_fame.set_last_savegame_file_name(ARCHIVO);
	hall_of_fame.write_hall_of_fame();
}

static void guardar(const char* archivo)
{
	info.total_play_time = 3 * 3600 * 1000;
	info.start_play_time = misc.get_time();
	if( !game_file.save_game(archivo) )
	{
		fprintf(stderr, "no se pudo guardar %s: %s\n", archivo, game_file.status_str());
		_Exit(1);
	}
}

// La partida ya guardada, con una meta que se cumple al día siguiente.
static void guardar_finales()
{
	int gente=0, economia=0;		// lo más que tiene un rival
	info.set_rank_data(0);
	for( int i=1 ; i<=nation_array.size() ; i++ )
		if( i!=yo && !nation_array.is_deleted(i) )
		{
			gente = MAX(gente, nation_array[i]->all_population());
			economia = MAX(economia, info.get_rank_score(3, i));
		}
	int mi_gente = nation_array[yo]->all_population(), mi_economia = info.get_rank_score(3, yo);
	if( mi_gente < gente+10 || economia < mi_economia+10 )
	{
		fprintf(stderr, "gente %d contra %d, economía %d contra %d: probar otra semilla\n", mi_gente, gente, mi_economia, economia);
		_Exit(1);
	}

	config.goal_population_flag = 1;
	config.goal_population = (mi_gente+gente) / 2;
	guardar("VICTORIA.SAV");
	config.goal_population_flag = 0;

	config.goal_economic_score_flag = 1;
	config.goal_economic_score = (mi_economia+economia) / 2;
	guardar("RIVAL.SAV");
	config.goal_economic_score_flag = 0;

	config.goal_year_limit_flag = 1;
	info.goal_deadline = info.game_date+1;
	guardar("PLAZO.SAV");
}

static void armar()
{
	Nation* n = nation_array[yo];
	devolver_el_reino();
	misc.unlock_seed();

	fprintf(out, "{");
	capital = anotar_pueblo("pueblo", 1, 0);
	Town* t = town_array[capital];
	t->init_pop(n->race_id, 12, 90);		// la IA les da trabajo a todos, y sin campesinos no se puede entrenar
	t->auto_set_layout();
	anotar_pueblo("pueblo_independiente", 0, 0);
	anotar_edificio("fuerte", FIRM_CAMP);
	anotar_edificio("mina", FIRM_MINE);
	anotar_edificio("fabrica", FIRM_FACTORY);
	anotar_edificio("mercado", FIRM_MARKET);
	anotar_edificio("torre", FIRM_RESEARCH);
	anotar_edificio("fabrica_de_guerra", FIRM_WAR_FACTORY);
	anotar_edificio("posada", FIRM_INN);
	anotar_edificio("guarida", FIRM_MONSTER);
	infiltrar();

	tech_res.inc_all_tech_level(yo);
	god_res.enable_know_all(yo);		// sin esto la sede queda sin dios y su panel se cae
	int humano = race_res[n->race_id]->basic_unit_id;
	Unit* u;
	Firm* sede = edificio("sede", FIRM_BASE, race_res[n->race_id]->code);
	Firm* f = sede;
	if( f )
	{
		f->complete_construction();
		((FirmBase*)f)->pray_points = 120;
		for( int i=0 ; i<4 ; i++ )
		{
			u = unidad(NULL, humano, i ? RANK_SOLDIER : RANK_GENERAL);
			u->skill.skill_id = SKILL_PRAYING; u->skill.skill_level = 60 - i*12;
			f->assign_unit(u->sprite_recno);
		}
	}
	if( (f = edificio("puerto", FIRM_HARBOR)) )
		f->complete_construction();
	u = unidad(NULL, humano, RANK_SOLDIER);
	u->skill.skill_id = SKILL_CONSTRUCTION; u->skill.skill_level = 30;
	if( (f = edificio("obra", FIRM_MARKET, NULL, u->sprite_recno)) )
		f->hit_points = f->max_hit_points / 3;

	u = unidad("soldado", humano, RANK_SOLDIER);
	u->skill.skill_id = SKILL_LEADING; u->skill.skill_level = 24; u->set_combat_level(45);
	u = unidad("general", humano, RANK_GENERAL);
	u->skill.skill_id = SKILL_LEADING; u->skill.skill_level = 71; u->set_combat_level(83);
	u = unidad("obrero", humano, RANK_SOLDIER);
	u->skill.skill_id = SKILL_CONSTRUCTION; u->skill.skill_level = 38;
	u = unidad("espia", humano, RANK_SOLDIER);
	u->spy_recno = spy_array.add_spy(u->sprite_recno, 52);		// un espía no lleva oficio: el juego nunca deja SKILL_SPYING en la unidad
	unidad("catapulta", UNIT_CATAPULT, RANK_SOLDIER);
	Unit* caravana = unidad("caravana", UNIT_CARAVAN, RANK_SOLDIER);
	UnitGod* dios = (UnitGod*) unidad("dios", UNIT_JAPANESE_GOD, RANK_SOLDIER);
	dios->god_id = ((FirmBase*)sede)->god_id;		// lo que hace GodInfo::invoke
	dios->base_firm_recno = sede->firm_recno;
	dios->cast_power_type = 0;
	((FirmBase*)sede)->god_unit_recno = dios->sprite_recno;
	Unit* barco = unidad("barco", UNIT_GALLEON, RANK_SOLDIER, 1);

	for( int i=1 ; i<=nation_array.size() ; i++ )
		if( i!=yo && !nation_array.is_deleted(i) )
			nation_array[yo]->establish_contact(i);
	int pedidos[] = { TALK_PROPOSE_TRADE_TREATY, TALK_DEMAND_TRIBUTE }, k=0;
	for( int i=1 ; i<=nation_array.size() && k<2 ; i++ )
		if( i!=yo && !nation_array.is_deleted(i) )
		{
			talk_res.ai_send_talk_msg(yo, i, pedidos[k], k ? 500 : 0, 0, 1);
			k++;
		}
	if( getenv("EXTREMA") )
	{
		exagerar((UnitCaravan*) caravana, (UnitMarine*) barco);
		exagerar_mensajes();
	}
	nation_array.update_statistic();

	anotar("base", t->center_x, t->center_y);
	fprintf(out, "\n}\n");

	world.go_loc(t->center_x, t->center_y);
	config.frame_speed = 0;
	config.difficulty_rating = config.single_player_difficulty();
	salon_de_la_fama();
	power.win_opened = 1;		// como si se guardara desde el menú; ver 02 §7, mover el mouse al cargar
	guardar(ARCHIVO);
	if( !getenv("EXTREMA") )
		guardar_finales();
	fclose(out);
	_Exit(0);		// sin deinit: al salir, el juego reescribe HALLFAME.DAT y olvida cuál fue la última partida
}

extern "C" int __real__ZN11NationArray10new_nationEiiij(NationArray*, int, int, int, uint32_t);
extern "C" int __wrap__ZN11NationArray10new_nationEiiij(NationArray* self, int tipo, int raza, int color, uint32_t id)
{
	if( tipo != NATION_OWN )
		return __real__ZN11NationArray10new_nationEiiij(self, tipo, raza, color, id);
	yo = __real__ZN11NationArray10new_nationEiiij(self, NATION_AI, raza, color, id);
	self->player_ptr = nation_array[yo];
	self->player_recno = yo;
	info.default_viewing_nation_recno = info.viewing_nation_recno = yo;
	return yo;
}

extern "C" void __real__ZN3Sys7processEv(Sys*);
extern "C" void __wrap__ZN3Sys7processEv(Sys* self)
{
	__real__ZN3Sys7processEv(self);
	if( nation_array.player_recno!=yo || info.game_year>ANIO )
	{
		fprintf(stderr, "el reino del jugador no llegó a la fecha: probar otra semilla\n");
		_Exit(1);
	}
	if( info.game_year==ANIO && info.game_month==MES && info.game_day==DIA )
		armar();
}

extern "C" void __real__ZN6Battle3runEP13NewNationParai(Battle*, NewNationPara*, int);
extern "C" void __wrap__ZN6Battle3runEP13NewNationParai(Battle* self, NewNationPara* p, int n)
{
	out = fopen(getenv("SALIDA"), "w");
	config.default_game_setting();
	config.default_preference();
	config.change_difficulty(OPTION_EASY);
	config.explore_whole_map = 1;
	config.fog_of_war = 0;
	config.race_id = RACE_JAPANESE;
	strcpy(config.player_name, "Elena");
	game.game_mode = GAME_SINGLE_PLAYER;
	__real__ZN6Battle3runEP13NewNationParai(self, p, n);
}
