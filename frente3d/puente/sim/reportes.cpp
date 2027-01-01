// Los ocho reportes del 2D (F1 a F8), el registro diplomático y el final de la partida, como renglones de texto: ver SimApi::reporte. GPL-3.0-or-later.
//
// Sólo lee. Cada función sigue a la que copia (OR_NAT, OR_TOWN, OR_ECO, OR_TRADE, OR_MIL, OR_TECH, OR_SPY, OR_RANK y OGAMEND), con sus mismas
// condiciones, su orden y su formato. "./sk probar puente" los compara, texto por texto, con lo que escribe el 2D.
#include "interno.h"

#include <ALL.h>
#include <gettext.h>
#include <OCONFIG.h>
#include <ODATE.h>
#include <ODYNARR.h>
#include <OFIRM.h>
#include <OFIRMRES.h>
#include <OF_FACT.h>
#include <OF_HARB.h>
#include <OF_MARK.h>
#include <OF_MINE.h>
#include <OFILE.h>
#include <OGAME.h>
#include <OGAMHALL.h>
#include <OINFO.h>
#include <OMISC.h>
#include <ONATION.h>
#include <ORACERES.h>
#include <OSKILL.h>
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

static std::string s;

static int quien;		// de quién es el reporte (en el 2D, Info::viewing_nation_recno): del jugador, o de aquél a quien le mira los secretos

static int jugador()
{
	return nation_array.player_recno;
}

static void celda(const std::string &que)
{
	s += "\t" + que;
}

static void celda(const char *que)
{
	std::string t = texto_limpio(que);
	for( char &c : t )
		if( c == '\n' || c == '\t' )
			c = ' ';
	celda(t);
}

static std::string cuenta(int n)		// como lo escribe el 2D en medio de un texto: con los miles separados
{
	return misc.format(n);
}

static void numero(int n, int formato = 1)		// 2: plata
{
	celda(misc.format(n, formato));
}

static void con_numero(const char *formato, int n)		// "Total Villages: %s"
{
	char t[300];
	snprintf(t, sizeof(t), _(formato), misc.format(n));
	celda(t);
}

static void con_nombre(const char *formato, int reino)
{
	char t[300];
	snprintf(t, sizeof(t), _(formato), nation_array[reino]->king_name(1));
	celda(t);
}

static std::string icono(char que, int cual)
{
	return std::string("\x01") + que + std::to_string(cual) + "\x01";
}

static void renglon(const char *tipo)
{
	s += s.empty() ? tipo : std::string("\n") + tipo;
}

static void tabla(std::initializer_list<const char *> titulos)		// "<" a la izquierda, ">" a la derecha
{
	renglon("#");
	for( const char *t : titulos )
		celda(std::string(1, *t) + texto_limpio(t+1));
}

static void fila(char clase = 0, int recno = 0)
{
	renglon("+");
	celda(clase ? clase + std::to_string(recno) : std::string("-"));
}

// Adentro de un fuerte, de una obra o de un barco no se la ve: va el lugar donde está
static void fila_de_unidad(int recno)
{
	Unit *u = unit_array[recno];
	if( u->unit_mode == UNIT_MODE_OVERSEE || u->unit_mode == UNIT_MODE_CONSTRUCT )
		fila('e', u->unit_mode_para);
	else
		fila('u', u->unit_mode == UNIT_MODE_ON_SHIP ? u->unit_mode_para : recno);
}

static std::string titulo(char lado, const char *texto)
{
	return lado + std::string(texto);
}
#define IZQ(texto) titulo('<', texto).c_str()
#define DER(texto) titulo('>', texto).c_str()

static bool conocido(int reino)
{
	return reino == quien || !quien || nation_array[quien]->get_relation(reino)->has_contact;
}

static bool esta(int reino)
{
	return reino >= 1 && reino <= nation_array.size() && !nation_array.is_deleted(reino) && conocido(reino);
}

// ------------------------------------------------------------------ 1, reinos

static void reinos(int elegido)
{
	Nation *yo = nation_array[quien];

	tabla({ IZQ(_("Kingdom")), DER(_("Reputation")), IZQ(_("Status")), IZQ(_("Allow Attack")), IZQ(pgettext("Column", "Trade Treaty")), DER(_("Trade Amount")) });
	for( int i = 1; i <= nation_array.size(); i++ )
	{
		if( !esta(i) )
			continue;
		NationRelation *r = yo->get_relation(i);
		fila('r', i);
		celda(icono('c', i) + texto_limpio(nation_array[i]->nation_name()));
		numero((int) nation_array[i]->reputation);
		if( i == quien )
			continue;
		celda(r->status_str());
		celda(r->should_attack ? _("Yes") : _("No"));
		celda(r->trade_treaty ? _("Yes") : _("No"));
		numero((int) yo->total_year_trade(i), 2);
	}

	Nation *n = nation_array[elegido];
	tabla({ "<", "<" });
	if( elegido == quien )
	{
		fila();
		celda(_("Your Food"));
		celda(n->food_str());
		fila();
		celda(_("Your Treasure"));
		celda((std::string("$") + n->cash_str()).c_str());
		fila();
		celda(_("Your Continuous Peace Time"));
		celda(n->peace_duration_str());
		return;
	}
	NationRelation *r = yo->get_relation(elegido);
	fila();
	con_nombre("Your Yearly Import from %s's Kingdom", elegido);
	numero((int) r->import_365days(IMPORT_TOTAL), 2);
	fila();
	con_nombre("Your Yearly Export to %s's Kingdom", elegido);
	numero((int) n->get_relation(quien)->import_365days(IMPORT_TOTAL), 2);
	fila();
	con_nombre("Continuous Peace Time of %s's Kingdom", elegido);
	celda(n->peace_duration_str());
	fila();
	celda(r->duration_of_status_str());
	celda(r->status_duration_str());
	fila();
	con_nombre("Allow Your Units to Attack %s's Kingdom", elegido);
	celda(r->should_attack ? _("Yes") : _("No"));
	if( r->status == NATION_ALLIANCE )
	{
		fila();
		con_nombre("%s's Kingdom's Treasure", elegido);
		numero((int) n->cash, 2);
		fila();
		con_nombre("%s's Kingdom's Food", elegido);
		numero((int) n->food, 1);
	}

	char t[300];
	snprintf(t, sizeof(t), _("%s's Kingdom's Diplomatic Status with Other Kingdoms:"), n->king_name(1));
	tabla({ IZQ(t), "<", "<", ">" });
	for( int i = 1; i <= nation_array.size(); i++ )
	{
		if( nation_array.is_deleted(i) || i == elegido || i == quien )
			continue;
		fila();
		celda(icono('c', i) + texto_limpio(nation_array[i]->nation_name()));
		celda(n->get_relation(i)->status_str());
		if( n->get_relation(i)->trade_treaty )
		{
			celda(_("Trade Treaty"));
			numero((int) n->total_year_trade(i), 2);
		}
	}
}

static int ordenar_cartas(const void *a, const void *b)		// como sort_talk_msg
{
	const TalkMsgDisp *x = (const TalkMsgDisp *) a, *y = (const TalkMsgDisp *) b;
	return x->recno == y->recno ? (y->is_reply ? 1 : -1) : y->date - x->date;
}

static void cartas(int reino)
{
	DynArray lista(sizeof(TalkMsgDisp));

	for( int i = 1; i <= talk_res.talk_msg_count(); i++ )
	{
		if( talk_res.is_talk_msg_deleted(i) )
			continue;
		TalkMsg *m = talk_res.get_talk_msg(i);
		bool con_ese = m->from_nation_recno == reino || m->to_nation_recno == reino;
		if( !m->is_valid_to_disp() || !con_ese || (m->from_nation_recno != quien && m->to_nation_recno != quien) )
			continue;
		TalkMsgDisp una = { short(i), m->date, 0 }, otra = { short(i), m->reply_date, 1 };
		lista.linkin(&una);
		if( m->reply_date )
			lista.linkin(&otra);
	}
	if( lista.size() )
		lista.quick_sort(ordenar_cartas);

	tabla({ "<", "<" });
	for( int i = 1; i <= lista.size(); i++ )
	{
		TalkMsgDisp d = *(TalkMsgDisp *) lista.get(i);
		TalkMsg *m = talk_res.get_talk_msg(d.recno);
		bool mia = (m->from_nation_recno == quien) != (d.is_reply != 0);
		char t[300];
		snprintf(t, sizeof(t), mia ? _("To%s on %s :") : _("From%s on %s :"), (" " + icono('c', m->from_nation_recno == quien ? m->to_nation_recno : m->from_nation_recno)).c_str(), date.date_str(d.is_reply ? m->reply_date : m->date));
		fila();
		celda(t);
		celda(texto_de_reino(m->msg_str(quien, d.is_reply)));
	}
}

// ------------------------------------------------------------------ 2, pueblos y edificios

static void pueblos()
{
	int gente = 0, campesinos = 0, cuantos = 0;

	tabla({ IZQ(_("Village")), DER(_("Villagers")), DER(pgettext("Column", "Peasants")), DER(pgettext("Column", "Loyalty")), IZQ(_("Races")) });
	for( int i = 1; i <= town_array.size(); i++ )
	{
		if( town_array.is_deleted(i) || town_array[i]->nation_recno != quien )
			continue;
		Town *t = town_array[i];
		cuantos++;
		gente += t->population;
		campesinos += t->jobless_population;
		fila('p', i);
		celda(t->town_name());
		numero(t->population);
		numero(t->jobless_population);
		numero(t->average_loyalty());
		std::string razas;
		for( int r = 0; r < MAX_RACE; r++ )
			if( t->race_pop_array[r] > 0 )
				razas += icono('z', r+1);
		celda(razas);
	}
	renglon(":");
	con_numero("Total Villages: %s", cuantos);
	con_numero("Total Villagers: %s", gente);
	con_numero("Total Peasants: %s", campesinos);
	Nation *yo = nation_array[quien];
	renglon(":");
	con_numero("Total Other Human Units: %s", yo->total_human_count);
	con_numero("Total Population: %s", yo->total_population + yo->total_human_count);

	int ingreso[MAX_FIRM_TYPE] = {}, ingresos = 0, costos = 0, edificios = 0;
	for( int i = firm_array.size(); i > 0; i-- )
	{
		if( firm_array.is_deleted(i) || firm_array[i]->nation_recno != quien )
			continue;
		int este = (int) firm_array[i]->income_365days();
		if( este > 0 )
		{
			ingreso[firm_array[i]->firm_id-1] += este;
			ingresos += este;
		}
	}
	tabla({ IZQ(_("Structure")), DER(_("Unit Cost")), DER(_("No. of Structures")), DER(_("Yearly Expense")), DER(pgettext("Column", "Yearly Income")) });
	for( int f = 1; f <= MAX_FIRM_TYPE; f++ )
	{
		int hay = firm_res[f]->nation_firm_count_array[quien-1];
		costos += firm_res[f]->year_cost * hay;
		edificios += hay;
		if( !hay )
			continue;
		fila();
		celda(_(firm_res[f]->name));
		numero(firm_res[f]->year_cost, 2);
		numero(hay);
		numero(firm_res[f]->year_cost * hay, 2);
		numero(ingreso[f-1], 2);
	}
	renglon("=");
	celda(pgettext("Column", "Total"));
	celda("");
	numero(edificios);
	numero(costos, 2);
	numero(ingresos, 2);
}

// ------------------------------------------------------------------ 3, economía

static void economia()
{
	static const char *entradas[INCOME_TYPE_COUNT] = { "Sale of Goods", "Exports", "Taxes", "Recovered Treasure", "Worker Income", "Sale of Buildings",
		"Aid/Tribute from Other Kingdoms", "Cheating" };
	static const char *salidas[EXPENSE_TYPE_COUNT] = { "General Costs", "Spy Costs", "Other Mobile Human Unit Costs", "Caravan Costs", "Weapons Costs", "Ship Costs",
		"Buildings Costs", "Training Units", "Hiring Units", "Honoring Units", "Foreign Worker Salaries", "Grants to Your Villagers", "Grants to Other Villagers",
		"Imports", "Aid/Tribute to Other Kingdoms", "Bribes" };
	Nation *yo = nation_array[quien];
	float entra = 0, sale = 0;		// float y en este orden: así redondea el 2D

	tabla({ IZQ(_("Income Item")), DER(_("Yearly Income")) });
	for( int i = 0; i < INCOME_TYPE_COUNT; i++ )
	{
		entra += yo->income_365days(i);
		if( i == INCOME_CHEAT && (yo->income_365days(i) <= 0 || quien != jugador()) )		// de otro, el 2D no lo dice
			continue;
		fila();
		celda(_(entradas[i]));
		numero((int) yo->income_365days(i), 2);
	}
	renglon("=");
	celda(_("Total Yearly Income"));
	numero((int) entra, 2);

	tabla({ IZQ(_("Expense Item")), DER(_("Yearly Expense")) });
	for( int i = 0; i < EXPENSE_TYPE_COUNT; i++ )
	{
		sale += yo->expense_365days(i);
		fila();
		celda(_(salidas[i]));
		numero((int) yo->expense_365days(i), 2);
	}
	renglon("=");
	celda(_("Total Yearly Expenses"));
	numero((int) sale, 2);
	tabla({ "<", ">" });
	renglon("=");
	celda(_("Yearly Balance"));
	numero((int) (entra-sale), 2);
}

// ------------------------------------------------------------------ 4, comercio

enum { MERCADOS, FABRICAS, MINAS, TODOS };

static int cerca_x, cerca_y;
static bool por_cercania;

static int ordenar_edificios(const void *a, const void *b)		// como sort_firm
{
	Firm *x = firm_array[*(const short *) a], *y = firm_array[*(const short *) b];
	if( por_cercania )
		return misc.points_distance(cerca_x, cerca_y, x->center_x, x->center_y) - misc.points_distance(cerca_x, cerca_y, y->center_x, y->center_y);
	return strcmp(x->firm_name(), y->firm_name());
}

static int ordenar_unidades(const void *a, const void *b)		// como sort_unit
{
	return unit_array[*(const short *) a]->name_id - unit_array[*(const short *) b]->name_id;
}

static bool vende(FirmMarket *f, char *levanta, int tipo)		// si hay algo que levantar en ese mercado
{
	for( int j = 0; j < MAX_MARKET_GOODS; j++ )
	{
		MarketGoods &g = f->market_goods_array[j];
		int bien = g.raw_id ? g.raw_id : g.product_raw_id ? g.product_raw_id + MAX_RAW : 0;
		if( bien && (g.stock_qty || g.sales_365days()) && (levanta[bien-1] || tipo == AUTO_PICK_UP) )
			return true;
	}
	return false;
}

static bool caravana_ociosa(UnitCaravan *u)		// como is_caravan_route_idle
{
	int paradas = 0, cargan = 0;
	for( int i = 0; i < MAX_STOP_FOR_CARAVAN; i++ )
	{
		CaravanStop &p = u->stop_array[i];
		if( !p.firm_recno || firm_array.is_deleted(p.firm_recno) )
			continue;
		paradas++;
		Firm *f = firm_array[p.firm_recno];
		if( p.pick_up_type == NO_PICK_UP )
			continue;
		if( f->firm_id == FIRM_MARKET )
			cargan += vende((FirmMarket *) f, p.pick_up_array, p.pick_up_type);
		else if( f->firm_id == FIRM_FACTORY )
		{
			FirmFactory *g = (FirmFactory *) f;
			cargan += p.pick_up_array[g->product_raw_id-1+MAX_RAW] && (g->stock_qty || g->production_30days());
		}
		else if( f->firm_id == FIRM_MINE )
		{
			FirmMine *g = (FirmMine *) f;
			cargan += g->raw_id && p.pick_up_array[g->raw_id-1] && (g->stock_qty || g->production_30days());
		}
	}
	return paradas <= 1 || !cargan;
}

static bool edificio_ocioso(Firm *f)		// como is_firm_idle
{
	if( f->under_construction )
		return false;
	if( f->firm_id == FIRM_MARKET )
	{
		for( int j = 0; j < MAX_MARKET_GOODS; j++ )
		{
			MarketGoods &g = ((FirmMarket *) f)->market_goods_array[j];
			if( g.stock_qty || g.sales_365days() )
				return false;
		}
		return true;
	}
	if( f->firm_id == FIRM_FACTORY )
		return !((FirmFactory *) f)->stock_qty && !((FirmFactory *) f)->production_30days();
	return f->firm_id == FIRM_MINE && !((FirmMine *) f)->stock_qty && !((FirmMine *) f)->production_30days();
}

static void una_parada(const TradeStop &p)
{
	if( firm_array.is_deleted(p.firm_recno) )
		return celda("");
	std::string t = icono('c', firm_array[p.firm_recno]->nation_recno);
	if( p.pick_up_type == AUTO_PICK_UP || p.pick_up_type == NO_PICK_UP )
		t += icono('a', p.pick_up_type == AUTO_PICK_UP);
	else
		for( int b = 1; b <= MAX_PICK_UP_GOODS; b++ )
			if( p.pick_up_array[b-1] )
				t += icono('g', b);
	celda(t);
}

template <class Transporte> static void transporte(int recno, bool ociosa)
{
	Transporte *u = (Transporte *) unit_array[recno];
	fila('u', recno);
	celda((std::string(ociosa ? "*" : "") + u->unit_name()).c_str());
	celda(cuenta((int) u->hit_points) + "/" + cuenta(u->max_hit_points));
	for( int i = 0; i < 3; i++ )
		if( u->stop_defined_num > i )
			una_parada(u->stop_array[i]);
		else
			celda("");
	std::string carga;
	for( int b = 0; b < MAX_RAW + MAX_PRODUCT; b++ )
	{
		int hay = b < MAX_RAW ? u->raw_qty_array[b] : u->product_raw_qty_array[b-MAX_RAW];
		if( hay )
			carga += icono('g', b+1) + misc.format(hay, 1) + " ";
	}
	celda(carga);
}

static void bien(int cual, const char *que, int cuanto)
{
	celda((cual ? icono('g', cual) : "") + texto_limpio(que) + ": " + cuenta(cuanto));
}

static void lo_que_tiene(Firm *f)
{
	switch( f->firm_id )
	{
	case FIRM_MARKET:
		for( int j = 0; j < MAX_MARKET_GOODS; j++ )
		{
			MarketGoods &g = ((FirmMarket *) f)->market_goods_array[j];
			if( !g.raw_id && !g.product_raw_id )
				continue;
			std::string t = icono('g', g.raw_id ? g.raw_id : g.product_raw_id + MAX_RAW) + cuenta((int) g.stock_qty) + "/";
			t += misc.format((int) g.sales_365days(), 2);
			t += "/";
			t += misc.format(MAX((int) g.month_demand, 0), 1);
			celda(t);
		}
		break;
	case FIRM_FACTORY:
		bien(((FirmFactory *) f)->product_raw_id, _("Raw Stock"), ((FirmFactory *) f)->raw_stock_qty);
		bien(((FirmFactory *) f)->product_raw_id + MAX_RAW, _("Product Stock"), ((FirmFactory *) f)->stock_qty);
		break;
	case FIRM_MINE:
		bien(((FirmMine *) f)->raw_id, _("Reserve"), ((FirmMine *) f)->reserve_qty);
		bien(((FirmMine *) f)->raw_id, _("Raw Stock"), ((FirmMine *) f)->stock_qty);
		break;
	case FIRM_HARBOR:
		bien(0, _("Markets"), ((FirmHarbor *) f)->linked_market_num);
		bien(0, _("Factories"), ((FirmHarbor *) f)->linked_factory_num);
		bien(0, _("Mines"), ((FirmHarbor *) f)->linked_mine_num);
	}
}

// elegido: la caravana o el barco que hace el viaje, y entonces sólo lo que le queda a mano; o, en negativo, un puerto
static void comercio(int modo, int elegido)
{
	bool barcos = modo / 10 == 1;
	int que = modo % 10, ociosas = 0;
	DynArray viajan(sizeof(short)), lugares(sizeof(short));

	for( short i = 1; i <= unit_array.size(); i++ )
		if( !unit_array.is_deleted(i) && unit_array[i]->nation_recno == quien
			 && (barcos ? unit_res[unit_array[i]->unit_id]->carry_goods_capacity > 0 : unit_array[i]->unit_id == UNIT_CARAVAN) )
			viajan.linkin(&i);
	viajan.quick_sort(ordenar_unidades);

	tabla({ barcos ? IZQ(_("Ship")) : IZQ(_("Caravan")), DER(pgettext("Column", "Hit Points")), IZQ(_("Stop 1")), IZQ(_("Stop 2")), IZQ(_("Stop 3")), IZQ(_("Goods Carried")) });
	for( int i = 1; i <= viajan.size(); i++ )
	{
		short u = *(short *) viajan.get(i);
		bool ociosa = !barcos && caravana_ociosa((UnitCaravan *) unit_array[u]);
		ociosas += ociosa;
		if( barcos )
			transporte<UnitMarine>(u, false);
		else
			transporte<UnitCaravan>(u, ociosa);
	}
	renglon(":");
	con_numero(barcos ? "Total Ships: %s" : "Total Caravans: %s", viajan.size());
	if( !barcos )
		con_numero("*Idle Caravans: %s", ociosas);

	Unit *u = elegido > 0 && elegido <= unit_array.size() && !unit_array.is_deleted(elegido) && unit_array[elegido]->is_visible() ? unit_array[elegido] : NULL;
	if( u && (u->nation_recno != jugador() || (u->unit_id != UNIT_CARAVAN && unit_res[u->unit_id]->carry_goods_capacity <= 0)) )
		u = NULL;
	bool puertos = u ? u->unit_id != UNIT_CARAVAN : elegido < 0 && -elegido <= firm_array.size() && !firm_array.is_deleted(-elegido)
		&& firm_array[-elegido]->nation_recno == jugador() && firm_array[-elegido]->firm_id == FIRM_HARBOR;
	por_cercania = u != NULL;
	cerca_x = u ? u->next_x_loc() : -1;
	cerca_y = u ? u->next_y_loc() : -1;
	int region = u ? world.get_region_id(cerca_x, cerca_y) : 0;
	ociosas = 0;
	for( short i = 1; i <= firm_array.size(); i++ )
	{
		if( firm_array.is_deleted(i) )
			continue;
		Firm *f = firm_array[i];
		bool mio = f->nation_recno == jugador();
		if( puertos )
		{
			if( f->firm_id != FIRM_HARBOR || !mio || (u && ((FirmHarbor *) f)->sea_region_id != region) )
				continue;
			FirmHarbor *h = (FirmHarbor *) f;
			if( (que == MERCADOS && !h->linked_market_num) || (que == FABRICAS && !h->linked_factory_num) || (que == MINAS && !h->linked_mine_num) )
				continue;
		}
		else
		{
			int clase = f->firm_id == FIRM_MARKET ? MERCADOS : f->firm_id == FIRM_FACTORY ? FABRICAS : f->firm_id == FIRM_MINE ? MINAS : -1;
			if( clase < 0 || (que != clase && que != TODOS) || (u && f->region_id != region) )
				continue;
			if( clase == MERCADOS ? !nation_array[f->nation_recno]->get_relation(jugador())->trade_treaty : !mio )
				continue;
		}
		lugares.linkin(&i);
		ociosas += edificio_ocioso(f);
	}
	lugares.quick_sort(ordenar_edificios);

	tabla({ IZQ(_("Location")), IZQ(_("Stock/Sales/Demand")), u ? IZQ(_("(In Range of Unit)")) : "<", "<" });
	for( int i = 1; i <= lugares.size(); i++ )
	{
		short e = *(short *) lugares.get(i);
		Firm *f = firm_array[e];
		fila('e', e);
		celda(icono('c', f->nation_recno) + (edificio_ocioso(f) ? "*" : "") + texto_limpio(f->firm_name()));
		lo_que_tiene(f);
	}
	renglon(":");
	con_numero("Total Locations: %s", lugares.size());
	con_numero("*Idle Locations: %s", ociosas);
}

// ------------------------------------------------------------------ 5, militar

static const char *donde_manda(Unit *u)
{
	if( u->unit_mode == UNIT_MODE_OVERSEE )
		return firm_array[u->unit_mode_para]->firm_id == FIRM_CAMP ? _("In Fort") : _("In Seat");
	return u->unit_mode == UNIT_MODE_ON_SHIP ? _("On Ship") : _("Mobile");
}

static void militar()
{
	int jefes = 0, mandados = 0, sueltos = 0;

	tabla({ IZQ(_("Commander")), DER(pgettext("Column", "Leadership")), DER(pgettext("Column", "Loyalty")), DER(pgettext("Column", "Hit Points")),
		DER(_("Commanded Soldiers")), IZQ(_("Status")) });
	for( int i = 1; i <= unit_array.size(); i++ )
	{
		if( unit_array.is_deleted(i) || unit_array[i]->nation_recno != quien )
			continue;
		Unit *u = unit_array[i];
		if( u->skill.skill_id == SKILL_LEADING )
		{
			if( u->rank_id > RANK_SOLDIER )
				mandados += u->commanded_soldier_count();
			else
				sueltos += !u->leader_unit_recno;
		}
		if( u->rank_id != RANK_GENERAL && u->rank_id != RANK_KING )
			continue;
		jefes++;
		fila_de_unidad(i);
		celda(icono('t', u->unit_id*10 + u->rank_id) + texto_limpio(u->unit_name()));
		numero(u->skill.get_skill(SKILL_LEADING));
		if( u->rank_id != RANK_KING )
			numero(u->loyalty);
		else
			celda("");
		celda(cuenta((int) u->hit_points) + "/" + cuenta(u->max_hit_points));
		numero(u->commanded_soldier_count());
		celda(donde_manda(u));
	}
	Nation *yo = nation_array[quien];
	int soldados = sueltos + mandados;
	for( int i = yo->ai_camp_count-1; i >= 0; i-- )
		soldados += firm_array[yo->ai_camp_array[i]]->worker_count;
	renglon(":");
	con_numero("Total Commanders: %s", jefes);
	con_numero("Total Soldiers Under Command: %s", mandados);
	con_numero("Total Soldiers: %s", soldados);

	int todas = 0;
	tabla({ IZQ(_("Unit Type")), DER(_("No. of Units")) });
	fila();
	celda(_("Human General"));
	numero(yo->total_general_count);
	for( int t = 1; t <= MAX_UNIT_TYPE; t++ )
	{
		int hay = unit_res[t]->nation_unit_count_array[quien-1];
		todas += hay;
		if( unit_res[t]->race_id || hay <= 0 )
			continue;
		fila();
		celda(_(unit_res[t]->name));
		numero(hay);
	}
	renglon(":");
	con_numero("Total Units: %s", todas);
}

// ------------------------------------------------------------------ 6, tecnología

static void tecnologia()
{
	tabla({ IZQ(_("Technology")), IZQ(_("Present Version")), IZQ(_("Researching Version")), IZQ(_("Research Progress")), DER(pgettext("Column", "Tower of Science")) });
	for( int t = tech_res.tech_count; t > 0; t-- )
	{
		int nivel = tech_res[t]->get_nation_tech_level(quien), torres = tech_res[t]->is_nation_researching(quien);
		if( !torres && nivel <= 0 )
			continue;
		fila();
		celda(icono('x', t) + texto_limpio(tech_res[t]->tech_des()));
		celda(nivel > 0 ? misc.roman_number(nivel) : "");
		if( torres )
		{
			float hecho = tech_res[t]->get_progress(quien) / 100;
			celda(misc.roman_number(nivel+1));
			celda(icono('b', int(1000 * (hecho < 0 ? 0 : hecho > 1 ? 1 : hecho))));
			numero(torres);
		}
	}

	Nation *yo = nation_array[quien];
	int cuantos = 0;
	for( int r = 1; r <= MAX_RACE; r++ )
		if( yo->know_base_array[r-1] )
			cuantos++;
	renglon(":");
	celda(ngettext("Acquired Scroll:", "Acquired Scrolls:", cuantos));
	for( int r = 1, van = 0; r <= MAX_RACE; r++ )
	{
		if( !yo->know_base_array[r-1] )
			continue;
		if( van % 5 == 0 )
			renglon(":");
		celda(icono('z', r) + texto_limpio(_(race_res[r]->name)));
		van++;
	}

	tabla({ IZQ(_("Greater Being")), DER(_("Hit Points")) });
	for( int i = 1; i <= unit_array.size(); i++ )
	{
		if( unit_array.is_deleted(i) || unit_array[i]->nation_recno != quien || unit_res[unit_array[i]->unit_id]->unit_class != UNIT_CLASS_GOD )
			continue;
		fila('u', i);
		celda(icono('t', unit_array[i]->unit_id*10) + texto_limpio(_(unit_res[unit_array[i]->unit_id]->name)));
		celda(cuenta((int) unit_array[i]->hit_points) + "/" + cuenta(unit_array[i]->max_hit_points));
	}
}

// ------------------------------------------------------------------ 7, espionaje

static const char *donde_espia(Spy *e)		// como spy_place_str
{
	int modo;
	switch( e->spy_place )
	{
	case SPY_FIRM:
		return _(firm_res[firm_array[e->spy_place_para]->firm_id]->name);
	case SPY_TOWN:
		return town_array[e->spy_place_para]->town_name();
	case SPY_MOBILE:
		modo = unit_array[e->spy_place_para]->unit_mode;
		return modo == UNIT_MODE_CONSTRUCT ? _(firm_res[firm_array[unit_array[e->spy_place_para]->unit_mode_para]->firm_id]->name)
			: modo == UNIT_MODE_ON_SHIP ? _("On Ship") : _("Mobile");
	}
	return "";
}

static void espionaje()
{
	int cuantos = 0;
	tabla({ IZQ(_("Spy Name")), IZQ(_("Cloak")), IZQ(_("Location")), DER(pgettext("Column", "Skill")), DER(pgettext("Column", "Loyalty")), IZQ(_("Action")) });
	for( int i = 1; i <= spy_array.size(); i++ )
	{
		if( spy_array.is_deleted(i) || spy_array[i]->true_nation_recno != quien )
			continue;
		Spy *e = spy_array[i];
		int rango = e->cloaked_rank_id(), oficio = e->cloaked_skill_id();
		cuantos++;
		if( e->spy_place == SPY_FIRM )
			fila('e', e->spy_place_para);
		else if( e->spy_place == SPY_TOWN )
			fila('p', e->spy_place_para);
		else if( e->spy_place == SPY_MOBILE )
			fila_de_unidad(e->spy_place_para);
		else
			fila();
		oficio = rango == RANK_KING ? SIM_OFICIO_REY : rango == RANK_GENERAL ? SIM_OFICIO_GENERAL : oficio;
		celda(icono('z', e->race_id) + (oficio ? icono('o', oficio) : "") + texto_limpio(race_res[e->race_id]->get_name(e->name_id)));
		celda(icono('c', e->cloaked_nation_recno));
		celda(donde_espia(e));
		numero(e->spy_skill);
		numero(e->spy_loyalty);
		celda(e->action_str());
	}
	renglon(":");
	con_numero("Total Spies: %s", cuantos);
}

// ------------------------------------------------------------------ 8, clasificación

static void con_fecha(const char *formato)
{
	char t[300];
	snprintf(t, sizeof(t), _(formato), date.date_str(info.goal_deadline));
	celda(t);
}

static const char *puntajes[MAX_RANK_TYPE] = { "Population Score", "Military Score", "Economic Score", "Reputation Score", "Fryhtan Battling Score" };

static void clasificacion(int elegido)
{
	info.set_rank_data(1);		// una cuenta aparte, que nadie más usa sin rehacerla

	tabla({ IZQ(_("Kingdom")), IZQ(_("Population")), IZQ(pgettext("Column", "Military")), IZQ(_("Economy")), IZQ(_("Reputation")), IZQ(pgettext("Column", "Fryhtan Battling")) });
	for( int i = 1; i <= nation_array.size(); i++ )
	{
		if( !esta(i) )
			continue;
		fila('r', i);
		celda(icono('c', i) + texto_limpio(nation_array[i]->nation_name()));
		for( int que = 1; que <= MAX_RANK_TYPE; que++ )
			celda(info.get_rank_pos_str(que, i));
	}

	int total = 0;
	if( elegido )
	{
		tabla({ "<", ">" });
		for( int que = 1; que <= MAX_RANK_TYPE; que++ )
		{
			int puntos = info.get_rank_score(que, elegido);
			total += puntos;
			fila();
			celda(_(puntajes[que-1]));
			numero(puntos);
		}
		renglon("=");
		celda(_("Total Score"));
		numero(total);
		renglon(":");
		celda((std::string(_("Final Score")) + ":  " + misc.format(total) + " X").c_str());
		celda((std::string(misc.format(config.difficulty_rating)) + " " + _("(Difficulty Rating)")).c_str());
		celda("/ 100");
		if( nation_array[elegido]->cheat_enabled_flag )
			celda((std::string("X  0 ") + _("(Cheated)") + "  =  0").c_str());
		else
			celda("=  " + cuenta(total * config.difficulty_rating / 100));
	}

	if( !game.game_has_ended )
	{
		bool una = config.goal_allied_victory || config.goal_destroy_monster || config.goal_population_flag || config.goal_economic_score_flag || config.goal_total_score_flag;
		tabla({ "<" });
		fila();
		if( config.goal_year_limit_flag )
			con_fecha(una ? "GOAL: Achieve One of the Following Before %s:" : "GOAL: Defeat All Other Kingdoms Before %s.");
		else
			celda(una ? _("GOAL: Achieve One of the Following:") : _("GOAL: Defeat All Other Kingdoms."));
		if( una )
		{
			fila();
			celda(_("Defeat All Other Kingdoms."));
		}
		if( config.goal_allied_victory )
		{
			fila();
			celda(_("Only Kingdoms Allied with Each Other Remain."));
		}
		if( config.goal_destroy_monster )
		{
			fila();
			celda(_("Destroy All Fryhtans."));
		}
		const struct { bool vale; const char *que; int cuanto; } otras[] = {
			{ config.goal_population_flag != 0, "Achieve a Population of %s.", config.goal_population },
			{ config.goal_economic_score_flag != 0, "Achieve an Economic Score of %s.", config.goal_economic_score },
			{ config.goal_total_score_flag != 0, "Achieve a Total Score of %s.", config.goal_total_score } };
		for( const auto &o : otras )
			if( o.vale )
			{
				fila();
				con_numero(o.que, o.cuanto);
			}
	}
	char t[300];
	snprintf(t, sizeof(t), _("Total Playing Time: %s"), info.play_time_str());
	renglon(":");
	celda(t);
}

// ------------------------------------------------------------------ cómo terminó: disp_stat(), disp_ranking() y disp_score()

static void estadisticas(GameResult &r)
{
	const struct { const char *que; int cuanto; } bajas[] = {
		{ _("Enemy Soldiers Dispatched"), r.enemy_soldier_killed }, { _("King's Soldiers Martyred"), r.own_soldier_killed },
		{ _("Enemy Weapons Destroyed"), r.enemy_weapon_destroyed }, { _("King's Weapons Rendered Obsolete"), r.own_weapon_destroyed },
		{ _("Enemy Ships Sunk"), r.enemy_ship_destroyed }, { _("King's Ships Missing"), r.own_ship_destroyed },
		{ _("Enemy Buildings Destroyed"), r.enemy_firm_destroyed }, { _("King's Buildings Cleared"), r.own_firm_destroyed },
		{ _("Enemy Civilians Collaterally Damaged"), r.enemy_civilian_killed }, { _("King's Civilians Cruelly Murdered"), r.own_civilian_killed } };

	tabla({ "<", ">" });
	fila();
	celda(_("Duration of Your Rule"));
	celda((const char *) (char *) r.duration_str);
	fila();
	celda(_("Total Gaming Time"));
	celda((const char *) info.play_time_str());
	fila();
	celda(_("Final Population"));
	numero(r.population);
	fila();
	celda(_("Final Treasure"));
	numero(r.cash, 2);
	for( const auto &b : bajas )
	{
		fila();
		celda(b.que);
		numero(b.cuanto);
	}
}

static bool con_premio(const GameResult &r)		// el de un escenario
{
	return info.goal_score_bonus && r.player_won && !r.cheat_enabled_flag;
}

static int puntos_finales(const GameResult &r)
{
	int total = 0;
	for( int puntos : r.rank_score_array )
		total += puntos;
	return r.cheat_enabled_flag ? 0 : total * config.difficulty_rating / 100 + (con_premio(r) ? info.goal_score_bonus : 0);
}

static void puntaje_final(GameResult &r)
{
	tabla({ IZQ(_("Kingdom")), IZQ(_("Population")), IZQ(_("Military")), IZQ(_("Economy")), IZQ(_("Reputation")), IZQ(_("Fryhtan Battling")) });
	for( int i = 0; i < r.rank_count; i++ )
	{
		GameResult::Rank &reino = r.rank_array[i];
		int esquema = 0;		// ahí está el de la paleta
		for( int k = 1; k <= MAX_COLOR_SCHEME; k++ )
			if( game.color_remap_array[k].main_color == reino.nation_color )
				esquema = k;
		fila();
		celda(icono('k', esquema) + texto_limpio(reino.nation_name));
		for( String &puesto : reino.pos_array )
			celda((const char *) (char *) puesto);
	}

	int total = 0;
	tabla({ "<", ">" });
	for( int que = 0; que < MAX_RANK_TYPE; que++ )
	{
		total += r.rank_score_array[que];
		fila();
		celda(_(puntajes[que]));
		numero(r.rank_score_array[que]);
	}
	renglon("=");
	celda(_("Total Score"));
	numero(total);

	std::string cuenta_final;
	if( r.cheat_enabled_flag )
		cuenta_final = std::string("X  0 ") + _("(Cheated)") + "  ";
	else if( con_premio(r) )
		cuenta_final = "+  " + cuenta(info.goal_score_bonus) + " " + _("(Bonus)") + "  ";
	renglon(":");
	celda((std::string(_("Final Score")) + ":  " + misc.format(total) + " X").c_str());
	celda((std::string(misc.format(config.difficulty_rating)) + " " + _("(Difficulty Rating)")).c_str());
	celda("/ 100");
	celda((cuenta_final + "=  " + misc.format(puntos_finales(r))).c_str());
}

// ------------------------------------------------------------------ el salón de la fama: OGAMHALL.cpp

static std::string puesto(const HallFameEntry &e)
{
	const char *nombre = e.player_name;
	std::string s = Config::disp_player_name(nombre) == nombre ? texto_limpio(nombre) : "";		// si es el que trae el juego, devuelve otro
	for( char &c : s )
		if( c >= 0 && c < ' ' )
			c = ' ';
	for( int n : { e.score, e.population, int(e.start_year), int(e.end_year), int(e.difficulty_rating) } )
		s += "\t" + std::to_string(n);
	return s + "\n";
}

// HallFameEntry::record_data(). Que alcance para entrar lo mira quien lleva la lista
std::string salon_de_este_final()
{
	GameResult &r = game.result;
	if( !r.first_time )
		return "";
	HallFameEntry e = {};
	Config::store_player_name(e.player_name, r.king_name);
	e.start_year = date.year(info.game_start_date);
	e.end_year = r.game_year;
	e.score = puntos_finales(r);
	e.population = r.population;
	e.difficulty_rating = config.difficulty_rating;
	return puesto(e);
}

// HallOfFame::read_hall_of_fame(), sin tocar hall_of_fame, que al cerrarse escribe
std::string salon_del_2d(const char *ruta)
{
	std::string s;
	HallFameEntry todos[HALL_FAME_NUM] = {};
	File archivo;
	if( strlen(ruta) >= FilePath::MAX_FILE_PATH || !archivo.file_open(ruta, 0, 1) )
		return s;
	archivo.file_read(todos, sizeof(todos));
	archivo.file_close();
	for( HallFameEntry &e : todos )
	{
		e.player_name[HUMAN_NAME_LEN] = 0;
		if( e.start_year )		// si no, ese puesto está vacío
			s += puesto(e);
	}
	return s;
}

// ------------------------------------------------------------------

std::string reporte_de(int cual, int modo, int elegido)
{
	SinTocar aparte;		// nation_name() escribe adentro del reino
	s.clear();
	if( cual == SIM_REPORTE_FINAL )		// quien perdió ya no tiene reino: todo está en game.result. Si terminó o no, lo mira reporte()
	{
		modo ? puntaje_final(game.result) : estadisticas(game.result);
		return s;
	}
	bool mio = jugador() && !nation_array.is_deleted(jugador());
	if( !mio && cual != SIM_REPORTE_CLASIFICACION )		// al que perdió o mira, el 2D sólo le muestra ése
		return "";
	quien = secretos_de(cual) ? secretos_de(cual) : mio ? jugador() : 0;
	int reino = esta(elegido) ? elegido : quien;
	switch( cual )
	{
	case SIM_REPORTE_REINOS:			reinos(reino); break;
	case SIM_REPORTE_PUEBLOS:			pueblos(); break;
	case SIM_REPORTE_ECONOMIA:			economia(); break;
	case SIM_REPORTE_COMERCIO:			comercio(modo, elegido); break;
	case SIM_REPORTE_MILITAR:			militar(); break;
	case SIM_REPORTE_TECNOLOGIA:		tecnologia(); break;
	case SIM_REPORTE_ESPIONAJE:		espionaje(); break;
	case SIM_REPORTE_CLASIFICACION:	clasificacion(reino); break;
	case SIM_REPORTE_CARTAS:			cartas(reino); break;
	}
	return s;
}
