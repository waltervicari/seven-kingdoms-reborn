// Todas las órdenes del puente de Godot, dadas en el juego 2D (7k-moderno, GPL-2.0-or-later). Se enlaza con sonda.cpp y
// ordenes.cpp, que las anota; "./sk probar puente" las repite por el puente y compara cuadro por cuadro.
//
// Los guiones de sonda.cpp:
//   preparar    arma, sobre la partida avanzada, una donde se pueda dar cualquier orden, y la guarda en TODAS.SAV, con el
//               rey muerto, para que también se pueda coronar, y con un pueblo independiente por rendirse. Después, con una
//               noticia de cada tipo, los edificios parados y la gente disgustada, en AVISOS.SAV; y lo mismo sin nada
//               investigado, en NOVATA.SAV, y con todo, en SABIA.SAV. Con lo que se va a ir en dos meses, en SE_VAN.SAV. Y con los
//               pueblos ajenos disgustados, en DISGUSTO.SAV
//   prohibidas  lo mismo, más lo que hace falta para que haya de todo que no se puede: RICA.SAV, y POBRE.SAV sin plata y
//               con el rey afuera. Escribe en QUIENES cómo se llama cada cosa: "posada 72". Los pedidos están en
//               pruebas/puente/prohibidas.txt
//   todas       da cada orden varias veces, con las mismas funciones que llaman los paneles y con sus mismas condiciones
//   rutas       copia miles de rutas, con cada carga y con cada parada que puede faltar, y termina con 0 si todas quedan bien
//
// Cada orden tiene que cambiar algo que se vea en las sumas de control: si no, nadie se entera de que dejó de andar.
#include <ALL.h>
#include <algorithm>
#include <stdlib.h>
#include <string>
#include <vector>
#define private public		// los paneles son de la clase del edificio, y llaman a cosas que sólo ella puede
#define protected public
#include <OF_BASE.h>
#include <OF_CAMP.h>
#include <OF_FACT.h>
#include <OF_HARB.h>
#include <OF_INN.h>
#include <OF_MARK.h>
#include <OF_MINE.h>
#include <OF_RESE.h>
#include <OF_WAR.h>
#include <OFIRM.h>
#include <OFIRMRES.h>
#include <OGAME.h>
#include <OGFILE.h>
#include <OGODRES.h>
#include <OINFO.h>
#include <OMISC.h>
#include <ONATION.h>
#include <ONEWS.h>
#include <OPOWER.h>
#include <ORACERES.h>
#include <OREGION.h>
#include <OSPY.h>
#include <OTALKRES.h>
#include <OTECHRES.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OUNITRES.h>
#include <OU_CARA.h>
#include <OU_GOD.h>
#include <OU_MARI.h>
#include <OWORLD.h>
#undef private
#undef protected

// En sonda.cpp
bool buscar_lugar(int tipo, Town *cerca, int desde, int *x, int *y);
void en_casillero(int x, int y, int boton);
void hablar(int reino, int tema, int dato1, int dato2);

static const char AHORA = COMMAND_PLAYER;		// lo que va en remoteAction cuando la orden es de quien juega

static int     jugador() { return nation_array.player_recno; }
static Nation *yo() { return nation_array[jugador()]; }
static int     clase(Unit *u) { return unit_res[u->unit_id]->unit_class; }
static bool    persona(Unit *u) { return clase(u) == UNIT_CLASS_HUMAN && u->race_id; }

// ------------------------------------------------------------------ encontrar algo: lo primero que sirva

template <class Condicion> static Unit *unidad(Condicion sirve)
{
	for( int i = 1; i <= unit_array.size(); i++ )
		if( !unit_array.is_deleted(i) && unit_array[i]->is_visible() && unit_array[i]->hit_points > 0 && sirve(unit_array[i]) )
			return unit_array[i];
	return NULL;
}

template <class Condicion> static Unit *una_mia(Condicion sirve)
{
	return unidad([=](Unit *u) { return u->nation_recno == jugador() && sirve(u); });
}

template <class Condicion> static Firm *edificio(Condicion sirve)
{
	for( int i = 1; i <= firm_array.size(); i++ )
		if( !firm_array.is_deleted(i) && sirve(firm_array[i]) )
			return firm_array[i];
	return NULL;
}

template <class Condicion> static Firm *uno_mio(int tipo, Condicion sirve)		// terminado. tipo 0: cualquiera
{
	return edificio([=](Firm *f) { return f->nation_recno == jugador() && !f->under_construction && (!tipo || f->firm_id == tipo) && sirve(f); });
}

template <class Condicion> static Town *pueblo(Condicion sirve)
{
	for( int i = 1; i <= town_array.size(); i++ )
		if( !town_array.is_deleted(i) && sirve(town_array[i]) )
			return town_array[i];
	return NULL;
}

template <class Condicion> static Town *pueblo_mio(Condicion sirve)
{
	return pueblo([=](Town *t) { return t->nation_recno == jugador() && sirve(t); });
}

template <class Condicion> static Spy *espia(Condicion sirve)
{
	for( int i = 1; i <= spy_array.size(); i++ )
		if( !spy_array.is_deleted(i) && spy_array[i]->true_nation_recno == jugador() && sirve(spy_array[i]) )
			return spy_array[i];
	return NULL;
}

template <class Condicion> static int reino(Condicion sirve)		// que ya se conozca
{
	for( int i = 1; i <= nation_array.size(); i++ )
		if( !nation_array.is_deleted(i) && i != jugador() && yo()->get_relation(i)->has_contact && sirve(i) )
			return i;
	return 0;
}

static const auto cualquiera = [](void *) { return true; };
static const auto cualquier_reino = [](int) { return true; };
static const auto de_clase = [](int c) { return [=](Unit *u) { return clase(u) == c; }; };
static const auto quieta = [](Unit *u) { return persona(u) && !u->spy_recno && u->rank_id == RANK_SOLDIER && u->action_mode == ACTION_STOP; };
static const auto sin_oficio = [](Unit *u) { return quieta(u) && !u->skill.skill_id; };
static const auto lleva_gente = [](Unit *u) { return clase(u) == UNIT_CLASS_SHIP && unit_res[u->unit_id]->carry_unit_capacity > 0; };
static const auto comerciante = [](int c) { return [=](Unit *u) { return clase(u) == c && (c == UNIT_CLASS_CARAVAN || unit_res[u->unit_id]->carry_goods_capacity > 0); }; };

// ------------------------------------------------------------------ preparar

static bool sitio(int x0, int y0, int movil, int *x, int *y)		// el lugar libre más cercano, en la misma tierra o el mismo mar si es uno
{
	int paso = movil == UNIT_LAND ? 1 : 2;		// barcos y dioses van de a dos
	int region = world.get_loc(x0, y0)->can_move(movil) ? world.get_loc(x0, y0)->region_id : 0;
	x0 = x0/paso*paso;
	y0 = y0/paso*paso;
	for( int r = 0; r < 100; r += paso )
		for( *y = y0-r; *y <= y0+r; *y += paso )
			for( *x = x0-r; *x <= x0+r; *x += paso )
				if( MAX(abs(*x-x0), abs(*y-y0)) == r && *x >= 2 && *y >= 2 && *x < MAX_WORLD_X_LOC-3 && *y < MAX_WORLD_Y_LOC-3
					 && world.get_loc(*x, *y)->can_move(movil) && (!region || movil == UNIT_AIR || world.get_loc(*x, *y)->region_id == region) )
					return true;
	return false;
}

static Unit *poner(int tipo, int de, int x0, int y0, int oficio = 0, int rango = RANK_SOLDIER)
{
	int x, y;
	if( !sitio(x0, y0, unit_res[tipo]->mobile_type, &x, &y) )
		return NULL;
	Unit *u = unit_array[unit_array.add_unit(tipo, de, rango, 80, x, y)];
	if( persona(u) )
	{
		u->set_combat_level(50);
		u->skill.skill_id = oficio;
		u->skill.skill_level = oficio ? 60 : 0;
	}
	return u;
}

static Firm *alzar(int tipo, Town *cerca, int desde, int de = jugador())
{
	int x, y;
	if( !buscar_lugar(tipo, cerca, desde, &x, &y) )
		return NULL;
	Firm *f = firm_array[firm_array.build_firm(x, y, de, tipo)];
	f->complete_construction();
	return f;
}

static Spy *espiar(int de, int raza)
{
	Spy *e = spy_array[spy_array.add_spy()];
	e->spy_skill = 90;
	e->spy_loyalty = 100;
	e->race_id = raza;
	e->name_id = race_res[raza]->get_new_name_id();		// cada uno el suyo: en el panel se los distingue por el nombre
	e->true_nation_recno = jugador();
	e->cloaked_nation_recno = de;
	return e;
}

static FILE *quienes;

static void llamar(const char *nombre, int recno)
{
	if( recno )
		fprintf(quienes, "%s %d\n", nombre, recno);
	else
		fprintf(stderr, "preparar: falta %s\n", nombre);
}

static void llamar(const char *nombre, Unit *u) { llamar(nombre, u ? u->sprite_recno : 0); }
static void llamar(const char *nombre, Firm *f) { llamar(nombre, f ? f->firm_recno : 0); }
static void llamar(const char *nombre, Town *t) { llamar(nombre, t ? t->town_recno : 0); }
static void llamar(const char *nombre, Spy *e)  { llamar(nombre, e ? e->spy_recno : 0); }

static void armar()
{
	Town *casa = pueblo_mio([](Town *t) { return t->population > 40; });
	const int x = casa->center_x, y = casa->loc_y2+2, raza = casa->majority_race(), gente = race_res[raza]->basic_unit_id;
	const int otro = reino([](int r) { return !yo()->get_relation(r)->trade_treaty; });

	yo()->cash = 60000;

	// gente de cada clase
	for( int i = 0; i < 3; i++ )
		poner(gente, jugador(), x, y, SKILL_CONSTRUCTION);
	for( int i = 0; i < 6; i++ )
		poner(gente, jugador(), x, y);
	for( int i = 0; i < 2; i++ )
		poner(gente, jugador(), x, y, SKILL_LEADING);
	poner(gente, jugador(), x, y, SKILL_LEADING, RANK_GENERAL);

	// un fuerte más, con su general y sus soldados
	Firm *fuerte = alzar(FIRM_CAMP, casa, 5);
	fuerte->assign_overseer(poner(gente, jugador(), x, y, SKILL_LEADING, RANK_GENERAL)->sprite_recno);
	for( int i = 0; i < 3; i++ )
		fuerte->assign_worker(poner(gente, jugador(), x, y)->sprite_recno);

	// un edificio con el constructor adentro, y uno tan roto que nadie lo compra
	Firm *con_constructor = uno_mio(FIRM_FACTORY, [](Firm *f) { return !f->builder_recno; });
	con_constructor->set_builder(poner(gente, jugador(), x, y, SKILL_CONSTRUCTION)->sprite_recno);
	Firm *roto = uno_mio(FIRM_MARKET, cualquiera);
	roto->hit_points = 10;

	// dos puertos, un barco adentro de uno, y otro cargado al lado de la costa
	FirmHarbor *puerto = (FirmHarbor *) uno_mio(FIRM_HARBOR, cualquiera);
	alzar(FIRM_HARBOR, casa, 4);
	puerto->add_hosted_ship(unit_array.add_unit(UNIT_VESSEL, jugador()));
	for( int i = 0; i < 2; i++ )
		poner(UNIT_VESSEL, jugador(), puerto->center_x, puerto->center_y);
	UnitMarine *barco = NULL;
	for( int r = 1; r < 60 && (!barco || !barco->is_on_coast()); r++ )
	{
		if( barco )
			unit_array.del(barco->sprite_recno);
		barco = (UnitMarine *) poner(UNIT_CARAVEL, jugador(), puerto->center_x + r/2*(r%2 ? 1 : -1), puerto->center_y);
	}
	for( int i = 0; i < 4; i++ )
		barco->load_unit(poner(gente, jugador(), x, y)->sprite_recno);

	// la sede puede invocar, y un dios del norte, que tiene dos poderes
	FirmBase *sede = (FirmBase *) uno_mio(FIRM_BASE, cualquiera);
	sede->god_unit_recno = 0;
	sede->pray_points = MAX_PRAY_POINTS;
	UnitGod *dios = (UnitGod *) poner(UNIT_VIKING_GOD, jugador(), x, y);
	dios->god_id = GOD_VIKING;
	dios->base_firm_recno = sede->firm_recno;
	dios->hit_points = 400;

	// dos fábricas de otro: en una todos son espías del jugador, en la otra viven en sus pueblos
	auto fabrica = [=](Firm *f) { return f != con_constructor && f->worker_count > 1 && f->player_spy_count == 0; };
	Firm *de_espias = uno_mio(FIRM_FACTORY, fabrica);
	de_espias->change_nation(otro);
	for( int i = 0; i < de_espias->worker_count; i++ )
	{
		Spy *e = espiar(otro, de_espias->worker_array[i].race_id);
		e->set_place(SPY_FIRM, de_espias->firm_recno);
		de_espias->worker_array[i].spy_recno = e->spy_recno;
	}
	((FirmMarket *) alzar(FIRM_MARKET, casa, 9))->restock_type = RESTOCK_NONE;		// uno que no compra nada: una parada sin qué cargar
	Firm *de_vecinos = uno_mio(FIRM_FACTORY, fabrica);
	de_vecinos->change_nation(otro);

	// y otro espía en un pueblo ajeno, para que lo descubran
	for( int i = town_array.size(); i > 0; i-- )
		if( !town_array.is_deleted(i) && town_array[i]->nation_recno && town_array[i]->nation_recno != jugador() )
		{
			espiar(town_array[i]->nation_recno, town_array[i]->majority_race())->set_place(SPY_TOWN, i);
			break;
		}

	// un fuerte ajeno con un espía del jugador y un general a quien matar
	Firm *vigilado = edificio([](Firm *f) { return f->firm_id == FIRM_CAMP && f->nation_recno && f->nation_recno != jugador() && f->player_spy_count; });
	if( !vigilado->overseer_recno )
		vigilado->assign_overseer(poner(race_res[nation_array[vigilado->nation_recno]->race_id]->basic_unit_id, vigilado->nation_recno, vigilado->center_x, vigilado->center_y,
			SKILL_LEADING, RANK_GENERAL)->sprite_recno);

	// un pueblo más al lado, para mudarse
	int px, py;
	if( buscar_lugar(0, casa, 6, &px, &py) )
	{
		Town *t = town_array[town_array.add_town(jugador(), raza, px, py)];
		t->init_pop(raza, 12, 80, 0, 1);
		t->auto_set_layout();
	}

	// una propuesta que contestar
	talk_res.ai_send_talk_msg(jugador(), otro, TALK_PROPOSE_TRADE_TREATY, 0, 0, 1);
}

// Un pueblo independiente al lado de un fuerte del jugador, al que le falta poco para rendirse
static void por_rendirse()
{
	Town *casa = pueblo_mio([](Town *t) { return t->population > 40; });
	int raza = casa->majority_race(), x, y;
	for( int desde = 5; desde < 20; desde++ )
	{
		if( !buscar_lugar(0, casa, desde, &x, &y) )
			continue;
		Town *t = town_array[town_array.add_town(0, raza, x, y)];
		t->init_pop(raza, 12, 80, 0, 1);
		t->auto_set_layout();
		if( t->can_grant_to_non_own_town(jugador()) )
		{
			t->race_resistance_array[raza-1][jugador()-1] = 25;
			return;
		}
		town_array.del_town(t->town_recno);
	}
	fprintf(stderr, "preparar: falta un pueblo por rendirse\n");
}

static int mensaje(int para, int tema);

// Una noticia de cada tipo, y de los tres lados que puede tener una: del jugador, de otro reino y de nadie
static void noticias_de_todo()
{
	const int yo_ = jugador(), otro = reino(cualquier_reino), tercero = reino([=](int r) { return r != otro; });
	Town *mio = pueblo_mio(cualquiera), *suyo = pueblo([=](Town *t) { return t->nation_recno == otro; }), *de_nadie = pueblo([](Town *t) { return !t->nation_recno; });
	Firm *fabrica = uno_mio(FIRM_FACTORY, cualquiera), *de_armas = uno_mio(FIRM_WAR_FACTORY, cualquiera), *suya = edificio([=](Firm *f) { return f->nation_recno == otro; });
	Unit *soldado = una_mia([](Unit *u) { return quieta(u) && u->skill.skill_id; }), *de_otro = unidad([=](Unit *u) { return persona(u) && u->nation_recno == otro; }), *arma = una_mia(de_clase(UNIT_CLASS_WEAPON));
	Spy *espia_mio = espia([](Spy *e) { return e->spy_place == SPY_FIRM && !firm_array[e->spy_place_para]->own_firm(); });
	NewsArray &n = news_array;
	if( !mio || !suyo || !de_nadie || !fabrica || !suya || !soldado || !de_otro || !arma || !de_armas || !espia_mio || !tercero )
		return (void) fprintf(stderr, "preparar: falta algo para las noticias\n");
	n.town_rebel(mio->town_recno, 2);
	n.town_rebel(suyo->town_recno, 3);
	n.migrate(mio->town_recno, suyo->town_recno, RACE_NORMAN, 2);
	n.migrate(suyo->town_recno, mio->town_recno, RACE_NORMAN, 2, fabrica->firm_recno);
	n.migrate(mio->town_recno, de_nadie->town_recno, RACE_NORMAN, 2);
	n.migrate(de_nadie->town_recno, mio->town_recno, RACE_NORMAN, 2);
	n.new_nation(otro);
	n.nation_destroyed(tercero);
	n.nation_surrender(otro, yo_);
	n.nation_surrender(otro, tercero);
	n.king_die(yo_);
	n.king_die(otro);
	n.new_king(yo_, soldado->sprite_recno);
	n.new_king(otro, de_otro->sprite_recno);
	n.firm_destroyed(fabrica->firm_recno, de_otro, otro);
	n.firm_destroyed(fabrica->firm_recno, NULL, 0);
	n.firm_captured(fabrica->firm_recno, otro, 0);
	n.firm_captured(suya->firm_recno, yo_, 1);
	n.town_destroyed(mio->town_name_id, mio->center_x, mio->center_y, de_otro, otro);
	n.town_destroyed(mio->town_name_id, mio->center_x, mio->center_y, NULL, 0);
	n.town_abandoned(mio->town_recno);
	n.town_surrendered(mio->town_recno, otro);
	n.town_surrendered(suyo->town_recno, yo_);
	n.town_surrendered(de_nadie->town_recno, yo_);
	n.monster_king_killed(1, 100, 100);
	n.monster_firm_destroyed(1, 100, 100);
	n.scroll_acquired(yo_, RACE_NORMAN);
	n.scroll_acquired(otro, RACE_NORMAN);
	n.monster_gold_acquired(500);
	n.spy_killed(espia_mio->spy_recno);
	n.unit_betray(soldado->sprite_recno, otro);
	n.unit_betray(de_otro->sprite_recno, yo_);
	n.unit_assassinated(soldado->sprite_recno, 1);
	n.assassinator_caught(espia_mio->spy_recno, RANK_GENERAL);
	n.general_die(soldado->sprite_recno);
	n.raw_exhaust(1, 100, 100);
	n.tech_researched(1, 2);
	n.lightning_damage(100, 100, NEWS_LOC_UNIT, soldado->sprite_recno, 0);
	n.earthquake_damage(3, 1, 2, 2, 1);
	n.goal_deadline(1, 2);
	n.weapon_ship_worn_out(UNIT_CATAPULT, 1);
	n.firm_worn_out(fabrica->firm_recno);
	n.firm_constructed(fabrica->firm_recno);
	n.unit_trained(soldado->sprite_recno, mio->town_recno);
	n.weapon_ship_built(arma->sprite_recno, de_armas->firm_recno);
	// de diplomacia, tres: una de otro reino que espera respuesta, una que sólo avisa, y lo que contesta a algo del jugador
	talk_res.ai_send_talk_msg(yo_, tercero, TALK_GIVE_TRIBUTE, 500, 0, 1);
	int contestan = 0;
	for( int tema : { TALK_PROPOSE_FRIENDLY_TREATY, TALK_PROPOSE_TRADE_TREATY, TALK_REQUEST_CEASE_WAR } )
		for( int r = nation_array.size(); r > 0 && !contestan; r-- )
			if( !nation_array.is_deleted(r) && r != yo_ && talk_res.can_send_msg(r, yo_, tema) )
			{
				hablar(r, tema, 0, 0);
				if( int cual = mensaje(r, tema) )
				{
					talk_res.reply_talk_msg(cual, REPLY_REJECT, COMMAND_AUTO);
					contestan++;
				}
			}
	if( !contestan )
		fprintf(stderr, "preparar: nadie contesta\n");
}

// Sin a quién darle lo que tiene, y sin haber hecho nada en estos dos meses
template <class Tipo> static void llenar(Tipo *f)
{
	for( int k = 0; k < f->linked_firm_count; k++ )
		f->toggle_firm_link(k+1, 0, COMMAND_AUTO);
	f->stock_qty = f->max_stock_qty;
	f->next_output_firm_recno = 0;
	f->cur_month_production = f->last_month_production = 0;
}

// Tres pueblos con gente que se va a ir: por un fuerte ajeno, por la mala fama y por no tener trabajo
static void pueblos_disgustados()
{
	const int otro = reino(cualquier_reino), raza = yo()->race_id;
	auto otra = [=](int n) { return (raza+n-1) % MAX_RACE + 1; };
	Town *t = pueblo_mio([](Town *t) { return t->population > 25; });
	t->init_pop(otra(1), 2, 80, 1);
	t->init_pop(otra(1), 2, 80, 0);
	t->init_pop(otra(2), 1, 80, 0);
	Town *chico = pueblo_mio([=](Town *c) { return c != t && c->population < 25; });
	for( Town *este : { t, chico } )
		for( int k = 0; k < este->linked_firm_count; k++ )
			if( firm_array[este->linked_firm_array[k]]->firm_id == FIRM_CAMP && firm_array[este->linked_firm_array[k]]->overseer_recno )
				firm_array[este->linked_firm_array[k]]->assign_overseer(0);		// sin uno propio que los sostenga
	Firm *fuerte = alzar(FIRM_CAMP, chico, 5, otro);
	Unit *jefe = poner(race_res[raza]->basic_unit_id, otro, fuerte->loc_x1, fuerte->loc_y1, SKILL_LEADING, RANK_GENERAL);
	jefe->skill.skill_level = 100;
	fuerte->assign_overseer(jefe->sprite_recno);
	for( int k = 0; k < fuerte->linked_town_count; k++ )
		fuerte->toggle_town_link(k+1, 1, COMMAND_AUTO);
	for( Town *este : { t, chico } )
	{
		este->update_camp_link();
		este->update_target_loyalty();
	}
}

// Un edificio parado de cada manera: la torre sin nada para investigar, la sede sin quien mande, la posada sin nadie, y la mina y la fábrica llenas y sin a
// quién darle; otra que acaba de gastar la materia prima, y nadie le trae; y un mercado vacío, que no repone de la fábrica que tiene al lado. Una fábrica tomada, con gente que vive en el reino que la perdió. Y los generales y los pueblos, disgustados: con el reino mal visto, y la
// mitad de los generales con méritos que nadie premió
static void parar_todo()
{
	yo()->reputation = -100;
	pueblos_disgustados();
	llenar((FirmFactory *) uno_mio(FIRM_FACTORY, [](Firm *f) { return f->worker_count && !f->player_spy_count; }));
	if( Firm *ajena = edificio([](Firm *f) {
			return f->firm_id == FIRM_FACTORY && f->nation_recno && f->nation_recno != jugador() && !f->under_construction && f->worker_count && !f->player_spy_count
				&& town_array[f->worker_array[0].town_recno]->nation_recno == f->nation_recno; }) )
		ajena->change_nation(jugador());
	else
		fprintf(stderr, "preparar: no hay una fábrica para tomar\n");
	FirmFactory *gastada = (FirmFactory *) uno_mio(FIRM_FACTORY, [](Firm *f) { return f->worker_count && ((FirmFactory *) f)->stock_qty < ((FirmFactory *) f)->max_stock_qty/2; });
	for( int k = 0; k < gastada->linked_firm_count; k++ )
		gastada->toggle_firm_link(k+1, 0, COMMAND_AUTO);
	gastada->raw_stock_qty = 0;
	gastada->cur_month_production = 50;
	FirmMarket *vacio = (FirmMarket *) uno_mio(FIRM_MARKET, [](Firm *f) {
		for( int k = 0; k < f->linked_firm_count; k++ )
			if( f->linked_firm_enable_array[k] == LINK_EE && firm_array[f->linked_firm_array[k]]->firm_id == FIRM_FACTORY && ((FirmFactory *) firm_array[f->linked_firm_array[k]])->stock_qty > 0 )
				return true;
		return false; });
	vacio->restock_type = RESTOCK_NONE;
	for( MarketGoods &g : vacio->market_goods_array )
		g.stock_qty = 0;
	for( int i = 1; i <= unit_array.size(); i++ )
		if( !unit_array.is_deleted(i) && unit_array[i]->nation_recno == jugador() && unit_array[i]->rank_id == RANK_GENERAL && i%2 )
			unit_array[i]->nation_contribution = unit_array[i]->total_reward*2 + 300;
	for( int i = 1; i <= firm_array.size(); i++ )
	{
		Firm *f = firm_array.is_deleted(i) ? NULL : firm_array[i];
		if( !f || !f->own_firm() || f->under_construction )
			continue;
		if( f->firm_id == FIRM_RESEARCH )
			((FirmResearch *) f)->terminate_research();
		if( f->firm_id == FIRM_BASE )
		{
			((FirmBase *) f)->pray_points = 0;
			f->assign_overseer(0);
		}
		if( f->firm_id == FIRM_INN )
			((FirmInn *) f)->inn_unit_count = 0;
		if( f->firm_id == FIRM_MINE )
		{
			FirmMine *m = (FirmMine *) f;
			m->reserve_qty = m->reserve_qty > 0 ? m->reserve_qty : 1000;
			llenar(m);
		}
	}
}

// Un rey nuevo, de esa raza y con ese liderazgo; el reino, bien visto; y todos con la lealtad en 100, que de ahí sólo puede bajar. En dos fuertes, un general
// que no sabe mandar si el rey sabe, y al revés; uno, de otra raza
static void otro_rey(int raza, int liderazgo)
{
	Town *casa = pueblo_mio(cualquiera);
	auto alguien = [=](int suya, int sabe) {
		Unit *u = poner(race_res[suya]->basic_unit_id, jugador(), casa->center_x, casa->center_y, SKILL_LEADING);
		u->skill.skill_level = sabe;
		return u;
	};
	if( yo()->king_unit_recno )
		unit_array[yo()->king_unit_recno]->set_rank(RANK_GENERAL);
	yo()->succeed_king(alguien(raza, liderazgo)->sprite_recno);
	yo()->reputation = 0;
	int cual = 0;
	for( int i = 1; i <= firm_array.size() && cual < 2; i++ )
		if( !firm_array.is_deleted(i) && firm_array[i]->own_firm() && firm_array[i]->firm_id == FIRM_CAMP && firm_array[i]->worker_count )
		{
			Unit *u = alguien(cual++ ? raza : raza % MAX_RACE + 1, 100 - liderazgo);
			u->set_rank(RANK_GENERAL);
			firm_array[i]->assign_overseer(u->sprite_recno);
		}
	for( int i = 1; i <= unit_array.size(); i++ )
		if( !unit_array.is_deleted(i) && unit_array[i]->nation_recno == jugador() )
		{
			unit_array[i]->nation_contribution = 0;
			unit_array[i]->loyalty = 100;
		}
	for( int i = 1; i <= firm_array.size(); i++ )
		for( int k = 0; !firm_array.is_deleted(i) && firm_array[i]->own_firm() && k < firm_array[i]->worker_count; k++ )
			firm_array[i]->worker_array[k].worker_loyalty = 100;
	for( int i = 1; i <= town_array.size(); i++ )
		for( int r = 0; !town_array.is_deleted(i) && town_array[i]->nation_recno == jugador() && r < MAX_RACE; r++ )
			town_array[i]->race_loyalty_array[r] = town_array[i]->race_pop_array[r] ? 100 : 0;
}

// Todo investigado, o nada
static void saber(bool todo)
{
	for( int i = 1; i <= tech_res.tech_count; i++ )
		tech_res[i]->set_nation_tech_level(jugador(), todo ? tech_res[i]->max_tech_level : 0);
}


// De cada clase de edificio del jugador, uno se derrumba el primer día, cada uno en un cuadro distinto (FirmArray::process), y de las que se pueden tomar,
// otro tiene adentro sólo espías de un reino, que se queda con él (Firm::think_capture, Spy::think_firm_spy). Un pueblo descontento, sin un fuerte propio y
// con uno ajeno al lado, se pasa a ese reino (Town::think_surrender). Y a un constructor lo están atacando
static void los_que_se_van()
{
	Town *casa = pueblo_mio([](Town *t) { return t->population > 40; });
	const int raza = casa->majority_race(), gente = race_res[raza]->basic_unit_id;
	const int otro = reino([](int r) { return !yo()->get_relation(r)->trade_treaty; });
	tech_res[1]->set_nation_tech_level(jugador(), 0);		// que quede algo para investigar

	std::vector<Firm *> tomados;
	auto suyo = [=](int de) { Spy *e = espiar(jugador(), de); e->true_nation_recno = otro; return e; };
	auto una_sede = [=] {
		int x, y;
		buscar_lugar(FIRM_BASE, casa, 5, &x, &y);
		Firm *f = firm_array[firm_array.build_firm(x, y, jugador(), FIRM_BASE, race_res[raza]->code)];
		f->complete_construction();
		return f;
	};
	auto espia_vestido = [=](Firm *f, int oficio, int rango) {
		Unit *u = poner(gente, jugador(), f->center_x, f->center_y, oficio, rango);
		Spy *e = suyo(raza);
		u->spy_recno = e->spy_recno;
		e->set_place(SPY_MOBILE, u->sprite_recno);
		return u->sprite_recno;
	};
	for( int tipo : { FIRM_FACTORY, FIRM_MINE, FIRM_RESEARCH, FIRM_WAR_FACTORY } )
	{
		Firm *f = uno_mio(tipo, [](Firm *f) { return f->worker_count && !f->player_spy_count; });
		if( !f )
		{
			f = uno_mio(tipo, cualquiera);
			while( f->worker_count < MAX_WORKER )		// si queda lugar, entran campesinos
				f->assign_worker(espia_vestido(f, SKILL_MFT, RANK_SOLDIER));
		}
		for( int i = 0; i < f->worker_count; i++ )
		{
			if( f->worker_array[i].spy_recno )		// los que entraron, y alguno que ya vivía en ese pueblo
			{
				spy_array[f->worker_array[i].spy_recno]->true_nation_recno = otro;
				continue;
			}
			Spy *e = suyo(f->worker_array[i].race_id);
			e->set_place(SPY_FIRM, f->firm_recno);
			f->worker_array[i].spy_recno = e->spy_recno;
		}
		tomados.push_back(f);
	}
	for( Firm *f : { alzar(FIRM_CAMP, casa, 5), una_sede() } )
	{
		f->assign_overseer(espia_vestido(f, SKILL_LEADING, RANK_GENERAL));
		tomados.push_back(f);
	}

	int usado[10] = {};		// 1, por uno que toman; 2, por uno que se derrumba
	for( Firm *f : tomados )
		usado[f->firm_recno % 10] = 1;
	for( int tipo : { FIRM_BASE, FIRM_FACTORY, FIRM_INN, FIRM_MARKET, FIRM_CAMP, FIRM_MINE, FIRM_RESEARCH, FIRM_WAR_FACTORY, FIRM_HARBOR } )
	{
		int peor = 0;
		auto sirve = [&](Firm *f) {		// con un constructor adentro, lo arregla antes
			return usado[f->firm_recno % 10] <= peor && !f->builder_recno && std::find(tomados.begin(), tomados.end(), f) == tomados.end() && f->hit_points > 0; };
		Firm *f = uno_mio(tipo, sirve);
		for( int i = 0; i < 8 && !f; i++ )
		{
			tipo == FIRM_BASE ? una_sede() : alzar(tipo, casa, 4);
			peor = i > 4;
			f = uno_mio(tipo, sirve);
		}
		if( !f )
		{
			fprintf(stderr, "preparar: no hay un edificio %d para derrumbar\n", tipo);
			continue;
		}
		usado[f->firm_recno % 10] = 2;
		f->hit_points = 0;
	}

	// uno de tres personas, tan cerca de otro que se puedan mudar todas
	Town *chico = NULL;
	for( int i = town_array.size(); i > 0 && !chico; i-- )
		for( int k = 0; k < 26*26 && !chico; k++ )
		{
			if( town_array.is_deleted(i) || town_array[i]->nation_recno != jugador() )
				break;
			Town *t = town_array[i];
			int x = t->loc_x1-11 + k%26, y = t->loc_y1-11 + k/26;
			if( x < 2 || y < 2 || x > MAX_WORLD_X_LOC-6 || y > MAX_WORLD_Y_LOC-6 || !world.can_build_town(x, y) || world.get_loc(x, y)->region_id != t->region_id )
				continue;
			chico = town_array[town_array.add_town(jugador(), raza, x, y)];
			chico->init_pop(raza, 3, 80, 0, 1);
			chico->auto_set_layout();
			if( chico->town_network_recno != t->town_network_recno )
			{
				town_array.del_town(chico->town_recno);
				chico = NULL;
			}
		}
	if( !chico )
		fprintf(stderr, "preparar: no hay lugar para un pueblo chico\n");

	Town *t = pueblo_mio([](Town *t) { return t->has_linked_enemy_camp && t->population < 40; });
	for( int k = 0; k < t->linked_firm_count; k++ )
		if( firm_array[t->linked_firm_array[k]]->firm_id == FIRM_CAMP && firm_array[t->linked_firm_array[k]]->own_firm() && firm_array[t->linked_firm_array[k]]->overseer_recno )
			firm_array[t->linked_firm_array[k]]->assign_overseer(0);
	t->update_camp_link();
	for( int r = 0; r < MAX_RACE; r++ )
		t->race_loyalty_array[r] = t->race_pop_array[r] ? SURRENDER_LOYALTY : 0;
	t->last_rebel_date = info.game_date;		// si no, se rebela antes

	Unit *obrero = poner(gente, jugador(), casa->center_x, casa->loc_y2+2, SKILL_CONSTRUCTION);
	obrero->hit_points = 20;
	for( int i = 0; i < 2; i++ )
	{
		Unit *u = poner(race_res[nation_array[otro]->race_id]->basic_unit_id, otro, obrero->next_x_loc(), obrero->next_y_loc());
		nation_array[otro]->set_relation_should_attack(jugador(), 1, COMMAND_AUTO);
		u->attack_unit(obrero->sprite_recno);
	}
}

// Toda la gente de los otros reinos, disgustada. A tres de sus pueblos se les van los generales, y a dos se les pone un fuerte del jugador al lado: el
// general de uno no los convence, y el del otro sí, y ese pueblo se entrega apenas se une el enlace (Town::think_surrender)
static void disgustar_a_los_demas()
{
	int van = 0;
	yo()->reputation = 0;
	for( int i = 1; i <= town_array.size(); i++ )
	{
		if( town_array.is_deleted(i) || !town_array[i]->nation_recno || town_array[i]->nation_recno == jugador() )
			continue;
		Town *t = town_array[i];
		for( int r = 0; r < MAX_RACE; r++ )
			t->race_loyalty_array[r] = t->race_pop_array[r] ? 10 : 0;
		t->last_rebel_date = info.game_date;		// si no, se rebela antes
		Firm *f = van < 2 ? alzar(FIRM_CAMP, t, 4) : NULL;
		if( van > 2 || (van < 2 && !f) )
			continue;
		if( f )
		{
			Unit *general = poner(race_res[yo()->race_id]->basic_unit_id, jugador(), f->center_x, f->center_y, SKILL_LEADING, RANK_GENERAL);
			general->skill.skill_level = van ? 100 : 5;
			f->assign_overseer(general->sprite_recno);
			for( int r = 0; r < MAX_RACE && van; r++ )		// en 0 lo piensa todos los días: en cuatro, su reino le manda otro general
				t->race_loyalty_array[r] = 0;
		}
		for( int k = 0; k < t->linked_firm_count; k++ )
		{
			Firm *suyo = firm_array[t->linked_firm_array[k]];
			if( suyo->firm_id == FIRM_CAMP && suyo != f && suyo->overseer_recno )
				suyo->assign_overseer(0);
		}
		t->update_camp_link();
		for( int k = 0; f && !van && k < f->linked_town_count; k++ )		// al otro el enlace le queda cortado, como nace si el pueblo tenía un fuerte de los suyos
			if( f->linked_town_array[k] == t->town_recno )
				f->toggle_town_link(k+1, 1, COMMAND_AUTO);
		van++;
	}
	if( van < 3 )
		fprintf(stderr, "preparar: no hay tres pueblos ajenos\n");
}

static void guardar(const char *archivo)
{
	if( !game_file.save_game(archivo) )
		fprintf(stderr, "preparar: %s: %s\n", archivo, game_file.status_str());
}

extern "C" void preparar(int vuelta)
{
	if( vuelta == 3 )
		armar();
	if( vuelta == 12 )		// ya entró cada cosa en su lugar
	{
		Unit *rey = unit_array[yo()->king_unit_recno];
		if( rey->unit_mode == UNIT_MODE_OVERSEE )
			firm_array[rey->unit_mode_para]->kill_overseer();
		else
			rey->hit_points = 0;
	}
	if( vuelta > 12 && !yo()->king_unit_recno )
	{
		por_rendirse();
		guardar("TODAS.SAV");
		noticias_de_todo();
		parar_todo();
		guardar("AVISOS.SAV");
		const int la_de_antes = yo()->race_id;
		saber(0);
		otro_rey(yo()->race_id % MAX_RACE + 1, 100);
		guardar("NOVATA.SAV");
		saber(1);
		otro_rey(la_de_antes, 0);
		guardar("SABIA.SAV");
		los_que_se_van();
		guardar("SE_VAN.SAV");
		disgustar_a_los_demas();
		guardar("DISGUSTO.SAV");
		_Exit(0);
	}
}

// ------------------------------------------------------------------ prohibidas

static Town *poblar(int de, Town *cerca, int desde, int lealtad, int x = -1, int y = -1)
{
	int raza = cerca->majority_race();
	if( x < 0 && !buscar_lugar(0, cerca, desde, &x, &y) )
		return NULL;
	Town *t = town_array[town_array.add_town(de, raza, x, y)];
	t->init_pop(raza, 12, lealtad, 0, 1);
	t->auto_set_layout();
	return t;
}

static void llamar_lugar(const char *nombre, int x, int y) { fprintf(quienes, "%s %d %d\n", nombre, x, y); }

static int mensaje(int para, int tema)		// uno de hoy
{
	for( int i = talk_res.talk_msg_count(); i > 0; i-- )
		if( !talk_res.is_talk_msg_deleted(i) && talk_res.get_talk_msg(i)->to_nation_recno == para && talk_res.get_talk_msg(i)->talk_id == tema
			 && talk_res.get_talk_msg(i)->date == info.game_date )
			return i;
	return 0;
}

static bool otra_tierra(int i, int x, int y)		// si en el casillero i se puede estar, y de ahí no se llega a (x, y)
{
	Location *l = world.get_loc(i%MAX_WORLD_X_LOC, i/MAX_WORLD_X_LOC);
	return l->can_move(UNIT_LAND) && l->region_id != world.get_loc(x, y)->region_id && region_array[l->region_id]->region_size > 4;
}

static void armar_prohibidas()
{
	Town *casa = pueblo_mio([](Town *t) { return t->population > 40; });
	const int x = casa->center_x, y = casa->loc_y2+2, raza = casa->majority_race(), gente = race_res[raza]->basic_unit_id;
	const int paz = reino([](int r) { return yo()->get_relation(r)->trade_treaty; }), guerra = reino([](int r) { return !yo()->get_relation(r)->trade_treaty; });
	const int desconocido = reino([=](int r) { return r != paz && r != guerra; });

	yo()->set_relation_should_attack(paz, 0, COMMAND_AUTO);
	yo()->set_relation_should_attack(guerra, 1, COMMAND_AUTO);
	yo()->get_relation(desconocido)->has_contact = 0;
	llamar("reino", jugador());
	llamar("reino_en_paz", paz);
	llamar("reino_en_guerra", guerra);
	llamar("reino_desconocido", desconocido);

	// gente
	llamar("soldado", una_mia(sin_oficio));
	llamar("constructor", una_mia([](Unit *u) { return quieta(u) && u->skill.skill_id == SKILL_CONSTRUCTION; }));
	llamar("general", una_mia([](Unit *u) { return u->rank_id == RANK_GENERAL; }));
	UnitMarine *barco = (UnitMarine *) una_mia([](Unit *u) { return lleva_gente(u) && ((UnitMarine *) u)->unit_count; });
	llamar("soldado_a_bordo", barco->unit_recno_array[0]);
	llamar("barco", barco);
	llamar("barco_de_gente", poner(UNIT_TRANSPORT, jugador(), barco->next_x_loc(), barco->next_y_loc()));
	llamar("barco_de_carga", una_mia([](Unit *u) { return u->unit_id == UNIT_VESSEL; }));
	llamar("caravana", una_mia([](Unit *u) { return clase(u) == UNIT_CLASS_CARAVAN && ((UnitCaravan *) u)->stop_defined_num == 2; }));
	llamar("caravana_nueva", poner(UNIT_CARAVAN, jugador(), x, y));
	UnitCaravan *sin_mercado = (UnitCaravan *) poner(UNIT_CARAVAN, jugador(), x, y);
	Firm *sigue = alzar(FIRM_MARKET, casa, 4), *vendido = alzar(FIRM_MARKET, casa, 4);
	sin_mercado->set_stop(1, sigue->loc_x1, sigue->loc_y1, COMMAND_AUTO);
	sin_mercado->set_stop(2, vendido->loc_x1, vendido->loc_y1, COMMAND_AUTO);
	vendido->sell_firm(COMMAND_AUTO);
	llamar("caravana_sin_mercado", sin_mercado);
	llamar("carreta", poner(UNIT_EXPLOSIVE_CART, jugador(), x, y));
	llamar("dios", una_mia([](Unit *u) { return clase(u) == UNIT_CLASS_GOD && ((UnitGod *) u)->god_id == GOD_VIKING; }));
	UnitGod *dragon = (UnitGod *) poner(UNIT_DRAGON, jugador(), x, y), *cansado = (UnitGod *) poner(UNIT_VIKING_GOD, jugador(), x, y);
	dragon->god_id = GOD_NORMAN;
	dragon->hit_points = 400;
	cansado->god_id = GOD_VIKING;
	cansado->hit_points = 20;
	dragon->base_firm_recno = cansado->base_firm_recno = uno_mio(FIRM_BASE, cualquiera)->firm_recno;
	llamar("dios_sin_poderes", dragon);
	llamar("dios_cansado", cansado);

	// lo ajeno
	Firm *fuerte_ajeno = edificio([](Firm *f) { return f->firm_id == FIRM_CAMP && f->player_spy_count && f->nation_recno != jugador() && f->overseer_recno; });
	llamar("fuerte_ajeno", fuerte_ajeno);
	llamar("soldado_ajeno", poner(gente, guerra, fuerte_ajeno->center_x, fuerte_ajeno->center_y));
	llamar("soldado_en_paz", poner(gente, paz, fuerte_ajeno->center_x, fuerte_ajeno->center_y));
	llamar("barco_ajeno", poner(UNIT_CARAVEL, guerra, barco->next_x_loc(), barco->next_y_loc()));
	llamar("edificio_en_paz", edificio([=](Firm *f) { return f->nation_recno == paz; }));
	llamar("cueva", edificio([](Firm *f) { return !f->nation_recno; }));
	llamar("pueblo_ajeno", pueblo([=](Town *t) { return t->nation_recno == guerra; }));
	llamar("pueblo_en_paz", pueblo([=](Town *t) { return t->nation_recno == paz; }));

	// espías: uno suelto y solo, otro entre soldados ajenos, y los que están adentro de algo
	Unit *solo = unidad([](Unit *u) { return u->is_own_spy() && u->can_spy_change_nation(); });
	llamar("espia_suelto", solo);
	fprintf(quienes, "color_del_espia %d\n", solo->nation_recno);
	Unit *rodeado = poner(gente, jugador(), fuerte_ajeno->center_x, fuerte_ajeno->center_y);
	rodeado->spy_recno = spy_array.add_spy(rodeado->sprite_recno, 50);
	llamar("espia_rodeado", rodeado);
	llamar("espia_en_fuerte", espia([=](Spy *e) { return e->spy_place == SPY_FIRM && e->spy_place_para == fuerte_ajeno->firm_recno; }));
	for( int i = 0; i < fuerte_ajeno->worker_count; i++ )
		if( fuerte_ajeno->worker_array[i].spy_recno && spy_array[fuerte_ajeno->worker_array[i].spy_recno]->true_nation_recno == jugador() )
			llamar("el_espia_mismo", i+1);
	llamar("espia_en_fabrica", espia([](Spy *e) { return e->spy_place == SPY_FIRM && firm_array[e->spy_place_para]->firm_id == FIRM_FACTORY && firm_array[e->spy_place_para]->nation_recno != jugador(); }));
	llamar("espia_en_pueblo_ajeno", espia([](Spy *e) { return e->spy_place == SPY_TOWN && town_array[e->spy_place_para]->nation_recno != jugador(); }));
	llamar("espia_en_casa", espia([](Spy *e) { return e->spy_place == SPY_FIRM && firm_array[e->spy_place_para]->nation_recno == jugador(); }));
	Spy *del_otro = espiar(jugador(), raza);
	del_otro->true_nation_recno = guerra;
	del_otro->set_place(SPY_TOWN, casa->town_recno);
	llamar("espia_ajeno", del_otro);

	// edificios. Los de más, vacíos
	llamar("sede", uno_mio(FIRM_BASE, cualquiera));
	for( const char *cual : { "sede_vacia", "sede_con_dios" } )
	{
		int sx, sy;
		if( !buscar_lugar(FIRM_BASE, casa, 5, &sx, &sy) )
			continue;
		FirmBase *otra = (FirmBase *) firm_array[firm_array.build_firm(sx, sy, jugador(), FIRM_BASE, race_res[raza]->code)];
		otra->complete_construction();
		otra->pray_points = MAX_PRAY_POINTS;
		if( !strcmp(cual, "sede_con_dios") )
			otra->god_unit_recno = dragon->sprite_recno;
		llamar(cual, otra);
	}
	llamar("fuerte", uno_mio(FIRM_CAMP, [](Firm *f) { return f->overseer_recno && f->overseer_recno != yo()->king_unit_recno && f->worker_count > 0 && f->worker_count < MAX_WORKER; }));
	llamar("fuerte_vacio", alzar(FIRM_CAMP, casa, 5));
	llamar("fuerte_lleno", uno_mio(FIRM_CAMP, [](Firm *f) { return f->worker_count == MAX_WORKER; }));
	llamar("mina", uno_mio(FIRM_MINE, cualquiera));
	Firm *fabrica = uno_mio(FIRM_FACTORY, [=](Firm *f) { return f->worker_count > 1 && !f->builder_recno && f->linked_town_count && town_array[f->linked_town_array[0]] == casa
		&& f->worker_array[0].town_recno == casa->town_recno && f->linked_firm_count && f->can_toggle_firm_link(f->linked_firm_array[0]); });
	llamar("fabrica", fabrica);
	fprintf(quienes, "su_producto %d\n", ((FirmFactory *) fabrica)->product_raw_id);
	llamar("socio", fabrica->linked_firm_array[0]);
	fprintf(quienes, "asi_esta %d\nal_reves %d\n", (fabrica->linked_firm_enable_array[0] & LINK_ED) != 0, (fabrica->linked_firm_enable_array[0] & LINK_ED) == 0);
	llamar("con_constructor", uno_mio(0, [](Firm *f) { return f->builder_recno; }));
	llamar("mercado", uno_mio(FIRM_MARKET, [](Firm *f) { return f->can_sell(); }));
	llamar("mercado_vacio", alzar(FIRM_MARKET, casa, 5));
	llamar("roto", uno_mio(0, [](Firm *f) { return !f->can_sell(); }));
	llamar("posada", uno_mio(FIRM_INN, [](Firm *f) { return ((FirmInn *) f)->inn_unit_count > 0; }));
	llamar("torre", uno_mio(FIRM_RESEARCH, cualquiera));
	Firm *taller = uno_mio(FIRM_WAR_FACTORY, cualquiera), *puerto = uno_mio(FIRM_HARBOR, [](Firm *f) { return ((FirmHarbor *) f)->ship_count > 0; });
	int arma = 0;
	for( int i = 1; i <= MAX_UNIT_TYPE; i++ )
		if( unit_res[i]->unit_class == UNIT_CLASS_WEAPON && unit_res[i]->get_nation_tech_level(jugador()) > 0 )
			arma = i;
	llamar("taller", taller);
	llamar("arma", arma);
	((FirmWar *) taller)->build_queue_count = 0;
	((FirmWar *) taller)->build_unit_id = 0;
	Firm *taller_lleno = uno_mio(FIRM_WAR_FACTORY, [=](Firm *f) { return f != taller; });
	((FirmWar *) taller_lleno)->add_queue(arma, MAX_BUILD_QUEUE);
	llamar("taller_lleno", taller_lleno);
	llamar("puerto", puerto);
	llamar("barco_en_puerto", ((FirmHarbor *) puerto)->ship_recno_array[0]);
	int lejana = arma == UNIT_CATAPULT ? UNIT_BALLISTA : UNIT_CATAPULT;		// ésta no la sabe
	unit_res[lejana]->nation_tech_level_array[jugador()-1] = 0;
	llamar("arma_lejana", lejana);
	llamar("obra", edificio([](Firm *f) { return f->nation_recno == jugador() && f->under_construction; }));

	// pueblos: uno lleno, uno descontento, y uno lejos de los fuertes propios y al lado de uno ajeno
	while( casa->population < MAX_TOWN_POPULATION )
		casa->inc_pop(raza, 0, 80);
	Town *vecino = pueblo_mio([=](Town *t) { return t != casa && t->town_network_recno && t->town_network_recno == casa->town_network_recno; });
	llamar("pueblo", vecino);
	llamar("pueblo_lleno", casa);
	fprintf(quienes, "raza %d\notra_raza %d\n", raza, raza % MAX_RACE + 1);
	Town *descontento = poblar(jugador(), casa, 6, 8), *aislado = poblar(jugador(), casa, 26, 80);
	llamar("descontento", descontento);
	Firm *su_fuerte = alzar(FIRM_CAMP, descontento, 3);
	su_fuerte->assign_overseer(poner(gente, jugador(), x, y, SKILL_LEADING, RANK_GENERAL)->sprite_recno);
	descontento->update_camp_link();
	llamar("fuerte_del_descontento", su_fuerte);
	int fx, fy;
	buscar_lugar(FIRM_CAMP, aislado, 4, &fx, &fy);
	Firm *cerco = firm_array[firm_array.build_firm(fx, fy, guerra, FIRM_CAMP)];
	cerco->complete_construction();
	auto infiltrado = [=](int rango) {		// uno del otro reino, que en verdad es del jugador
		Unit *u = poner(gente, guerra, aislado->center_x, aislado->loc_y2+2, SKILL_LEADING, rango);
		u->spy_recno = spy_array.add_spy(u->sprite_recno, 60);
		spy_array[u->spy_recno]->true_nation_recno = jugador();
		return u;
	};
	Unit *jefe_espia = infiltrado(RANK_GENERAL), *soldado_espia = infiltrado(RANK_SOLDIER);
	llamar("espia_que_es_jefe", jefe_espia->spy_recno);
	llamar("espia_sin_jefe", soldado_espia->spy_recno);
	cerco->assign_overseer(jefe_espia->sprite_recno);
	llamar("fuerte_con_jefe_espia", cerco);
	buscar_lugar(FIRM_CAMP, aislado, 4, &fx, &fy);
	Firm *sin_jefe = firm_array[firm_array.build_firm(fx, fy, guerra, FIRM_CAMP)];
	sin_jefe->complete_construction();
	sin_jefe->assign_worker(soldado_espia->sprite_recno);
	buscar_lugar(FIRM_INN, aislado, 4, &fx, &fy);
	Firm *posada_ajena = firm_array[firm_array.build_firm(fx, fy, guerra, FIRM_INN)];
	posada_ajena->complete_construction();
	posada_ajena->set_builder(poner(gente, guerra, aislado->center_x, aislado->loc_y2+2, SKILL_CONSTRUCTION)->sprite_recno);
	llamar("posada_ajena", posada_ajena);
	llamar("aislado", aislado);
	aislado->update_camp_link();
	buscar_lugar(FIRM_INN, aislado, 4, &fx, &fy);
	llamar("obra_ajena", firm_array.build_firm(fx, fy, guerra, FIRM_INN, NULL, poner(gente, guerra, aislado->center_x, aislado->loc_y2+2, SKILL_CONSTRUCTION)->sprite_recno));
	buscar_lugar(FIRM_HARBOR, casa, 4, &fx, &fy);
	llamar("puerto_en_obra", firm_array.build_firm(fx, fy, jugador(), FIRM_HARBOR, NULL, poner(gente, jugador(), x, y, SKILL_CONSTRUCTION)->sprite_recno));
	llamar("fabrica_vacia", alzar(FIRM_FACTORY, casa, 5));
	Town *vecino_ajeno = NULL;
	for( int i = 0; i < 400 && !vecino_ajeno; i++ )
		if( world.can_build_town(fabrica->center_x-10+i%20, fabrica->center_y-10+i/20) )
			vecino_ajeno = poblar(guerra, casa, 0, 80, fabrica->center_x-10+i%20, fabrica->center_y-10+i/20);
	llamar("vecino_ajeno", vecino_ajeno);
	int cual = 0;
	Firm *mezclada = uno_mio(0, [&](Firm *f) {		// alguien que no vive en el pueblo lleno, aunque esté enlazado
		for( int l = 0; l < f->linked_town_count; l++ )
			for( cual = 1; f->linked_town_array[l] == casa->town_recno && firm_res[f->firm_id]->live_in_town && f->can_toggle_town_link() && cual <= f->worker_count; cual++ )
				if( f->worker_array[cual-1].town_recno == vecino->town_recno && f->worker_array[cual-1].is_nation(f->firm_recno, jugador()) )
					return true;
		return false;
	});
	if( mezclada )
		fprintf(quienes, "uno_de_otro_pueblo %d %d\n", mezclada->firm_recno, cual);
	else
		fprintf(stderr, "preparar: falta uno_de_otro_pueblo\n");
	Firm *con_empleado_ajeno = uno_mio(FIRM_FACTORY, [=](Firm *f) { return f != fabrica && f->worker_count > 0 && !f->builder_recno; });
	con_empleado_ajeno->worker_array[0].town_recno = pueblo([=](Town *t) { return t->nation_recno == guerra; })->town_recno;
	llamar("con_empleado_ajeno", con_empleado_ajeno);
	Town *con_cola = pueblo_mio([=](Town *t) { return t != casa && t->can_train(raza); });
	if( con_cola )
		con_cola->add_queue(SKILL_CONSTRUCTION, raza, MAX_TRAIN_QUEUE);
	llamar("pueblo_con_cola", con_cola);


	// lugares: uno que sirve, y otro que también serviría si se lo hubiera explorado
	int lx, ly;
	llamar_lugar("lugar_tomado", casa->loc_x1, casa->loc_y1);
	buscar_lugar(0, casa, 4, &lx, &ly);
	llamar_lugar("lugar", lx, ly);
	buscar_lugar(0, casa, 20, &lx, &ly);
	llamar_lugar("tapado", lx, ly);
	for( int i = 0; i < STD_TOWN_LOC_WIDTH*STD_TOWN_LOC_HEIGHT; i++ )
		world.get_loc(lx+i%STD_TOWN_LOC_WIDTH, ly+i/STD_TOWN_LOC_WIDTH)->explored_off();

	// y los que quedaron en otra tierra
	for( int i = 0; i < MAX_WORLD_X_LOC*MAX_WORLD_Y_LOC; i++ )
	{
		if( otra_tierra(i, x, y) )
		{
			llamar("constructor_perdido", poner(gente, jugador(), i%MAX_WORLD_X_LOC, i/MAX_WORLD_X_LOC, SKILL_CONSTRUCTION));
			llamar("caravana_perdida", poner(UNIT_CARAVAN, jugador(), i%MAX_WORLD_X_LOC, i/MAX_WORLD_X_LOC));
			break;
		}
	}

	firm_res[FIRM_RESEARCH]->set_nation_tech_level(jugador(), 0);		// ésta todavía no la sabe hacer

	int sabe = 0, no_sabe = 0;
	for( int i = tech_res.tech_count; i > 0; i-- )
		tech_res[i]->can_research(jugador()) ? sabe = i : tech_res[i]->get_nation_tech_level(jugador()) >= tech_res[i]->max_tech_level ? 0 : no_sabe = i;
	llamar("tecnologia", sabe);
	llamar("tecnologia_lejana", no_sabe);
	int sabida = sabe == 1 ? 2 : 1;
	tech_res[sabida]->set_nation_tech_level(jugador(), tech_res[sabida]->max_tech_level);
	llamar("tecnologia_sabida", sabida);

	// mensajes: uno que pide plata, uno que pide lo que no se sabe hacer, uno que ya se contestó, y tres para el mismo reino, que ya no admite más
	talk_res.ai_send_talk_msg(jugador(), guerra, TALK_DEMAND_TRIBUTE, 500, 0, 1);
	llamar("mensaje_que_pide", mensaje(jugador(), TALK_DEMAND_TRIBUTE));
	int nunca = tech_res.tech_count;
	while( nunca == sabe || nunca == no_sabe || nunca == sabida || tech_res[nunca]->unit_id == arma )
		nunca--;
	tech_res[nunca]->set_nation_tech_level(jugador(), 0);
	talk_res.ai_send_talk_msg(jugador(), guerra, TALK_DEMAND_TECH, nunca, 0, 1);
	llamar("mensaje_que_pide_una_tecnica", mensaje(jugador(), TALK_DEMAND_TECH));
	talk_res.ai_send_talk_msg(jugador(), paz, TALK_REQUEST_BUY_FOOD, 500, 10, 1);
	llamar("mensaje_que_pide_comida", mensaje(jugador(), TALK_REQUEST_BUY_FOOD));
	talk_res.ai_send_talk_msg(jugador(), guerra, TALK_GIVE_TRIBUTE, 500, 0, 1);
	llamar("mensaje_contestado", mensaje(jugador(), TALK_GIVE_TRIBUTE));
	talk_res.reply_talk_msg(mensaje(jugador(), TALK_GIVE_TRIBUTE), REPLY_REJECT, COMMAND_AUTO);
	int tema_no = 1;
	while( talk_res.can_send_msg(guerra, jugador(), tema_no) )
		tema_no++;
	llamar("tema_que_no_va", tema_no);
	for( int tema = 1; tema <= MAX_TALK_TYPE && talk_res.can_send_any_msg(paz, jugador()); tema++ )
		if( tema != TALK_SURRENDER )
			hablar(paz, tema, 1, 0);
	llamar("mensaje_mandado", mensaje(paz, TALK_PROPOSE_FRIENDLY_TREATY));
	llamar("reino_harto", talk_res.can_send_any_msg(paz, jugador()) ? 0 : paz);
}

extern "C" void prohibidas(int vuelta)
{
	if( vuelta == 3 )
		armar();
	if( vuelta == 12 )
	{
		quienes = fopen(getenv("QUIENES"), "w");
		llamar("rey", yo()->king_unit_recno);
		armar_prohibidas();
		Unit *rey = unit_array[yo()->king_unit_recno];
		Firm *del_rey = rey->unit_mode == UNIT_MODE_OVERSEE ? firm_array[rey->unit_mode_para] : NULL;
		llamar("fuerte_del_rey", del_rey);
		fclose(quienes);
		guardar("RICA.SAV");
		((FirmBase *) uno_mio(FIRM_BASE, cualquiera))->pray_points = 0;
		del_rey->assign_overseer(0);
		while( Firm *f = uno_mio(FIRM_RESEARCH, cualquiera) )
			f->sell_firm(COMMAND_AUTO);
		while( Firm *f = uno_mio(0, [](Firm *f) { return f->builder_recno; }) )		// ningún constructor está libre
			f->set_builder(0);
		for( int i = 1; i <= unit_array.size(); i++ )
			if( !unit_array.is_deleted(i) && unit_array[i]->is_visible() && unit_array[i]->nation_recno == jugador() && unit_array[i]->skill.skill_id == SKILL_CONSTRUCTION )
				unit_array[i]->move_to(unit_array[i]->next_x_loc()+8, unit_array[i]->next_y_loc());
		yo()->cash = -1;
		yo()->food = 100;
		guardar("POBRE.SAV");
		_Exit(0);
	}
}

// ------------------------------------------------------------------ rutas

template <class Parada> static std::string escrita(const Parada &p)		// "46:1,3". Qué se carga: todo, nada, o estos
{
	std::string s = std::to_string(p.firm_recno) + ":" + (p.pick_up_type == AUTO_PICK_UP ? "todo" : p.pick_up_type == NO_PICK_UP ? "nada" : "");
	for( int i = 0; i < MAX_PICK_UP_GOODS; i++ )
		if( p.pick_up_array[i] )
			s += (s.back() == ':' ? "" : ",") + std::to_string(i+1);
	return s + " ";
}

// Todas las rutas de hasta tres paradas entre esos edificios. A la que se copia se le escriben: así puede tener una que ya no está
template <class Nave> static int copiar_rutas(Nave *de, Nave *a, const std::vector<Firm *> &donde, const CaravanStop &vendido)
{
	const int n = donde.size();
	int copias = 0, mal = 0;
	for( int caso = 0; caso < n*(n+1)*(n+1)*8*4; caso++ )
	{
		const int cual[] = { caso % n, caso/n % (n+1), caso/n/(n+1) % (n+1) }, faltan = caso/n/(n+1)/(n+1) % 8, carga = caso/n/(n+1)/(n+1)/8;
		const int cuantas = cual[1] == n ? 1 : cual[2] == n ? 2 : 3;
		if( faltan >> cuantas || (cual[1] == n && cual[2] != n) || cual[0] == cual[1] || (cual[2] != n && (cual[2] == cual[0] || cual[2] == cual[1])) )
			continue;
		memset(de->stop_array, 0, sizeof(de->stop_array));
		de->stop_defined_num = cuantas;
		std::string modelo, bien;		// bien: las que siguen en pie, con la carga del modelo
		for( int i = 0; i < cuantas; i++ )
		{
			auto &p = de->stop_array[i];
			Firm *f = donde[cual[i]];
			p.firm_recno = f->firm_recno;
			p.firm_loc_x1 = f->loc_x1;
			p.firm_loc_y1 = f->loc_y1;
			int lo_suyo = f->firm_id == FIRM_MINE ? ((FirmMine *) f)->raw_id : f->firm_id == FIRM_FACTORY ? MAX_RAW + ((FirmFactory *) f)->product_raw_id : 0;
			switch( (carga+i) % 4 )
			{
			case 0: p.pick_up_set_auto(); break;
			case 1: p.pick_up_set_none(); break;
			case 2: p.pick_up_toggle(lo_suyo ? lo_suyo : 6); break;
			case 3: p.pick_up_toggle(lo_suyo ? lo_suyo : 1); if( !lo_suyo ) p.pick_up_toggle(3); break;
			}
			bool falta = faltan >> i & 1;
			modelo += (falta ? "(" : "") + escrita(p) + (falta ? ") " : "");
			if( !falta )
				bien += escrita(p);
			else
			{
				p.firm_loc_x1 = vendido.firm_loc_x1;
				p.firm_loc_y1 = vendido.firm_loc_y1;
				if( caso & 1 )		// si no, su número ya es de otro edificio
					p.firm_recno = vendido.firm_recno;
			}
		}
		a->copy_route(de->sprite_recno, AHORA);
		std::string copia;
		for( int i = 0; i < a->stop_defined_num; i++ )
			copia += escrita(a->stop_array[i]);
		printf("%s%s-> %s\n", copia != bien ? "MAL " : "", modelo.c_str(), copia.c_str());
		mal += copia != bien;
		copias++;
	}
	fprintf(stderr, "%d copias de rutas, %d mal\n", copias, mal);
	return mal;
}

extern "C" void rutas(int vuelta)
{
	if( vuelta != 3 )
		return;
	Town *casa = pueblo_mio([](Town *t) { return t->population > 40; });
	const int x = casa->center_x, y = casa->loc_y2+2, otro = reino(cualquier_reino);
	yo()->get_relation(otro)->trade_treaty = 1;
	std::vector<Firm *> tierra = { uno_mio(FIRM_MINE, cualquiera), uno_mio(FIRM_FACTORY, cualquiera), alzar(FIRM_MARKET, casa, 4), alzar(FIRM_MARKET, casa, 4, otro) };
	std::vector<Firm *> mar = { alzar(FIRM_HARBOR, casa, 4), alzar(FIRM_HARBOR, casa, 4), alzar(FIRM_HARBOR, casa, 4), alzar(FIRM_HARBOR, casa, 4, otro) };
	Firm *posada = alzar(FIRM_INN, casa, 4);
	CaravanStop vendido;
	vendido.firm_recno = posada->firm_recno;
	vendido.firm_loc_x1 = posada->loc_x1;
	vendido.firm_loc_y1 = posada->loc_y1;
	posada->sell_firm(COMMAND_AUTO);
	UnitCaravan *c[2];
	UnitMarine *b[2];
	for( int i = 0; i < 2; i++ )
	{
		c[i] = (UnitCaravan *) poner(UNIT_CARAVAN, jugador(), x, y);
		b[i] = (UnitMarine *) poner(UNIT_VESSEL, jugador(), mar[0]->center_x, mar[0]->center_y);
	}
	int mal = copiar_rutas(c[0], c[1], tierra, vendido) + copiar_rutas(b[0], b[1], mar, vendido);

	// desde otra tierra no se llega a ninguna parada: ni la ruta ni las cargas
	int lejos = 0;
	while( lejos < MAX_WORLD_X_LOC*MAX_WORLD_Y_LOC && !otra_tierra(lejos, x, y) )
		lejos++;
	UnitCaravan *perdida = (UnitCaravan *) poner(UNIT_CARAVAN, jugador(), lejos%MAX_WORLD_X_LOC, lejos/MAX_WORLD_X_LOC);
	c[0]->del_stop(1, COMMAND_AUTO);
	c[0]->set_stop(1, tierra[2]->loc_x1, tierra[2]->loc_y1, COMMAND_AUTO);
	for( int carga = 1; carga <= MAX_PICK_UP_GOODS; carga++ )
	{
		c[0]->stop_array[0].pick_up_set_none();
		c[0]->stop_array[0].pick_up_toggle(carga);
		perdida->copy_route(c[0]->sprite_recno, AHORA);
		for( auto &p : perdida->stop_array )
			mal += p.firm_recno || p.pick_up_type || perdida->stop_defined_num;
	}
	fprintf(stderr, "y con la caravana en otra tierra, %d mal en total\n", mal);
	fflush(stdout);
	_Exit(mal ? 1 : 0);
}

// ------------------------------------------------------------------ todas

static int lugar_x, lugar_y;		// el que dejó lugar()

static bool lugar(int tipo, Unit *u)		// donde esa unidad puede construir; 0, fundar un pueblo
{
	Town *t = pueblo_mio([=](Town *t) { return t->region_id == u->region_id(); });
	return t && buscar_lugar(tipo, t, 4, &lugar_x, &lugar_y);
}

static bool manda(Unit *u, void (*orden)(short *))		// una orden que lleva una lista, para uno solo
{
	if( !u )
		return false;
	short r = u->sprite_recno;
	orden(&r);
	return true;
}

static bool parada_nueva(int c)
{
	Unit *u = una_mia([=](Unit *u) { return comerciante(c)(u) && (c == UNIT_CLASS_CARAVAN ? ((UnitCaravan *) u)->stop_defined_num : ((UnitMarine *) u)->stop_defined_num) < 3; });
	if( !u )
		return false;
	int cuantas = c == UNIT_CLASS_CARAVAN ? ((UnitCaravan *) u)->stop_defined_num : ((UnitMarine *) u)->stop_defined_num;
	int ultima = !cuantas ? 0 : c == UNIT_CLASS_CARAVAN ? ((UnitCaravan *) u)->stop_array[cuantas-1].firm_recno : ((UnitMarine *) u)->stop_array[cuantas-1].firm_recno;
	int primera = !cuantas ? 0 : c == UNIT_CLASS_CARAVAN ? ((UnitCaravan *) u)->stop_array[0].firm_recno : ((UnitMarine *) u)->stop_array[0].firm_recno;
	Firm *f = uno_mio(0, [=](Firm *f) {
		if( f->firm_recno == ultima || f->firm_recno == primera )		// la sacaría enseguida, por repetida
			return false;
		return c == UNIT_CLASS_CARAVAN ? ((UnitCaravan *) u)->can_set_stop(f->firm_recno) && f->region_id == u->region_id()
			: f->firm_id == FIRM_HARBOR && ((UnitMarine *) u)->can_set_stop(f->firm_recno) && ((FirmHarbor *) f)->sea_region_id == u->region_id();
	});
	if( !f )
		return false;
	if( c == UNIT_CLASS_CARAVAN )
		((UnitCaravan *) u)->set_stop(cuantas+1, f->loc_x1, f->loc_y1, AHORA);
	else
		((UnitMarine *) u)->set_stop(cuantas+1, f->loc_x1, f->loc_y1, AHORA);
	return true;
}

static Unit *con_paradas(int c, int cuantas)
{
	return una_mia([=](Unit *u) { return comerciante(c)(u) && (c == UNIT_CLASS_CARAVAN ? ((UnitCaravan *) u)->stop_defined_num : ((UnitMarine *) u)->stop_defined_num) >= cuantas; });
}

static bool copiar_ruta(int c)
{
	Unit *de = con_paradas(c, 2);
	Unit *a = !de ? NULL : una_mia([=](Unit *u) { return u != de && comerciante(c)(u) && u->unit_id == de->unit_id && (c == UNIT_CLASS_CARAVAN || u->unit_id == UNIT_VESSEL)
		&& (c == UNIT_CLASS_CARAVAN ? memcmp(((UnitCaravan *) u)->stop_array, ((UnitCaravan *) de)->stop_array, sizeof(UnitCaravan::stop_array))
			: memcmp(((UnitMarine *) u)->stop_array, ((UnitMarine *) de)->stop_array, sizeof(UnitMarine::stop_array))) != 0; });
	if( !a )
		return false;
	if( c == UNIT_CLASS_CARAVAN )
		((UnitCaravan *) a)->copy_route(de->sprite_recno, AHORA);
	else
		((UnitMarine *) a)->copy_route(de->sprite_recno, AHORA);
	return true;
}

static bool atacar(int que)
{
	Unit *u = una_mia([](Unit *u) { return quieta(u) && u->attack_count > 0; });
	auto enemigo = [](int de) { return de && de != jugador() && yo()->get_relation_should_attack(de); };
	int x, y, recno = 0;
	if( !u )
		return false;
	if( que == 'u' )
	{
		Unit *b = unidad([=](Unit *b) { return enemigo(b->nation_recno) && !b->is_own_spy() && b->region_id() == u->region_id()
			&& world.get_loc(b->next_x_loc(), b->next_y_loc())->explored(); });
		if( !b )
			return false;
		x = b->next_x_loc(), y = b->next_y_loc(), recno = b->sprite_recno;
	}
	else if( que == 'e' )
	{
		Firm *f = edificio([=](Firm *f) { return enemigo(f->nation_recno) && f->region_id == u->region_id() && world.get_loc(f->center_x, f->center_y)->explored(); });
		if( !f )
			return false;
		x = f->loc_x1, y = f->loc_y1;
	}
	else
	{
		Town *t = pueblo([=](Town *t) { return enemigo(t->nation_recno) && t->region_id == u->region_id() && world.get_loc(t->center_x, t->center_y)->explored(); });
		if( !t )
			return false;
		x = t->loc_x1, y = t->loc_y1;
	}
	short r = u->sprite_recno;
	unit_array.attack(x, y, 0, &r, 1, AHORA, recno);
	return true;
}

static bool entrar(int tipo)
{
	Firm *f = uno_mio(tipo, [](Firm *f) { return f->worker_count < MAX_WORKER; });
	Unit *u = !f ? NULL : una_mia([=](Unit *u) { return quieta(u) && u->region_id() == f->region_id && power.unit_can_assign_firm(u->sprite_recno, f->firm_recno, jugador()); });
	if( !u )
		return false;
	short r = u->sprite_recno;
	if( tipo == FIRM_CAMP )
		unit_array.assign_to_camp(f->loc_x1, f->loc_y1, AHORA, &r, 1);
	else
		unit_array.assign(f->loc_x1, f->loc_y1, 0, AHORA, &r, 1);
	return true;
}

static bool proponer(int tema, int dato1 = 0)
{
	int r = reino([=](int r) { return talk_res.can_send_any_msg(r, jugador()) && talk_res.can_send_msg(r, jugador(), tema); });
	if( !r || yo()->cash < dato1 )
		return false;
	hablar(r, tema, dato1, 0);
	return true;
}

static Town *pueblo_enlazado()		// a un edificio, y que se pueda cambiar
{
	return pueblo_mio([](Town *t) { return t->linked_firm_count > 0 && t->can_toggle_firm_link(t->linked_firm_array[0]); });
}

static bool fabricar(int tipo, int que)		// que: 1 sumar a la cola, -1 sacar, 0 cancelar lo que está en marcha
{
	const bool armas = tipo == FIRM_WAR_FACTORY;
	Firm *f = uno_mio(tipo, [=](Firm *f) {
		int marcha = armas ? ((FirmWar *) f)->build_unit_id : ((FirmHarbor *) f)->build_unit_id, cola = armas ? ((FirmWar *) f)->build_queue_count : ((FirmHarbor *) f)->build_queue_count;
		return que > 0 ? cola < 3 && f->worker_count >= armas : que < 0 ? cola > 0 : marcha > 0;
	});
	if( !f )
		return false;
	int unidad = 0;
	for( int i = 1; i <= MAX_UNIT_TYPE && !unidad; i++ )
		if( unit_res[i]->unit_class == (armas ? UNIT_CLASS_WEAPON : UNIT_CLASS_SHIP) && unit_res[i]->get_nation_tech_level(jugador()) > 0 )
			unidad = i;
	if( armas )
		que > 0 ? ((FirmWar *) f)->add_queue(unidad, 2) : que < 0 ? ((FirmWar *) f)->remove_queue(((FirmWar *) f)->build_queue_array[0], 1) : ((FirmWar *) f)->cancel_build_unit();
	else
		que > 0 ? ((FirmHarbor *) f)->add_queue(unidad, 2) : que < 0 ? ((FirmHarbor *) f)->remove_queue(((FirmHarbor *) f)->build_queue_array[0], 1) : ((FirmHarbor *) f)->cancel_build_unit();
	return true;
}

static void automatico(bool impuesto, int nivel)		// en todos los pueblos: el botón derecho de Town::detect_auto_menu
{
	impuesto ? yo()->set_auto_collect_tax_loyalty(nivel) : yo()->set_auto_grant_loyalty(nivel);
	for( int i = town_array.size(); i > 0; i-- )
		if( !town_array.is_deleted(i) && town_array[i]->nation_recno == jugador() )
			impuesto ? town_array[i]->set_auto_collect_tax_loyalty(nivel) : town_array[i]->set_auto_grant_loyalty(nivel);
}

static Firm *donde(Spy *e)		// el edificio ajeno donde está ese espía
{
	return e->spy_place == SPY_FIRM && firm_array[e->spy_place_para]->nation_recno != jugador() ? firm_array[e->spy_place_para] : NULL;
}

struct Intento
{
	const char *orden;
	int  veces;			// cuántas, a lo sumo
	bool (*dar)();		// falso si ahora no hay con qué
};

#define ORDEN(nombre, veces, ...) { nombre, veces, []() -> bool { __VA_ARGS__ } }

static const Intento intentos[] = {
	// ------------------------------------------------- unidades
	ORDEN("coronar", 1,
		Unit *u = yo()->king_unit_recno ? NULL : una_mia([](Unit *u) { return quieta(u) && u->skill.skill_id == SKILL_LEADING; });
		if( u ) yo()->succeed_king(u->sprite_recno);
		return u;),
	ORDEN("mandar", 3,		// con un clic de verdad: que el puente decida en qué orden se convierte
		Unit *u = una_mia(sin_oficio);
		if( !u ) return false;
		world.go_loc(u->next_x_loc(), u->next_y_loc(), 1);
		if( unit_array.selected_recno != u->sprite_recno ) return false;
		en_casillero(u->next_x_loc()+3, u->next_y_loc()+2, 1);
		return true;),
	ORDEN("mover", 2, return manda(una_mia(quieta), [](short *r) { Unit *u = unit_array[*r]; unit_array.move_to(u->next_x_loc()+6, u->next_y_loc()+4, 0, r, 1, AHORA); });),
	ORDEN("marchar", 2, return manda(una_mia(quieta), [](short *r) { Unit *u = unit_array[*r]; u->force_move_flag = 1; unit_array.move_to(u->next_x_loc()+5, u->next_y_loc()+7, 0, r, 1, AHORA); });),
	ORDEN("punto_de_paso", 2, return manda(una_mia(quieta), [](short *r) { Unit *u = unit_array[*r]; unit_array.add_way_point(u->next_x_loc()+7, u->next_y_loc()+5, r, 1, AHORA); });),
	ORDEN("parar", 2, return manda(una_mia([](Unit *u) { return persona(u) && u->action_mode == ACTION_MOVE && u->cur_action == SPRITE_MOVE; }), [](short *r) { unit_array.stop(r, 1, AHORA); });),
	ORDEN("atacar_unidad", 1, return atacar('u');),
	ORDEN("atacar_edificio", 1, return atacar('e');),
	ORDEN("atacar_pueblo", 1, return atacar('p');),
	ORDEN("entrar_a_edificio", 1, return entrar(FIRM_FACTORY);),
	ORDEN("entrar_a_edificio", 1, return entrar(FIRM_CAMP);),
	ORDEN("entrar_a_pueblo", 1,
		return manda(una_mia(sin_oficio), [](short *r) {
			Town *t = pueblo_mio([=](Town *t) { return t->region_id == unit_array[*r]->region_id(); });
			unit_array.assign(t->loc_x1, t->loc_y1, 0, AHORA, r, 1);
		});),
	ORDEN("subir_a_barco", 1,
		return manda(una_mia(quieta), [](short *r) {
			Unit *b = una_mia(lleva_gente);
			unit_array.assign_to_ship(b->next_x_loc(), b->next_y_loc(), 0, r, 1, AHORA, b->sprite_recno);
		});),
	ORDEN("asentar", 1, Unit *u = una_mia(sin_oficio); return u && lugar(0, u) && manda(u, [](short *r) { unit_array.settle(lugar_x, lugar_y, 0, AHORA, r, 1); });),
	ORDEN("construir", 2,
		Unit *u = una_mia([](Unit *u) { return quieta(u) && u->skill.skill_id == SKILL_CONSTRUCTION; });
		if( !u || !firm_res[FIRM_INN]->can_build(u->sprite_recno) || !lugar(FIRM_INN, u) ) return false;
		u->build_firm(lugar_x, lugar_y, FIRM_INN, AHORA);
		return true;),
	ORDEN("volver_al_fuerte", 1, return manda(una_mia([](Unit *u) { return persona(u) && u->home_camp_firm_recno && u->action_mode == ACTION_STOP; }), [](short *r) { unit_array.return_camp(AHORA, r, 1); });),
	ORDEN("agresivas", 2, Unit *u = una_mia(quieta); if( u ) u->aggressive_mode = !u->aggressive_mode; return u;),
	ORDEN("premiar", 2, Unit *u = una_mia(quieta); if( u ) u->reward(jugador()); return u;),
	ORDEN("desbandar", 1, Unit *u = una_mia(sin_oficio); if( u ) u->resign(AHORA); return u;),
	ORDEN("ascender", 1, Unit *u = una_mia([](Unit *u) { return quieta(u) && u->skill.skill_id == SKILL_LEADING; }); if( u ) u->set_rank(RANK_GENERAL); return u;),
	ORDEN("degradar", 1, Unit *u = una_mia([](Unit *u) { return u->rank_id == RANK_GENERAL; }); if( u ) u->set_rank(RANK_SOLDIER); return u;),
	ORDEN("poder_divino", 1,		// el de alcance, sobre el pueblo ajeno más cercano: que haga algo
		Unit *u = una_mia([](Unit *u) { return clase(u) == UNIT_CLASS_GOD && ((UnitGod *) u)->god_id != GOD_VIKING; });
		Town *t = NULL;
		for( int i = 1; u && i <= town_array.size(); i++ )
			if( !town_array.is_deleted(i) && town_array[i]->nation_recno != jugador() && (!t || misc.points_distance(u->next_x_loc(), u->next_y_loc(), town_array[i]->center_x, town_array[i]->center_y)
				 < misc.points_distance(u->next_x_loc(), u->next_y_loc(), t->center_x, t->center_y)) )
				t = town_array[i];
		if( t ) u->go_cast_power(t->center_x, t->center_y, 1, AHORA);
		return t;),
	ORDEN("poder_divino", 1,
		Unit *u = una_mia([](Unit *u) { return clase(u) == UNIT_CLASS_GOD && ((UnitGod *) u)->god_id == GOD_VIKING && u->hit_points >= god_res[GOD_VIKING]->power_pray_points; });
		if( u ) u->go_cast_power(u->next_x_loc()+2, u->next_y_loc()+2, 2, AHORA);
		return u;),

	// ------------------------------------------------- espías sueltos
	ORDEN("disfrazar", 2,
		Unit *u = unidad([](Unit *u) { return u->is_own_spy() && u->can_spy_change_nation(); });
		int r = !u ? 0 : reino([=](int r) { return r != u->nation_recno; });
		if( r ) u->spy_change_nation(r, AHORA);
		return r;),
	ORDEN("avisar_desercion", 2, Unit *u = unidad([](Unit *u) { return u->is_own_spy(); }); if( u ) spy_array[u->spy_recno]->notify_cloaked_nation_flag ^= 1; return u;),
	ORDEN("dejar_de_espiar", 1, Unit *u = unidad([](Unit *u) { return u->is_own_spy(); }); if( u ) spy_array[u->spy_recno]->drop_spy_identity(); return u;),

	// ------------------------------------------------- caravanas y barcos
	ORDEN("parada", 2, return parada_nueva(UNIT_CLASS_CARAVAN);),
	ORDEN("parada", 2, return parada_nueva(UNIT_CLASS_SHIP);),
	ORDEN("cargar_en_parada", 2, Unit *u = con_paradas(UNIT_CLASS_CARAVAN, 1); if( u ) ((UnitCaravan *) u)->set_stop_pick_up(1, 2, AHORA); return u;),
	ORDEN("cargar_en_parada", 2, Unit *u = con_paradas(UNIT_CLASS_SHIP, 1); if( u ) ((UnitMarine *) u)->set_stop_pick_up(1, 5, AHORA); return u;),
	ORDEN("copiar_ruta", 1, return copiar_ruta(UNIT_CLASS_CARAVAN);),
	ORDEN("copiar_ruta", 1, return copiar_ruta(UNIT_CLASS_SHIP);),
	ORDEN("quitar_parada", 1, Unit *u = con_paradas(UNIT_CLASS_CARAVAN, 2); if( u ) ((UnitCaravan *) u)->del_stop(2, AHORA); return u;),
	ORDEN("quitar_parada", 1, Unit *u = con_paradas(UNIT_CLASS_SHIP, 2); if( u ) ((UnitMarine *) u)->del_stop(1, AHORA); return u;),
	ORDEN("comercio_automatico", 2,
		Unit *u = una_mia([](Unit *u) { return comerciante(UNIT_CLASS_SHIP)(u) && lleva_gente(u); });
		if( u ) ((UnitMarine *) u)->auto_mode = !((UnitMarine *) u)->auto_mode;
		return u;),
	ORDEN("desembarcar_a_uno", 1, Unit *u = una_mia([](Unit *u) { return lleva_gente(u) && ((UnitMarine *) u)->unit_count > 1 && ((UnitMarine *) u)->can_unload_unit(); }); if( u ) ((UnitMarine *) u)->unload_unit(2, AHORA); return u;),
	ORDEN("desembarcar", 1, Unit *u = una_mia([](Unit *u) { return lleva_gente(u) && ((UnitMarine *) u)->can_unload_unit(); }); if( u ) ((UnitMarine *) u)->unload_all_units(AHORA); return u;),

	// ------------------------------------------------- cualquier edificio
	ORDEN("vender", 1, Firm *f = uno_mio(FIRM_MARKET, [](Firm *f) { return f->can_sell(); }); if( f ) f->sell_firm(AHORA); return f;),
	ORDEN("demoler", 1, Firm *f = uno_mio(0, [](Firm *f) { return !f->can_sell(); }); if( f ) f->destruct_firm(AHORA); return f;),
	ORDEN("cancelar_obra", 1, Firm *f = edificio([](Firm *f) { return f->nation_recno == jugador() && f->under_construction; }); if( f ) f->cancel_construction(AHORA); return f;),
	ORDEN("sacar_constructor", 1, Firm *f = uno_mio(0, [](Firm *f) { return f->builder_recno; }); if( f ) f->set_builder(0); return f;),
	ORDEN("pedir_reparacion", 1, Firm *f = uno_mio(FIRM_INN, [](Firm *f) { return !f->builder_recno && f->find_idle_builder(0); }); if( f ) f->send_idle_builder_here(AHORA); return f;),
	ORDEN("sacar_trabajador", 2, Firm *f = uno_mio(FIRM_MINE, [](Firm *f) { return f->worker_count > 1 && f->worker_array[0].is_nation(f->firm_recno, jugador()); }); if( f ) f->mobilize_worker(1, AHORA); return f;),
	ORDEN("sacar_trabajadores", 1, Firm *f = uno_mio(FIRM_FACTORY, [](Firm *f) { return f->have_own_workers(); }); if( f ) f->mobilize_all_workers(AHORA); return f;),
	ORDEN("premiar_en_edificio", 1, Firm *f = uno_mio(FIRM_CAMP, [](Firm *f) { return f->worker_count > 0; }); if( f ) f->reward(1, AHORA); return f;),
	ORDEN("premiar_en_edificio", 1, Firm *f = uno_mio(FIRM_CAMP, [](Firm *f) { return f->overseer_recno && unit_array[f->overseer_recno]->rank_id != RANK_KING; }); if( f ) f->reward(0, AHORA); return f;),
	ORDEN("sacar_jefe", 1, Firm *f = uno_mio(FIRM_CAMP, [](Firm *f) { return f->overseer_recno && !f->worker_count; }); if( f ) f->assign_overseer(0); return f;),
	ORDEN("mudar_trabajador", 1,		// a otro pueblo enlazado, o a no trabajar más
		Firm *f = uno_mio(0, [](Firm *f) { return firm_res[f->firm_id]->live_in_town && f->worker_count > 1 && f->linked_town_count > 0 && f->can_toggle_town_link()
			&& f->worker_array[0].is_nation(f->firm_recno, jugador()) && town_array[f->linked_town_array[0]]->nation_recno == jugador(); });
		if( f ) f->set_worker_home_town(f->linked_town_array[0], AHORA, 1);
		return f;),
	ORDEN("traer_gente", 2,
		static Town *t;
		Firm *f = uno_mio(0, [](Firm *f) {
			if( !f->worker_array || f->worker_count >= MAX_WORKER ) return false;
			t = pueblo_mio([=](Town *t) {
				int l = 0;
				while( l < t->linked_firm_count && t->linked_firm_array[l] != f->firm_recno ) l++;
				int raza = t->majority_race();
				return l < t->linked_firm_count && t->can_toggle_firm_link(f->firm_recno) && t->recruitable_race_pop(raza, 1) > 0 && t->race_loyalty_array[raza-1] >= MIN_RECRUIT_LOYALTY;
			});
			return t != NULL;
		});
		if( f ) f->pull_town_people(t->town_recno, AHORA, t->majority_race(), 1);
		return f;),
	ORDEN("enlazar_edificios", 2,
		Firm *f = uno_mio(FIRM_FACTORY, [](Firm *f) { return f->linked_firm_count > 0 && f->can_toggle_firm_link(f->linked_firm_array[0]); });
		if( f ) f->toggle_firm_link(1, !(f->linked_firm_enable_array[0] & LINK_ED), AHORA);
		return f;),
	ORDEN("enlazar_edificio", 2,		// lo que sigue a cada enlace, como Firm::draw_detect_link_line y Town::draw_detect_link_line
		Firm *f = uno_mio(0, [](Firm *f) { return f->firm_id != FIRM_INN && f->linked_town_count > 0 && f->can_toggle_town_link(); });
		if( !f ) return false;
		Town *t = town_array[f->linked_town_array[0]];
		f->toggle_town_link(1, !(f->linked_town_enable_array[0] & LINK_ED), AHORA);
		if( f->firm_id == FIRM_CAMP )
		{
			t->nation_recno ? t->update_target_loyalty() : t->update_target_resistance();
			t->update_camp_link();
		}
		return true;),
	ORDEN("enlazar_pueblo", 2,
		Town *t = pueblo_enlazado();
		if( !t ) return false;
		t->toggle_firm_link(1, !(t->linked_firm_enable_array[0] & LINK_ED), AHORA);
		if( firm_array[t->linked_firm_array[0]]->firm_id == FIRM_CAMP )
		{
			t->update_target_loyalty();
			t->update_camp_link();
		}
		return true;),

	// ------------------------------------------------- cada edificio lo suyo
	ORDEN("patrullar", 1, Firm *f = uno_mio(FIRM_CAMP, [](Firm *f) { return f->overseer_recno && f->worker_count > 1; }); if( f ) ((FirmCamp *) f)->patrol(); return f;),
	ORDEN("defender", 2, FirmCamp *f = (FirmCamp *) uno_mio(FIRM_CAMP, cualquiera); if( f ) f->defense_flag = !f->defense_flag; return f;),
	ORDEN("contratar", 1, Firm *f = uno_mio(FIRM_INN, [](Firm *f) { return ((FirmInn *) f)->inn_unit_count > 0 && yo()->cash >= ((FirmInn *) f)->inn_unit_array[0].hire_cost; }); if( f ) ((FirmInn *) f)->hire(1); return f;),
	ORDEN("tirar_mercaderia", 1,
		static int cual;
		Firm *f = uno_mio(FIRM_MARKET, [](Firm *f) {
			for( cual = 1; cual <= MAX_MARKET_GOODS; cual++ )
				if( ((FirmMarket *) f)->market_goods_array[cual-1].stock_qty > 0 ) return true;
			return false;
		});
		if( f ) ((FirmMarket *) f)->clear_market_goods(cual);
		return f;),
	ORDEN("cambiar_reposicion", 1, Firm *f = uno_mio(FIRM_MARKET, cualquiera); if( f ) ((FirmMarket *) f)->switch_restock(); return f;),
	ORDEN("contratar_caravana", 1, Firm *f = uno_mio(FIRM_MARKET, [](Firm *f) { return ((FirmMarket *) f)->can_hire_caravan(); }); if( f ) ((FirmMarket *) f)->hire_caravan(AHORA); return f;),
	ORDEN("investigar", 1,
		Firm *f = uno_mio(FIRM_RESEARCH, cualquiera);
		int t = tech_res.tech_count;
		while( t && !tech_res[t]->can_research(jugador()) ) t--;
		if( f && t ) ((FirmResearch *) f)->start_research(t, AHORA);
		return f && t;),
	ORDEN("investigar_en_todas", 1,		// set_all_research(), OF_RESEIF.cpp: el botón derecho en el menú de investigar
		int t = 1;
		while( t <= tech_res.tech_count && !tech_res[t]->can_research(jugador()) ) t++;
		if( t > tech_res.tech_count ) return false;
		for( int i = firm_array.size(); i > 0; i-- )
			if( !firm_array.is_deleted(i) && firm_array[i]->nation_recno == jugador() && firm_array[i]->firm_id == FIRM_RESEARCH )
				((FirmResearch *) firm_array[i])->start_research(t, AHORA);
		return true;),
	ORDEN("fabricar", 2, return fabricar(FIRM_WAR_FACTORY, 1);),
	ORDEN("fabricar", 2, return fabricar(FIRM_HARBOR, 1);),
	ORDEN("quitar_de_la_cola", 1, return fabricar(FIRM_WAR_FACTORY, -1);),
	ORDEN("quitar_de_la_cola", 1, return fabricar(FIRM_HARBOR, -1);),
	ORDEN("cancelar_fabricacion", 1, return fabricar(FIRM_WAR_FACTORY, 0);),
	ORDEN("cancelar_fabricacion", 1, return fabricar(FIRM_HARBOR, 0);),
	ORDEN("zarpar", 1, FirmHarbor *f = (FirmHarbor *) uno_mio(FIRM_HARBOR, [](Firm *f) { return ((FirmHarbor *) f)->ship_count > 0; }); if( f ) f->sail_ship(f->ship_recno_array[0], AHORA); return f;),
	ORDEN("producir", 2, Firm *f = uno_mio(FIRM_FACTORY, cualquiera); if( f ) ((FirmFactory *) f)->change_production(); return f;),
	ORDEN("invocar_dios", 1, Firm *f = uno_mio(FIRM_BASE, [](Firm *f) { return ((FirmBase *) f)->can_invoke(); }); if( f ) ((FirmBase *) f)->invoke_god(); return f;),

	// ------------------------------------------------- pueblos
	ORDEN("reclutar", 2, Town *t = pueblo_mio([](Town *t) { return t->can_recruit(t->majority_race()); }); if( t ) t->recruit(-1, t->majority_race(), AHORA); return t;),
	ORDEN("entrenar", 2, Town *t = pueblo_mio([](Town *t) { return t->can_train(t->majority_race()) && t->train_queue_count < 3; }); if( t ) t->add_queue(SKILL_MINING, t->majority_race(), 3); return t;),
	ORDEN("quitar_entrenamiento", 1, Town *t = pueblo_mio([](Town *t) { return t->train_queue_count > 0; }); if( t ) t->remove_queue(t->train_queue_skill_array[0], 1); return t;),
	ORDEN("cancelar_entrenamiento", 1, Town *t = pueblo_mio([](Town *t) { return t->train_unit_recno; }); if( t ) t->cancel_train_unit(); return t;),
	ORDEN("migrar", 1,
		static Town *a;
		Town *t = pueblo_mio([](Town *t) { a = pueblo_mio([=](Town *a) { return a != t && t->town_network_recno && a->town_network_recno == t->town_network_recno && t->recruitable_race_pop(t->majority_race(), 1) > 2
			&& t->can_migrate(a->town_recno, false, t->majority_race()); }); return a != NULL; });
		if( t ) t->migrate_to(a->town_recno, AHORA, t->majority_race(), 2);
		return t;),
	ORDEN("cobrar_impuesto", 1, Town *t = pueblo_mio([](Town *t) { return t->has_linked_own_camp && t->average_loyalty() > 40; }); if( t ) t->collect_tax(AHORA); return t;),
	ORDEN("subvencionar", 1, Town *t = pueblo_mio([](Town *t) { return t->has_linked_own_camp && t->average_loyalty() < 95; }); if( t ) t->reward(AHORA); return t;),
	ORDEN("subvencionar", 1, Town *t = pueblo([](Town *t) { return t->nation_recno != jugador() && t->can_grant_to_non_own_town(jugador()); }); if( t ) t->grant_to_non_own_town(jugador(), AHORA); return t;),
	ORDEN("impuesto_automatico", 1, Town *t = pueblo_mio([](Town *t) { return t->has_linked_own_camp && t->auto_collect_tax_loyalty != 90; }); if( t ) t->set_auto_collect_tax_loyalty(90); return t;),
	ORDEN("impuesto_automatico", 1, automatico(true, 80); return true;),
	ORDEN("subvencion_automatica", 1, Town *t = pueblo_mio([](Town *t) { return t->has_linked_own_camp && t->auto_grant_loyalty != 40; }); if( t ) t->set_auto_grant_loyalty(40); return t;),
	ORDEN("subvencion_automatica", 1, automatico(false, 30); return true;),

	// ------------------------------------------------- espías adentro de algo
	ORDEN("cambiar_mision", 1, Spy *e = espia([](Spy *e) { return donde(e) && donde(e)->firm_id != FIRM_INN; }); if( e ) e->set_next_action_mode(); return e;),
	ORDEN("cambiar_mision", 1, Spy *e = espia([](Spy *e) { return e->spy_place == SPY_TOWN && town_array[e->spy_place_para]->nation_recno != jugador(); }); if( e ) e->set_next_action_mode(); return e;),
	ORDEN("premiar_espia", 1, Spy *e = espia([](Spy *e) { return donde(e) && e->spy_loyalty < 95; }); if( e ) e->reward(AHORA); return e;),
	ORDEN("sobornar", 1,
		static int cual;
		Spy *e = espia([](Spy *e) {
			Firm *f = donde(e);
			for( cual = 1; f && f->firm_id == FIRM_CAMP && cual <= f->worker_count; cual++ )
				if( f->can_spy_bribe(cual, jugador()) ) return true;
			return false;
		});
		if( e ) donde(e)->spy_bribe(500, e->spy_recno, cual);
		return e;),
	ORDEN("asesinar", 1, Spy *e = espia([](Spy *e) { return donde(e) && donde(e)->nation_recno && donde(e)->overseer_recno && unit_array[donde(e)->overseer_recno]->true_nation_recno() != jugador(); });
		if( e ) e->assassinate(donde(e)->overseer_recno, AHORA);
		return e;),
	ORDEN("tomar_con_espia", 1, Spy *e = espia([](Spy *e) { return donde(e) && e->can_capture_firm(); }); if( e ) e->capture_firm(); return e;),
	ORDEN("tomar_edificio", 1, Firm *f = edificio([](Firm *f) { return f->nation_recno && f->can_worker_capture(jugador()); }); if( f ) f->capture_firm(jugador()); return f;),
	ORDEN("sacar_espia", 1, Spy *e = espia([](Spy *e) { return donde(e) != NULL; }); if( e && e->mobilize_firm_spy() ) e->notify_cloaked_nation_flag = 0; return e;),
	ORDEN("sacar_espia", 1, Spy *e = espia([](Spy *e) { return e->spy_place == SPY_TOWN; }); if( e && e->mobilize_town_spy() ) e->notify_cloaked_nation_flag = 0; return e;),
	ORDEN("delatar", 1, Spy *e = espia([](Spy *e) { return e->spy_place == SPY_TOWN && town_array[e->spy_place_para]->nation_recno != jugador(); }); if( e ) e->set_exposed(AHORA); return e;),

	// ------------------------------------------------- reinos
	ORDEN("contestar", 1,
		for( int i = 1; i <= talk_res.talk_msg_count(); i++ )
			if( talk_res.can_reply_talk_msg(i) && talk_res.get_talk_msg(i)->to_nation_recno == jugador() )
			{
				talk_res.reply_talk_msg(i, talk_res.get_talk_msg(i)->can_accept() ? REPLY_ACCEPT : REPLY_REJECT, AHORA);
				return true;
			}
		return false;),
	ORDEN("atacable", 2, int r = reino(cualquier_reino); if( r ) yo()->set_relation_should_attack(r, !yo()->get_relation(r)->should_attack, AHORA); return r;),
	ORDEN("proponer", 1, return proponer(TALK_GIVE_TRIBUTE, 500);),
	ORDEN("proponer", 1, return proponer(TALK_PROPOSE_TRADE_TREATY) || proponer(TALK_PROPOSE_FRIENDLY_TREATY);),
	ORDEN("proponer", 1, return proponer(TALK_REQUEST_CEASE_WAR) || proponer(TALK_DECLARE_WAR);),
	ORDEN("producir_sola", 2, Firm *f = uno_mio(FIRM_FACTORY, cualquiera); if( f ) ((FirmFactory *) f)->set_auto_product(!((FirmFactory *) f)->auto_product); return f;),      // el 2D no tiene ese botón. Al final: en otro lugar cambiaría toda la partida
};

// Una orden cada tres vueltas: la que sigue en la lista, si hay con qué. Las que piden algo que todavía no pasó, en otra pasada
extern "C" void todas(int vuelta)
{
	const int cuantos = sizeof(intentos)/sizeof(intentos[0]);
	static int hechas[cuantos], proximo;

	if( !jugador() || vuelta < 10 || vuelta % 3 )
		return;
	for( int i = 0; i < cuantos; i++ )
	{
		int cual = proximo;
		proximo = (proximo+1) % cuantos;
		if( hechas[cual] < intentos[cual].veces && intentos[cual].dar() )
		{
			hechas[cual]++;
			return;
		}
	}
}
