// Lo que hace falta para armar un panel: qué puede hacer lo elegido, quién trabaja ahí, qué hay en la cola...
// GPL-3.0-or-later.
//
// Sólo lee, como la foto: "./sk probar puente" las llama en todos los pasos y la partida tiene que dar igual. Qué
// órdenes hay las decide orden_revisar(), que es la misma que las acepta; acá sólo se arma la lista, con lo que muestran
// los paneles del 2D (OTOWNIF, OUNITIF, OFIRMIF* y OF_*IF).
#include "interno.h"

#include <ALL.h>
#include <CharConv.h>
#include <gettext.h>
#include <OCONFIG.h>
#include <ODATE.h>
#include <OFIRM.h>
#include <OFIRMRES.h>
#include <OF_CAMP.h>
#include <OF_FACT.h>
#include <OF_HARB.h>
#include <OF_INN.h>
#include <OF_MARK.h>
#include <OF_RESE.h>
#include <OF_WAR.h>
#include <OGODRES.h>
#include <OINFO.h>
#include <ONATION.h>
#include <ONEWS.h>
#include <OPOWER.h>
#include <ORACERES.h>
#include <OSKILL.h>
#include <OSPY.h>
#include <OSYS.h>
#include <OTALKRES.h>
#include <OTECHRES.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OUNITRES.h>
#include <OU_CARA.h>
#include <OU_GOD.h>
#include <OU_MARI.h>
#include <OWARPT.h>
#include <OWORLD.h>

#include <algorithm>
#include <initializer_list>
#include <string.h>

static int jugador()
{
	return nation_array.player_recno;
}

static Unit *unidad(int recno)
{
	return recno >= 1 && recno <= unit_array.size() && !unit_array.is_deleted(recno) ? unit_array[recno] : NULL;
}

static Firm *edificio(int recno)
{
	return recno >= 1 && recno <= firm_array.size() && !firm_array.is_deleted(recno) ? firm_array[recno] : NULL;
}

static Town *pueblo(int recno)
{
	return recno >= 1 && recno <= town_array.size() && !town_array.is_deleted(recno) ? town_array[recno] : NULL;
}

static int clase_de(Unit *u)
{
	return unit_res[u->unit_id]->unit_class;
}

static int espia_propio(int recno)		// el de otro reino no se dice
{
	return recno && spy_array[recno]->true_nation_recno == jugador() ? recno : 0;
}

// ------------------------------------------------------------------ qué puede hacer lo elegido

static std::vector<SimAccion> acciones;
static std::vector<int32_t>   elegidas;		// las unidades, para las órdenes de grupo

enum { SIEMPRE = 1 };		// el 2D muestra el botón apagado en vez de esconderlo

static void poner(int orden, std::initializer_list<int> datos, int costo = 0, int valor = 0, int opciones = 0)
{
	Orden o = {};
	o.tipo = orden;
	std::copy(datos.begin(), datos.end(), o.dato);
	o.unidades = elegidas;
	int m = orden_revisar(o);
	if( m == SIM_MOTIVO_AJENO || m == SIM_MOTIVO_NO_SABE || m == SIM_MOTIVO_MAL_PEDIDA || m == SIM_MOTIVO_NO_ESTA || m == SIM_MOTIVO_EN_OBRA
		 || (m == SIM_MOTIVO_NO_CORRESPONDE && !(opciones & SIEMPRE)) )
		return;
	acciones.push_back({ orden, o.dato[0], o.dato[1], o.dato[2], o.dato[3], o.dato[4], 0, m, costo, valor });
}

// Una a la que le falta el lugar o el blanco: el motivo se sabe sin eso
static void poner_con_blanco(int orden, std::initializer_list<int> datos, int motivo, int costo = 0, int valor = 0)
{
	int32_t d[5] = {};
	std::copy(datos.begin(), datos.end(), d);
	acciones.push_back({ orden, d[0], d[1], d[2], d[3], d[4], int32_t(datos.size()+1), motivo, costo, valor });
}

static void de_unidades()
{
	Nation *yo = nation_array[jugador()];
	Unit *u = unidad(elegidas[0]);
	int r = elegidas[0];
	bool propia = u->nation_recno == jugador(), persona = clase_de(u) == UNIT_CLASS_HUMAN && u->race_id;

	// primero hay que elegir sucesor: de personas y armas, el 2D no muestra otra cosa (Unit::disp_button). Lo demás sigue igual
	bool sigue = clase_de(u) == UNIT_CLASS_CARAVAN || clase_de(u) == UNIT_CLASS_SHIP || clase_de(u) == UNIT_CLASS_GOD;
	if( propia && !yo->king_unit_recno && !sigue )
		return poner(SIM_ORDEN_CORONAR, { r });

	poner(SIM_ORDEN_PARAR, {});
	poner(SIM_ORDEN_AGRESIVAS, { !u->aggressive_mode }, 0, u->aggressive_mode);
	if( persona && propia )
		for( int t = 1; t <= MAX_FIRM_TYPE; t++ )
			if( firm_res[t]->can_build(r) )
				poner_con_blanco(SIM_ORDEN_CONSTRUIR, { r, t }, yo->cash < firm_res[t]->setup_cost ? SIM_MOTIVO_FALTA_DINERO : 0, firm_res[t]->setup_cost);
	if( persona && u->mobile_type == UNIT_LAND && u->rank_id != RANK_KING )
		poner_con_blanco(SIM_ORDEN_ASENTAR, {}, 0);
	if( elegidas.size() == 1 )
	{
		poner(SIM_ORDEN_ASCENDER, { r });
		poner(SIM_ORDEN_DEGRADAR, { r });
	}
	poner(SIM_ORDEN_PREMIAR, {}, REWARD_COST*std::count_if(elegidas.begin(), elegidas.end(), [](int32_t e) {
		return clase_de(unit_array[e]) == UNIT_CLASS_HUMAN && unit_array[e]->race_id && unit_array[e]->rank_id != RANK_KING; }));		// los que premia la orden
	poner(SIM_ORDEN_VOLVER_AL_FUERTE, {});
	poner(SIM_ORDEN_DESBANDAR, {});

	if( u->is_own_spy() )
	{
		int avisa = spy_array[u->spy_recno]->notify_cloaked_nation_flag;
		poner(SIM_ORDEN_AVISAR_DESERCION, { !avisa }, 0, avisa);
		poner(SIM_ORDEN_DEJAR_DE_ESPIAR, {});
		for( int i = 0; i <= nation_array.size(); i++ )
			if( !i || (!nation_array.is_deleted(i) && (i == jugador() || yo->get_relation(i)->has_contact)) )
				poner(SIM_ORDEN_DISFRAZAR, { i }, 0, u->nation_recno);
	}
	if( clase_de(u) == UNIT_CLASS_GOD && ((UnitGod *) u)->god_id )
	{
		int dios = ((UnitGod *) u)->god_id;
		int m = u->hit_points >= god_res[dios]->power_pray_points ? 0 : SIM_MOTIVO_FALTAN_ORACIONES;
		if( god_res[dios]->can_cast_power )		// el vikingo lo usa ahí donde está: no tiene alcance
			poner_con_blanco(SIM_ORDEN_PODER_DIVINO, { r, 1 }, m, 0, dios != GOD_VIKING ? god_res[dios]->cast_power_range : 0);
		if( dios == GOD_VIKING )
			poner_con_blanco(SIM_ORDEN_PODER_DIVINO, { r, 2 }, m);
	}
	if( elegidas.size() > 1 )
		return;

	UnitInfo *info = unit_res[u->unit_id];
	bool caravana = clase_de(u) == UNIT_CLASS_CARAVAN, barco = clase_de(u) == UNIT_CLASS_SHIP;
	if( caravana || (barco && info->carry_goods_capacity) )
	{
		int cantidad;
		const SimParada *p = (const SimParada *) detalle_sacar(SIM_DETALLE_PARADA, 'u', r, &cantidad);
		for( int i = 1; i <= MAX_STOP_FOR_CARAVAN; i++ )
		{
			poner_con_blanco(SIM_ORDEN_PARADA, { r, i }, 0, 0, i <= cantidad ? p[i-1].edificio : 0);
			poner(SIM_ORDEN_QUITAR_PARADA, { r, i });
			for( int b = 0; b <= NO_PICK_UP && i <= cantidad; b++ )
				poner(SIM_ORDEN_CARGAR_EN_PARADA, { r, i, b }, 0, p[i-1].bienes >> b & 1);
		}
	}
	if( barco && info->carry_unit_capacity )
	{
		UnitMarine *b = (UnitMarine *) u;
		poner(SIM_ORDEN_COMERCIO_AUTOMATICO, { r, !b->auto_mode }, 0, b->auto_mode);
		poner(SIM_ORDEN_DESEMBARCAR, { r }, 0, b->unit_count, SIEMPRE);
		for( int i = 1; i <= b->unit_count; i++ )
			poner(SIM_ORDEN_DESEMBARCAR_A_UNO, { r, i }, 0, 0, SIEMPRE);
	}
}

static void de_espias(int lugar, int recno)
{
	for( int i = 1; i <= spy_array.size(); i++ )
	{
		if( spy_array.is_deleted(i) || spy_array[i]->true_nation_recno != jugador() || spy_array[i]->spy_place != lugar || spy_array[i]->spy_place_para != recno )
			continue;
		poner(SIM_ORDEN_SACAR_ESPIA, { i });
		poner(SIM_ORDEN_PREMIAR_ESPIA, { i }, REWARD_COST);
		poner(SIM_ORDEN_CAMBIAR_MISION, { i }, 0, spy_array[i]->action_mode);
		poner(SIM_ORDEN_TOMAR_CON_ESPIA, { i });
		poner(SIM_ORDEN_ASESINAR, { i });
		if( lugar == SPY_FIRM && !firm_array[recno]->own_firm() )
			poner_con_blanco(SIM_ORDEN_SOBORNAR, { recno, i }, 0);
	}
}

static void de_pueblo(Town *t)
{
	int r = t->town_recno;

	if( t->nation_recno != jugador() )
		poner(SIM_ORDEN_SUBVENCIONAR, { r }, t->population*IND_TOWN_GRANT_PER_PERSON);
	else
	{
		int cola[MAX_TRAINABLE_SKILL+1] = {};
		for( int i = 0; i < t->train_queue_count; i++ )
			cola[int(t->train_queue_skill_array[i])]++;
		for( int raza = 1; raza <= MAX_RACE; raza++ )
		{
			if( !t->race_pop_array[raza-1] )
				continue;
			poner(SIM_ORDEN_RECLUTAR, { r, raza });
			for( int o = 1; o <= MAX_TRAINABLE_SKILL && t->has_linked_own_camp; o++ )
				poner(SIM_ORDEN_ENTRENAR, { r, o, raza, 1 }, TRAIN_SKILL_COST, cola[o]);
		}
		for( int o = 1; o <= MAX_TRAINABLE_SKILL; o++ )
			poner(SIM_ORDEN_QUITAR_ENTRENAMIENTO, { r, o, 1 }, 0, cola[o]);
		poner(SIM_ORDEN_CANCELAR_ENTRENAMIENTO, { r });
		if( t->has_linked_own_camp )
		{
			poner(SIM_ORDEN_COBRAR_IMPUESTO, { r });
			poner(SIM_ORDEN_SUBVENCIONAR, { r }, t->population*TOWN_REWARD_PER_PERSON);
			poner_con_blanco(SIM_ORDEN_IMPUESTO_AUTOMATICO, { r }, 0, 0, t->auto_collect_tax_loyalty);
			poner_con_blanco(SIM_ORDEN_SUBVENCION_AUTOMATICA, { r }, 0, 0, t->auto_grant_loyalty);
		}
		if( t->town_network_recno )
			poner_con_blanco(SIM_ORDEN_MIGRAR, { r }, 0);
	}
	de_espias(SPY_TOWN, r);
}

// Todo lo que se fabrica ahí, con cuántos hay en la cola
static void de_fabrica(Firm *f, int que, const char *cola, int cuantos, int en_marcha)
{
	int r = f->firm_recno;
	for( int t = 1; t <= MAX_UNIT_TYPE; t++ )
	{
		if( unit_res[t]->unit_class != que || unit_res[t]->get_nation_tech_level(jugador()) <= 0 )
			continue;
		int hay = std::count(cola, cola+cuantos, t) + (en_marcha == t);
		poner(SIM_ORDEN_FABRICAR, { r, t, 1 }, unit_res[t]->build_cost, hay);
		poner(SIM_ORDEN_QUITAR_DE_LA_COLA, { r, t, 1 }, 0, hay);
	}
	poner(SIM_ORDEN_CANCELAR_FABRICACION, { r }, 0, en_marcha);
}

static void de_edificio(Firm *f)
{
	int r = f->firm_recno;

	if( f->own_firm() )
	{
		int costo = firm_res[f->firm_id]->setup_cost;
		poner(SIM_ORDEN_CANCELAR_OBRA, { r }, -costo/2);
		poner(SIM_ORDEN_VENDER, { r }, -(costo/2 * int(f->hit_points) / int(f->max_hit_points)));
		poner(SIM_ORDEN_DEMOLER, { r });
		poner(SIM_ORDEN_PEDIR_REPARACION, { r });
	}
	poner(SIM_ORDEN_SACAR_CONSTRUCTOR, { r });
	if( f->own_firm() && !f->under_construction )
	{
		poner(SIM_ORDEN_SACAR_JEFE, { r });
		for( int i = 1; i <= f->worker_count; i++ )
			poner(SIM_ORDEN_SACAR_TRABAJADOR, { r, i });
		poner(SIM_ORDEN_SACAR_TRABAJADORES, { r });
		for( int i = 0; i <= f->worker_count; i++ )
			poner(SIM_ORDEN_PREMIAR_EN_EDIFICIO, { r, i }, REWARD_COST);

		switch( f->firm_id )
		{
		case FIRM_CAMP:
			poner(SIM_ORDEN_PATRULLAR, { r });
			poner(SIM_ORDEN_DEFENDER, { r, !((FirmCamp *) f)->defense_flag }, 0, ((FirmCamp *) f)->defense_flag);
			break;
		case FIRM_BASE:
			poner(SIM_ORDEN_INVOCAR_DIOS, { r }, 0, 0, SIEMPRE);
			break;
		case FIRM_INN:
			for( int i = 1; i <= ((FirmInn *) f)->inn_unit_count; i++ )
				poner(SIM_ORDEN_CONTRATAR, { r, i }, ((FirmInn *) f)->inn_unit_array[i-1].hire_cost);
			break;
		case FIRM_MARKET:
			for( int i = 1; i <= MAX_MARKET_GOODS; i++ )
				poner(SIM_ORDEN_TIRAR_MERCADERIA, { r, i });
			poner(SIM_ORDEN_CAMBIAR_REPOSICION, { r }, 0, ((FirmMarket *) f)->restock_type);
			poner(SIM_ORDEN_CONTRATAR_CARAVANA, { r });
			break;
		case FIRM_RESEARCH:
			for( int t = 1; t <= tech_res.tech_count; t++ )
				if( tech_res[t]->can_research(jugador()) )
				{
					poner(SIM_ORDEN_INVESTIGAR, { r, t }, 0, ((FirmResearch *) f)->tech_id == t);
					poner(SIM_ORDEN_INVESTIGAR_EN_TODAS, { t });
				}
			break;
		case FIRM_FACTORY:
			for( int i = 1; i <= MAX_PRODUCT; i++ )
				poner(SIM_ORDEN_PRODUCIR, { r, i }, 0, ((FirmFactory *) f)->product_raw_id, SIEMPRE);
			poner(SIM_ORDEN_PRODUCIR_SOLA, { r, !((FirmFactory *) f)->auto_product }, 0, ((FirmFactory *) f)->auto_product);
			break;
		case FIRM_WAR_FACTORY:
			de_fabrica(f, UNIT_CLASS_WEAPON, ((FirmWar *) f)->build_queue_array, ((FirmWar *) f)->build_queue_count, ((FirmWar *) f)->build_unit_id);
			break;
		case FIRM_HARBOR:
		{
			FirmHarbor *p = (FirmHarbor *) f;
			de_fabrica(f, UNIT_CLASS_SHIP, p->build_queue_array, p->build_queue_count, p->build_unit_id);
			for( int i = 0; i < p->ship_count; i++ )
				poner(SIM_ORDEN_ZARPAR, { r, p->ship_recno_array[i] });
			break;
		}
		}
	}
	poner(SIM_ORDEN_TOMAR_EDIFICIO, { r });
	de_espias(SPY_FIRM, r);
}

static void de_reino(int r)
{
	for( int tema = 1; tema <= MAX_TALK_TYPE; tema++ )
	{
		int m = tema == TALK_SURRENDER ? SIM_MOTIVO_MAL_PEDIDA : puedo_hablar(r);		// para rendirse, su orden
		if( (m && m != SIM_MOTIVO_MUCHOS_MENSAJES) || !talk_res.can_send_msg(r, jugador(), tema) )
			continue;
		SinTocar aparte;
		if( preparar_dialogo(r, tema, 0, 0) )
			poner_con_blanco(SIM_ORDEN_PROPONER, { r, tema }, m);
		else
			acciones.push_back({ SIM_ORDEN_PROPONER, r, tema, 0, 0, 0, 0, m, 0, 0 });
	}
	int ataca = nation_array[jugador()]->get_relation(r)->should_attack;
	poner(SIM_ORDEN_ATACABLE, { r, !ataca }, 0, ataca);
	poner(SIM_ORDEN_RENDIRSE, { r });
}

const SimAccion *acciones_sacar(int clase, const int32_t *recnos, int cuantos, int32_t *cantidad)
{
	acciones.clear();
	elegidas.clear();
	if( jugador() && !nation_array.is_deleted(jugador()) && cuantos > 0 )
	{
		if( clase == 'u' )
		{
			for( int i = 0; i < cuantos; i++ )
				if( unidad(recnos[i]) && unit_array[recnos[i]]->is_visible() && unit_array[recnos[i]]->is_own() )
					elegidas.push_back(recnos[i]);
			if( !elegidas.empty() )
				de_unidades();
		}
		else if( foto_a_la_vista(clase, recnos[0]) )
		{
			if( clase == 'e' && edificio(recnos[0]) )
				de_edificio(firm_array[recnos[0]]);
			if( clase == 'p' && pueblo(recnos[0]) )
				de_pueblo(town_array[recnos[0]]);
			if( clase == 'r' && recnos[0] != jugador() )
				de_reino(recnos[0]);
		}
	}
	*cantidad = acciones.size();
	return acciones.data();
}

// ------------------------------------------------------------------ listas

#define SIM_CAMPO(nombre) + 1
#define SIM_DETALLE(plural, Tipo, X, con_clase) \
	static_assert(sizeof(Sim##Tipo) == sizeof(int32_t) * (0 SIM_CAMPOS_##X(SIM_CAMPO)), "un registro con huecos"); \
	static std::vector<Sim##Tipo> plural;
SIM_DETALLES(SIM_DETALLE)
#undef SIM_DETALLE
#undef SIM_CAMPO

static void sacar_trabajadores(int, int recno)
{
	Firm *f = edificio(recno);
	if( !f || !foto_a_la_vista('e', recno) || !f->should_show_info() )
		return;
	if( f->overseer_recno )
	{
		Unit *u = unit_array[f->overseer_recno];
		trabajadores.push_back({ 0, u->unit_id, u->name_id, u->race_id, u->rank_id, u->skill.skill_id, u->skill.skill_level, u->skill.combat_level,
			int(u->hit_points), u->max_hit_points, u->loyalty, meta_del_jefe(u, f), 0, espia_propio(u->spy_recno), 1 });
	}
	for( int i = 0; f->worker_array && i < f->worker_count; i++ )
	{
		Worker *w = f->worker_array + i;
		trabajadores.push_back({ i+1, w->unit_id, w->name_id, w->race_id, w->rank_id, w->skill_id, w->skill_level, w->combat_level,
			w->hit_points, w->max_hit_points(), lealtad_del_trabajador(w, f), meta_del_trabajador(w, f), w->town_recno, espia_propio(w->spy_recno), w->is_nation(recno, f->nation_recno) != 0 });
	}
}

static void sacar_razas(int, int recno)
{
	Town *t = pueblo(recno);
	if( !t || !foto_a_la_vista('p', recno) )
		return;
	for( int i = 0; i < MAX_RACE; i++ )
	{
		if( !t->race_pop_array[i] )
			continue;
		bool propia = t->nation_recno != 0;
		int contra = jugador() ? jugador()-1 : 0;
		int hay = propia ? t->race_loyalty_array[i] : t->race_resistance_array[i][contra];
		int meta = propia ? t->race_target_loyalty_array[i] : t->race_target_resistance_array[i][contra];
		if( !propia && (meta > hay || meta < 0) )		// put_race_rec: la resistencia sólo baja
			meta = hay;
		razas.push_back({ i+1, t->race_pop_array[i], t->jobless_race_pop_array[i], hay, meta });
	}
}

static void sacar_cola(int clase, int recno)
{
	if( clase == 'p' && pueblo(recno) && town_array[recno]->nation_recno == jugador() )
	{
		Town *t = town_array[recno];
		if( t->train_unit_recno )
		{
			Unit *u = unit_array[t->train_unit_recno];
			cola.push_back({ u->spy_recno && !u->skill.skill_id ? int(SKILL_SPYING) : u->skill.skill_id, u->race_id, 1 });
		}
		for( int i = 0; i < t->train_queue_count; i++ )
			cola.push_back({ t->train_queue_skill_array[i], t->train_queue_race_array[i], 0 });
	}
	if( clase == 'e' && edificio(recno) && firm_array[recno]->own_firm() )
	{
		Firm *f = firm_array[recno];
		int en_marcha = 0, cuantos = 0;
		const char *lista = NULL;
		if( f->firm_id == FIRM_WAR_FACTORY )
			en_marcha = ((FirmWar *) f)->build_unit_id, cuantos = ((FirmWar *) f)->build_queue_count, lista = ((FirmWar *) f)->build_queue_array;
		if( f->firm_id == FIRM_HARBOR )
			en_marcha = ((FirmHarbor *) f)->build_unit_id, cuantos = ((FirmHarbor *) f)->build_queue_count, lista = ((FirmHarbor *) f)->build_queue_array;
		if( en_marcha )
			cola.push_back({ en_marcha, 0, 1 });
		for( int i = 0; i < cuantos; i++ )
			cola.push_back({ lista[i], 0, 0 });
	}
}

static void sacar_contratables(int, int recno)
{
	Firm *f = edificio(recno);
	if( !f || !f->own_firm() || f->firm_id != FIRM_INN )
		return;
	for( int i = 0; i < ((FirmInn *) f)->inn_unit_count; i++ )
	{
		InnUnit &u = ((FirmInn *) f)->inn_unit_array[i];
		contratables.push_back({ i+1, u.unit_id, unit_res[u.unit_id]->race_id, u.skill.skill_id, u.skill.skill_level, u.skill.combat_level, u.hire_cost });
	}
}

static void sacar_paradas(int, int recno)
{
	Unit *u = unidad(recno);
	if( !u || !u->is_own() || (clase_de(u) != UNIT_CLASS_CARAVAN && clase_de(u) != UNIT_CLASS_SHIP) )
		return;
	for( int i = 0; i < MAX_STOP_FOR_CARAVAN; i++ )
	{
		TradeStop *p = clase_de(u) == UNIT_CLASS_CARAVAN ? (TradeStop *) &((UnitCaravan *) u)->stop_array[i] : &((UnitMarine *) u)->stop_array[i];
		int proxima = clase_de(u) == UNIT_CLASS_CARAVAN ? ((UnitCaravan *) u)->dest_stop_id : ((UnitMarine *) u)->dest_stop_id;
		if( !p->firm_recno )
			break;
		int bienes = p->pick_up_type == AUTO_PICK_UP ? 1 : p->pick_up_type == NO_PICK_UP ? 1 << NO_PICK_UP : 0;
		for( int b = 0; b < MAX_PICK_UP_GOODS; b++ )
			bienes |= (p->pick_up_array[b] != 0) << (b+1);
		int hay = 0;
		bool sigue = !firm_array.is_deleted(p->firm_recno) && firm_array[p->firm_recno]->loc_x1 == p->firm_loc_x1 && firm_array[p->firm_recno]->loc_y1 == p->firm_loc_y1;
		if( sigue )		// la cuenta del 2D, sobre una copia: de paso corrige lo que está elegido
		{
			char muestra[MAX_GOODS_SELECT_BUTTON];
			if( clase_de(u) == UNIT_CLASS_CARAVAN )
				CaravanStop(((UnitCaravan *) u)->stop_array[i]).update_pick_up(muestra);
			else
				ShipStop(((UnitMarine *) u)->stop_array[i]).update_pick_up(muestra);
			for( int b = 1; b <= MAX_PICK_UP_GOODS; b++ )
				hay |= (muestra[b] != 0) << b;
		}
		paradas.push_back({ i+1, sigue ? p->firm_recno : 0, bienes, hay, proxima == i+1 });
	}
}

int de_paso_por(int recno)
{
	Unit *u = unidad(recno);
	if( !u || !u->is_own() || u->is_visible() )
		return 0;
	TradeStop *p = NULL;
	if( clase_de(u) == UNIT_CLASS_CARAVAN && ((UnitCaravan *) u)->journey_status == INSIDE_FIRM )
		p = &((UnitCaravan *) u)->stop_array[std::max(int(((UnitCaravan *) u)->dest_stop_id), 1)-1];
	if( clase_de(u) == UNIT_CLASS_SHIP && u->unit_mode != UNIT_MODE_IN_HARBOR && ((UnitMarine *) u)->journey_status == INSIDE_FIRM )
		p = &((UnitMarine *) u)->stop_array[std::max(int(((UnitMarine *) u)->dest_stop_id), 1)-1];
	return p && p->firm_recno && !firm_array.is_deleted(p->firm_recno) ? p->firm_recno : 0;
}

static void sacar_a_bordo(int clase, int recno)
{
	const short *lista = NULL;
	int cuantos = 0;
	Unit *u = clase == 'u' ? unidad(recno) : NULL;
	Firm *f = clase == 'e' ? edificio(recno) : NULL;
	if( u && clase_de(u) == UNIT_CLASS_SHIP && u->is_own() )
		lista = ((UnitMarine *) u)->unit_recno_array, cuantos = ((UnitMarine *) u)->unit_count;
	if( f && f->own_firm() && f->firm_id == FIRM_HARBOR )
		lista = ((FirmHarbor *) f)->ship_recno_array, cuantos = ((FirmHarbor *) f)->ship_count;
	for( int i = 0; i < cuantos; i++ )
	{
		Unit *p = unit_array[lista[i]];
		a_bordo.push_back({ i+1, lista[i], p->unit_id, p->race_id, p->rank_id, p->skill.skill_id, p->skill.skill_level, p->skill.combat_level,
			int(p->hit_points), p->max_hit_points, p->loyalty });
	}
}

static void sacar_espias(int clase, int recno)
{
	for( int i = 1; i <= spy_array.size() && jugador(); i++ )
	{
		if( spy_array.is_deleted(i) || spy_array[i]->true_nation_recno != jugador() )
			continue;
		Spy *e = spy_array[i];
		int donde = e->spy_place == SPY_TOWN ? 'p' : e->spy_place == SPY_FIRM ? 'e' : 'u';
		if( !clase || (clase == donde && recno == e->spy_place_para) )
			espias.push_back({ i, donde, e->spy_place_para, e->race_id, e->name_id, e->spy_skill, e->spy_loyalty, e->cloaked_nation_recno, e->action_mode });
	}
}

// World::draw_link_line, con lo que el jugador ya descubrió
static void enlaces_de_una_obra(int tipo, int x, int y)
{
	if( tipo < 0 || tipo > MAX_FIRM_TYPE || tipo == FIRM_INN )
		return;
	int ancho = STD_TOWN_LOC_WIDTH, alto = STD_TOWN_LOC_HEIGHT;
	plantas.clear();
	plantas_de(plantas);
	for( const SimPlanta &p : plantas )
		if( p.tipo == tipo )
			ancho = p.ancho, alto = p.alto;
	int x2 = std::min(x+ancho, int(SIM_MAPA))-1, y2 = std::min(y+alto, int(SIM_MAPA))-1;
	bool meseta = world.get_loc((x+x2)/2, (y+y2)/2)->is_plateau() == 1;

	auto alcanza = [=](auto *otro, int distancia) {
		return misc.rects_distance(otro->loc_x1, otro->loc_y1, otro->loc_x2, otro->loc_y2, x, y, x2, y2) <= distancia
			&& (world.get_loc(otro->center_x, otro->center_y)->is_plateau() == 1) == meseta;
	};
	if( !tipo || firm_res[tipo]->is_linkable_to_town )
		for( int i = town_array.size(); i > 0; i-- )
			if( pueblo(i) && foto_a_la_vista('p', i) && alcanza(town_array[i], tipo ? EFFECTIVE_FIRM_TOWN_DISTANCE : EFFECTIVE_TOWN_TOWN_DISTANCE) )
				enlaces.push_back({ 'p', i, 1, 1, 0 });
	for( int i = firm_array.size(); i > 0; i-- )
		if( edificio(i) && foto_a_la_vista('e', i) && alcanza(firm_array[i], tipo ? EFFECTIVE_FIRM_FIRM_DISTANCE : EFFECTIVE_FIRM_TOWN_DISTANCE)
			 && (tipo ? firm_res[firm_array[i]->firm_id]->is_linkable_to_firm(tipo) : firm_res[firm_array[i]->firm_id]->is_linkable_to_town) )
			enlaces.push_back({ 'e', i, 1, 1, 0 });
}

static void sacar_enlaces(int clase, int recno)
{
	if( clase == 'f' && recno >= 0 )
		enlaces_de_una_obra(recno / (SIM_MAPA*SIM_MAPA), recno % SIM_MAPA, recno / SIM_MAPA % SIM_MAPA);
	if( clase == 'p' && pueblo(recno) && town_array[recno]->nation_recno == jugador() )
	{
		Town *t = town_array[recno];
		for( int i = 0; i < t->linked_firm_count; i++ )
			enlaces.push_back({ 'e', t->linked_firm_array[i], t->linked_firm_enable_array[i] & LINK_ED ? 1 : 0, t->linked_firm_enable_array[i] & LINK_DE ? 1 : 0,
				t->can_toggle_firm_link(t->linked_firm_array[i]) != 0 });
		for( int i = 0; i < t->linked_town_count; i++ )
			enlaces.push_back({ 'p', t->linked_town_array[i], t->linked_town_enable_array[i] & LINK_ED ? 1 : 0, t->linked_town_enable_array[i] & LINK_DE ? 1 : 0, 0 });
	}
	if( clase == 'e' && edificio(recno) && firm_array[recno]->own_firm() && firm_array[recno]->firm_id != FIRM_INN )
	{
		Firm *f = firm_array[recno];
		for( int i = 0; i < f->linked_firm_count; i++ )
			enlaces.push_back({ 'e', f->linked_firm_array[i], f->linked_firm_enable_array[i] & LINK_ED ? 1 : 0, f->linked_firm_enable_array[i] & LINK_DE ? 1 : 0,
				f->can_toggle_firm_link(f->linked_firm_array[i]) != 0 });
		for( int i = 0; i < f->linked_town_count; i++ )
			enlaces.push_back({ 'p', f->linked_town_array[i], f->linked_town_enable_array[i] & LINK_ED ? 1 : 0, f->linked_town_enable_array[i] & LINK_DE ? 1 : 0,
				f->can_toggle_town_link() != 0 });
	}
}

static void sacar_datos(int clase, int recno)
{
	datos_de(clase, recno, datos);
}

// Cualquier persona del reino puede (SIM_ORDEN_CORONAR). Los que están adentro de algo tienen que salir antes
static void sacar_herederos(int, int)
{
	if( !jugador() || nation_array.is_deleted(jugador()) || nation_array[jugador()]->king_unit_recno )
		return;
	for( int i = 1; i <= unit_array.size(); i++ )
	{
		Unit *u = unidad(i);
		if( !u || u->nation_recno != jugador() || !u->race_id || unit_res[u->unit_id]->unit_class != UNIT_CLASS_HUMAN || u->hit_points <= 0 )
			continue;
		bool en_edificio = u->unit_mode == UNIT_MODE_OVERSEE, en_barco = u->unit_mode == UNIT_MODE_ON_SHIP;
		if( !u->is_visible() && !en_edificio && !en_barco )
			continue;
		int donde = en_edificio || en_barco ? u->unit_mode_para : i;
		if( en_barco && !unit_array[donde]->is_visible() && unit_array[donde]->unit_mode == UNIT_MODE_IN_HARBOR )		// y el barco, en un puerto
			donde = unit_array[donde]->unit_mode_para, en_edificio = true;
		herederos.push_back({ i, en_edificio ? 'e' : 'u', donde, u->rank_id, u->skill.get_skill(SKILL_LEADING), u->race_id });
	}
	std::stable_sort(herederos.begin(), herederos.end(), [](const SimHeredero &a, const SimHeredero &b) {
		return a.rango != b.rango ? a.rango > b.rango : a.liderazgo > b.liderazgo;
	});
}

static void sacar_secretos(int, int espia)
{
	secretos_de_un_espia(espia, secretos);
}

static void sacar_peleas(int, int)
{
	enum { ZONA = 8 };		// WARPOINT_ZONE_SIZE, en OWARPT.cpp
	for( int y = 0; y < SIM_MAPA; y += ZONA )
		for( int x = 0; x < SIM_MAPA; x += ZONA )
		{
			int fuerza = war_point_array.get_ptr(x, y)->strength;
			bool visto = false;		// el 2D dibuja la cruz también en lo negro
			for( int k = 0; fuerza > 0 && k < ZONA*ZONA && !visto; k++ )
				visto = world.get_loc(x + k%ZONA, y + k/ZONA)->explored();
			if( visto )
				peleas.push_back({ x + ZONA/2, y + ZONA/2, std::max(1, fuerza >> 20) });
		}
}

static void sacar_plantas(int, int)
{
	plantas_de(plantas);
}

static bool espera_respuesta(int recno)
{
	return jugador() && !talk_res.is_talk_msg_deleted(recno) && talk_res.get_talk_msg(recno)->to_nation_recno == jugador() && talk_res.can_reply_talk_msg(recno);
}

static void sacar_mensajes(int, int)
{
	for( int i = talk_res.talk_msg_count(); i > 0; i-- )
	{
		if( !espera_respuesta(i) )
			continue;
		TalkMsg *m = talk_res.get_talk_msg(i);
		mensajes.push_back({ i, m->from_nation_recno, m->talk_id, m->talk_para1, m->talk_para2, m->date + 30 - info.game_date, m->can_accept() != 0 });
	}
}

// Los colores de reino que el 2D pinta en esa noticia, en su orden, y -1 si no hay: en una de diplomacia, el cuadrado de adelante, que es de quien
// habla o contesta (News::put); y después, los que van adentro del texto, al lado del nombre de cada reino
static void colores_de(News &n, int32_t color[2])
{
	SinTocar aparte;
	int hay = 0;
	color[0] = color[1] = -1;
	if( n.id == NEWS_DIPLOMACY )
	{
		TalkMsg *m = talk_res.get_talk_msg(n.short_para1);
		int reino = m->reply_type == REPLY_WAITING || m->reply_type == REPLY_NOT_NEEDED ? m->from_nation_recno : m->to_nation_recno;
		if( !nation_array.is_deleted(reino) )
			color[hay++] = nation_array[reino]->color_scheme_id;
	}
	for( const char *p = n.msg(); hay < 2 && (p = strstr(p, "@COL")); p += 4 )
		if( p[4] >= '1' && p[4] <= '0'+MAX_COLOR_SCHEME )
			color[hay++] = p[4]-'0';
}

static void sacar_noticias(int, int)
{
	for( int i = news_array.size(); i > 0; i-- )
	{
		News n = *news_array[i];		// una copia: is_loc_valid() la cambia
		if( n.id == NEWS_DIPLOMACY && talk_res.is_talk_msg_deleted(n.short_para1) )
			continue;
		bool lugar = n.is_loc_valid();
		int32_t color[2];
		colores_de(n, color);
		noticias.push_back({ i, n.id, date.year(n.news_date), date.month(n.news_date), date.day(n.news_date), info.game_date - n.news_date,
			color[0], color[1], lugar ? n.loc_x : -1, lugar ? n.loc_y : -1,
			n.id == NEWS_DIPLOMACY && espera_respuesta(n.short_para1) ? n.short_para1 : 0, n.is_major() != 0 });
	}
}

// UnitArray::draw_dot, con las mismas condiciones y los mismos extremos
static void sacar_tramos(int, int recno)
{
	Unit *u = unidad(recno);
	if( !u || !(config.show_unit_path & 2) || !u->is_visible() || u->is_shealth() || !(config.show_ai_info || !jugador() || u->is_nation(jugador())) )
		return;
	const int32_t orden = (int32_t)u->unit_group_id;
	const int32_t ataca = u->is_action_attack() ? 1 : 0;
	if( u->result_node_count && u->result_node_recno <= u->result_node_count )
	{
		if( u->cur_x_loc() != u->go_x_loc() || u->cur_y_loc() != u->go_y_loc() )
			tramos.push_back({ u->next_x_loc(), u->next_y_loc(), u->go_x_loc(), u->go_y_loc(), 0, orden, ataca });
		for( int i = u->result_node_recno; i < u->result_node_count; i++ )
		{
			ResultNode *n = u->result_node_array + i;
			tramos.push_back({ n[-1].node_x, n[-1].node_y, n[0].node_x, n[0].node_y, 0, orden, ataca });
		}
	}
	for( int i = 1; i < u->way_point_count; i++ )
	{
		ResultNode *n = u->way_point_array + i;
		tramos.push_back({ n[-1].node_x, n[-1].node_y, n[0].node_x, n[0].node_y, 1, orden, ataca });
	}
}

const void *detalle_sacar(int cual, int clase, int recno, int32_t *cantidad)
{
	*cantidad = 0;
	switch( cual )
	{
#define SIM_DETALLE(plural, Tipo, X, con_clase) \
	case SIM_DETALLE_##X: \
		plural.clear(); \
		sacar_##plural(clase, recno); \
		*cantidad = plural.size(); \
		return plural.data();
	SIM_DETALLES(SIM_DETALLE)
#undef SIM_DETALLE
	}
	return NULL;
}

// ------------------------------------------------------------------ elegir

static bool se_elige(Unit *u)
{
	return u && u->is_visible() && u->is_own() && !u->is_shealth();
}

const int32_t *unidades_en(int x1, int y1, int x2, int y2, int32_t *cantidad)
{
	static std::vector<int32_t> v;
	static const int capas[] = { UNIT_AIR, UNIT_LAND, UNIT_SEA };

	v.clear();
	*cantidad = 0;
	if( !jugador() )
		return NULL;
	for( int y = std::max(0, std::min(y1, y2)); y <= std::min(MAX_WORLD_Y_LOC-1, std::max(y1, y2)); y++ )
		for( int x = std::max(0, std::min(x1, x2)); x <= std::min(MAX_WORLD_X_LOC-1, std::max(x1, x2)); x++ )
			for( int c : capas )
			{
				Location *l = world.get_loc(x, y);
				Unit *u = l->has_unit(c) ? unidad(l->unit_recno(c)) : NULL;
				if( se_elige(u) && std::find(v.begin(), v.end(), u->sprite_recno) == v.end() )
					v.push_back(u->sprite_recno);
			}
	auto propia = [](int32_t r) { return unit_array[r]->nation_recno == jugador(); };
	if( std::any_of(v.begin(), v.end(), propia) )
		v.erase(std::remove_if(v.begin(), v.end(), [&](int32_t r) { return !propia(r); }), v.end());
	if( !v.empty() )
		std::iter_swap(v.begin(), std::find(v.begin(), v.end(), unidad_que_manda(v)));
	*cantidad = v.size();
	return v.data();
}

// Power::detect_select (OPOWER.cpp) con recallGroup
const int32_t *tropa_de(int recno, int32_t *cantidad)
{
	static std::vector<int32_t> v;
	Unit *una = unidad(recno);

	v.clear();
	*cantidad = 0;
	if( !jugador() || !se_elige(una) )
		return NULL;
	for( int r = 1; r <= unit_array.size(); r++ )
		if( r == recno || (una->team_id && se_elige(unidad(r)) && unit_array[r]->team_id == una->team_id) )
			v.push_back(r);
	std::iter_swap(v.begin(), std::find(v.begin(), v.end(), unidad_que_manda(v)));
	*cantidad = v.size();
	return v.data();
}

// Con las que el jugador no descubrió: ver SimApi::guaridas
const int32_t *las_guaridas(int32_t *cantidad)
{
	static std::vector<int32_t> v;

	v.clear();
	for( int i = 1; i <= firm_array.size(); i++ )
		if( !firm_array.is_deleted(i) && firm_array[i]->firm_id == FIRM_MONSTER )
			v.insert(v.end(), { firm_array[i]->firm_build_id, firm_array[i]->loc_x1, firm_array[i]->loc_y1 });
	*cantidad = v.size();
	return v.data();
}

int32_t la_que_manda(const int32_t *recnos, int cuantos)
{
	std::vector<int32_t> v;
	for( int i = 0; i < cuantos; i++ )
		if( unidad(recnos[i]) && unit_array[recnos[i]]->is_visible() && unit_array[recnos[i]]->is_own() )
			v.push_back(recnos[i]);
	return v.empty() ? 0 : unidad_que_manda(v);
}

const uint8_t *lugares_para(int recno, int tipo)
{
	static uint8_t mapa[SIM_MAPA*SIM_MAPA];
	Unit *u = unidad(recno);

	memset(mapa, 0, sizeof(mapa));
	if( !u || !u->is_visible() || !u->is_own() || tipo < 0 || tipo > MAX_FIRM_TYPE )
		return mapa;
	for( int y = 0; y < SIM_MAPA; y++ )
		for( int x = 0; x < SIM_MAPA; x++ )
			if( !lugar_para(u, tipo, x, y) )
				mapa[y*SIM_MAPA+x] = tipo ? world.can_build_firm(x, y, tipo, recno) : 1;
	return mapa;
}

// ------------------------------------------------------------------ textos

// En UTF-8 y sin las marcas "@COL3" con las que el 2D pinta el color de un reino: el 3D lo sabe por otro lado
std::string texto_limpio(const char *s)
{
	std::string t = s ? s : "";
	for( size_t i; (i = t.find("@COL")) != std::string::npos; )
	{
		t.erase(i, 5);
		bool antes = !i || t[i-1] == ' ' || t[i-1] == '\n';		// que no queden dos espacios, ni uno suelto antes de una coma
		while( antes && t[i] == ' ' )
			t.erase(i, 1);
		while( i > 1 && t[i-1] == ' ' && t[i-2] == ' ' )		// la marca ya trae su espacio, y el catálogo puede poner otro
			t.erase(--i, 1);
		if( antes && i && (i == t.size() || strchr(",.;:!?)", t[i])) )
			t.erase(i-1, 1);
	}
	size_t largo = t.size();
	t.resize(largo*2+2);
	latin_to_utf8(&t[0], largo*2+1);
	return t.c_str();
}

// Lo que dice otro reino: ahí el juego no pone la marca del color, y donde el catálogo la separa con un espacio quedan dos, o uno antes del punto
std::string texto_de_reino(const char *s)
{
	std::string t = texto_limpio(s);
	for( size_t i = 1; i < t.size(); i++ )
		while( i < t.size() && t[i-1] == ' ' && strchr(" .,", t[i]) )
			t.erase(i-1, 1);
	return t;
}

std::string texto_de(int clase, int cual)
{
	SinTocar aparte;

	switch( clase )
	{
	case 'a':
	case 'i':
		return nombre_con_nivel(clase, cual);
	case 't':
		return cual >= 1 && cual <= MAX_UNIT_TYPE ? texto_limpio(_(unit_res[cual]->name)) : "";
	case 'f':
		return cual >= 1 && cual <= MAX_FIRM_TYPE ? texto_limpio(_(firm_res[cual]->name)) : "";
	case 'x':
		return cual >= 1 && cual <= tech_res.tech_count ? texto_limpio(tech_res[cual]->tech_des()) : "";
	case 'z':
		return cual >= 1 && cual <= MAX_RACE ? texto_limpio(_(race_res[cual]->name)) : "";
	case 'h':
		return cual >= 1 && cual <= MAX_SKILL ? texto_limpio(_(Skill::skill_str_array[cual-1])) : "";
	case 'o':
		return cual >= 0 && cual <= MAX_SKILL ? texto_limpio(quien_sabe(cual)) : "";
	case 'm':
	{
		if( !espera_respuesta(cual) )
			return "";
		std::string uno = texto_de_reino(talk_res.get_talk_msg(cual)->msg_str(jugador()));		// los dos renglones de TalkRes::set_reply_choices
		std::string dos = texto_de_reino(talk_res.get_talk_msg(cual)->msg_str(jugador(), 0, 1));
		return uno == dos ? uno : uno + "\n" + dos;
	}
	case 'n':
	{
		if( cual < 1 || cual > news_array.size() )
			return "";
		News n = *news_array[cual];
		return n.id == NEWS_DIPLOMACY && talk_res.is_talk_msg_deleted(n.short_para1) ? "" : texto_de_reino(n.msg());
	}
	}
	return "";
}

std::string texto_dialogo(int reino, int tema, int dato1)
{
	if( !jugador() || puedo_hablar(reino) || tema < 0 || tema > MAX_TALK_TYPE || (tema && !talk_res.can_send_msg(reino, jugador(), tema)) )
		return "";
	SinTocar aparte;
	bool falta = preparar_dialogo(reino, tema, 0, 0);
	if( tema && dato1 )
		falta = falta && ofrecida(dato1) && preparar_dialogo(reino, tema, dato1, 0);
	if( !falta )
		return "";
	std::string s = texto_de_reino(talk_res.choice_question);
	if( talk_res.choice_question_second_line )
		s += " " + texto_de_reino(talk_res.choice_question_second_line);
	for( int i = 0; i < talk_res.talk_choice_count; i++ )
	{
		TalkChoice &o = talk_res.talk_choice_array[i];
		if( o.para && (tema || o.para != TALK_SURRENDER) )		// 0 es "Cancelar"
			s += "\n" + std::to_string(o.para) + "\t" + texto_de_reino(o.str);
	}
	return s;
}
