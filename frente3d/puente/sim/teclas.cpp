// Lo que en el 2D hacen las teclas y no es una orden: los grupos de unidades (OGRPSEL) e ir a algo (OSYS.cpp, locate_*, SiteArray::go_to_a_raw_site y
// los disp_next). Las vueltas son las del 2D; acá no se elige nada: se dice a qué va. GPL-3.0-or-later.
#include "interno.h"

#include <ALL.h>
#include <OF_HARB.h>
#include <OFIRM.h>
#include <OGRPSEL.h>
#include <ONATION.h>
#include <OSITE.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OUNITRES.h>
#include <OWORLD.h>

#include <functional>
#include <set>

static int jugador()
{
	return nation_array.player_recno;
}

int grupo_de(Unit *u)
{
	return jugador() && u->nation_recno == jugador() ? u->group_select_id : 0;
}

// GroupSelect::group_units
int32_t agrupar_a(int grupo, const int32_t *recnos, int cuantos)
{
	auto es_del_jugador = [](int i) {
		return i >= 1 && i <= unit_array.size() && !unit_array.is_deleted(i) && unit_array[i]->nation_recno == jugador();
	};
	if( !jugador() || grupo < 1 || grupo > MAX_SELECT_GROUP_NUM || cuantos < 1 || !es_del_jugador(recnos[0]) )
		return 0;
	std::set<int32_t> elegidas(recnos, recnos + cuantos);
	int quedan = 0;
	for( int i = 1; i <= unit_array.size(); i++ )
	{
		if( !es_del_jugador(i) )
			continue;
		if( elegidas.count(i) )
			unit_array[i]->group_select_id = grupo, quedan++;
		else if( unit_array[i]->group_select_id == grupo )
			unit_array[i]->group_select_id = 0;
	}
	return quedan;
}

// ------------------------------------------------------------------ ir a

static SimBuscado aca(int clase, int recno, int x, int y, int quien = 0)
{
	return { clase, recno, x, y, quien };
}

// Lo que World::go_loc deja elegido en ese casillero, si el jugador lo ve
static SimBuscado en(int x, int y, int quien = 0)
{
	Location *l = world.get_loc(x, y);
	int movil;
	if( l->has_any_unit() && foto_a_la_vista('u', l->get_any_unit(movil)) )
		return aca('u', l->get_any_unit(movil), x, y, quien);
	if( l->is_firm() && foto_a_la_vista('e', l->firm_recno()) )
		return aca('e', l->firm_recno(), x, y, quien);
	if( l->is_town() && foto_a_la_vista('p', l->town_recno()) )
		return aca('p', l->town_recno(), x, y, quien);
	return l->has_site() && l->explored() ? aca('s', l->site_recno(), x, y, quien) : aca(0, 0, x, y, quien);
}

// Una vuelta entera por una lista, desde el que sigue a "desde": el primero que sirve. Al final, si nadie más sirve, el mismo del que se salió
static bool vuelta(int cuantos, int desde, int hacia, const std::function<bool(int)> &sirve)
{
	int i = desde < 0 || desde > cuantos ? 0 : desde;
	for( int k = 0; k < cuantos; k++ )
	{
		i += hacia;
		i = i > cuantos ? 1 : i < 1 ? cuantos : i;
		if( sirve(i) )
			return true;
	}
	return false;
}

// Una unidad, donde esté: a la vista, adentro de un edificio o en un barco
static bool donde_esta(int i, SimBuscado &b)
{
	short x, y;
	Unit *u = unit_array[i];
	if( !u->get_cur_loc(x, y) )
		return false;
	b = foto_a_la_vista('u', i) ? aca('u', i, x, y, i) : en(x, y, i);
	return true;
}

static bool rey_o_general(int rango, int clase, int recno, int desde, SimBuscado &b)
{
	if( !desde && clase == 'u' )
		desde = recno;
	else if( !desde && clase == 'e' && rango != RANK_KING && foto_a_la_vista('e', recno) && (firm_array[recno]->firm_id == FIRM_CAMP || firm_array[recno]->firm_id == FIRM_BASE)
		 && firm_array[recno]->nation_recno == jugador() )
		desde = firm_array[recno]->overseer_recno;
	return vuelta(unit_array.size(), desde, 1, [&](int i) {
		return !unit_array.is_deleted(i) && unit_array[i]->nation_recno == jugador() && unit_array[i]->rank_id == rango && donde_esta(i, b);
	});
}

static bool espia_suelto(int desde, SimBuscado &b)
{
	return vuelta(unit_array.size(), desde, 1, [&](int i) {
		return !unit_array.is_deleted(i) && unit_array[i]->true_nation_recno() == jugador() && unit_array[i]->spy_recno && unit_array[i]->is_visible() && donde_esta(i, b);
	});
}

// Los que navegan, y los puertos que tienen alguno adentro. Primero otro de lo mismo que está elegido
static bool barco(int clase, int recno, SimBuscado &b)
{
	int elegido = clase == 'u' ? recno : 0, puerto = clase == 'e' ? recno : 0;
	auto navegando = [&] {
		return vuelta(unit_array.size(), elegido, 1, [&](int i) {
			return i != elegido && !unit_array.is_deleted(i) && unit_array[i]->is_visible() && unit_array[i]->nation_recno == jugador()
				&& unit_res[unit_array[i]->unit_id]->unit_class == UNIT_CLASS_SHIP && donde_esta(i, b);
		});
	};
	auto en_un_puerto = [&] {
		return vuelta(firm_array.size(), puerto, 1, [&](int i) {
			if( i == puerto || firm_array.is_deleted(i) || firm_array[i]->firm_id != FIRM_HARBOR || firm_array[i]->nation_recno != jugador() || !((FirmHarbor *) firm_array[i])->ship_count )
				return false;
			b = aca('e', i, firm_array[i]->center_x, firm_array[i]->center_y);
			return true;
		});
	};
	return puerto ? en_un_puerto() || navegando() : navegando() || en_un_puerto();
}

static bool fuerte(int clase, int recno, SimBuscado &b)
{
	return vuelta(firm_array.size(), clase == 'e' ? recno : 0, 1, [&](int i) {
		if( firm_array.is_deleted(i) || firm_array[i]->nation_recno != jugador() || firm_array[i]->firm_id != FIRM_CAMP )
			return false;
		b = aca('e', i, firm_array[i]->center_x, firm_array[i]->center_y);
		return true;
	});
}

static bool yacimiento(int clase, int recno, SimBuscado &b)
{
	auto explorado = [](int i) { return !site_array.is_deleted(i) && world.get_loc(site_array[i]->map_x_loc, site_array[i]->map_y_loc)->explored(); };
	auto ir = [&](int i) { b = en(site_array[i]->map_x_loc, site_array[i]->map_y_loc); return true; };
	if( vuelta(site_array.size(), clase == 's' ? recno : 0, 1, [&](int i) { return explorado(i) && !site_array[i]->has_mine && ir(i); }) )
		return true;
	int desde = 1;			// las que ya tienen mina: la que sigue a la elegida
	if( clase == 'e' && foto_a_la_vista('e', recno) && firm_array[recno]->firm_id == FIRM_MINE )
		for( int i = site_array.size(); i > 0; i-- )
			if( !site_array.is_deleted(i) && site_array[i]->map_x_loc >= firm_array[recno]->loc_x1 && site_array[i]->map_x_loc <= firm_array[recno]->loc_x2
				 && site_array[i]->map_y_loc >= firm_array[recno]->loc_y1 && site_array[i]->map_y_loc <= firm_array[recno]->loc_y2 )
				desde = i;
	return vuelta(site_array.size(), desde, 1, [&](int i) { return explorado(i) && ir(i); });
}

// UnitArray, FirmArray, TownArray y SiteArray::disp_next. Lo que está en la niebla no se dice, y el 2D sí va
static bool parecido(int que, int clase, int recno, SimBuscado &b)
{
	int hacia = que == '+' || que == '>' ? 1 : -1;
	bool del_mismo = que == '>' || que == '<';
	if( clase != 's' && !foto_a_la_vista(clase, recno) )
		return false;
	switch( clase )
	{
	case 'u':
		return vuelta(unit_array.size(), recno, hacia, [&](int i) {
			Unit *u = unit_array.is_deleted(i) ? NULL : unit_array[i], *este = unit_array[recno];
			if( !u || i == recno || !foto_a_la_vista('u', i) || (del_mismo && u->nation_recno != este->nation_recno)
				 || unit_res[u->unit_id]->unit_class != unit_res[este->unit_id]->unit_class )
				return false;
			b = aca('u', i, u->cur_x_loc(), u->cur_y_loc(), i);
			return true;
		});
	case 'e':
		return vuelta(firm_array.size(), recno, hacia, [&](int i) {
			Firm *f = firm_array.is_deleted(i) ? NULL : firm_array[i], *este = firm_array[recno];
			if( !f || i == recno || !foto_a_la_vista('e', i) || (del_mismo && f->nation_recno != este->nation_recno) || f->firm_id != este->firm_id )
				return false;
			b = aca('e', i, f->center_x, f->center_y);
			return true;
		});
	case 'p':
		return vuelta(town_array.size(), recno, hacia, [&](int i) {
			Town *t = town_array.is_deleted(i) ? NULL : town_array[i], *este = town_array[recno];
			if( !t || i == recno || !foto_a_la_vista('p', i) || (del_mismo && t->nation_recno != este->nation_recno) )
				return false;
			b = aca('p', i, t->center_x, t->center_y);
			return true;
		});
	case 's':
		if( recno < 1 || recno > site_array.size() || site_array.is_deleted(recno) )
			return false;
		return vuelta(site_array.size(), recno, hacia, [&](int i) {
			Site *s = site_array.is_deleted(i) ? NULL : site_array[i];
			if( !s || i == recno || s->site_type != site_array[recno]->site_type || !world.get_loc(s->map_x_loc, s->map_y_loc)->explored() )
				return false;
			b = aca('s', i, s->map_x_loc, s->map_y_loc);
			return true;
		});
	}
	return false;
}

const SimBuscado *buscado(int que, int clase, int recno, int desde)
{
	static SimBuscado b;
	bool hay = false;
	if( que != '+' && que != '-' && que != 'J' && !jugador() )
		return NULL;
	switch( que )
	{
	case 'K': hay = rey_o_general(RANK_KING, clase, recno, desde, b); break;
	case 'G': hay = rey_o_general(RANK_GENERAL, clase, recno, desde, b); break;
	case 'Y': hay = espia_suelto(desde ? desde : clase == 'u' ? recno : 0, b); break;
	case 'H': hay = barco(clase, recno, b); break;
	case 'F': hay = fuerte(clase, recno, b); break;
	case 'J': hay = yacimiento(clase, recno, b); break;
	case '+': case '-': case '>': case '<': hay = parecido(que, clase, recno, b); break;
	}
	return hay ? &b : NULL;
}
