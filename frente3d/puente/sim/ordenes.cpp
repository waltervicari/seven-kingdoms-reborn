// Las órdenes del jugador: se revisan, esperan en una cola y entran antes de cada paso como los mensajes de una
// partida en red. GPL-3.0-or-later.
//
// La tabla está en sim.h. Acá, por cada una: revisar() dice si se puede, con las mismas condiciones con las que el 2D
// muestra el botón o acepta el clic, y pedir() llama a la función que llama el 2D. Con la red "prendida" esa función
// no hace nada: deja en la cola de salida el mensaje MSG_* que le mandaría a los demás. Después se apaga, y esa cola se
// procesa como si hubiera llegado de otra PC (RemoteMsg::process_msg, OREMOTEM.cpp). Los mensajes que el 2D arma en
// los archivos de pantalla se arman acá con mensaje().
//
// revisar() sólo lee: la usan también las consultas. Nada de can_invoke() ni nation_name(), que escriben.
#include "interno.h"

#include <ALL.h>
#include <OCONFIG.h>
#include <OFIRM.h>
#include <OFIRMRES.h>
#include <OF_BASE.h>
#include <OF_CAMP.h>
#include <OF_FACT.h>
#include <OF_HARB.h>
#include <OF_INN.h>
#include <OF_MARK.h>
#include <OF_RESE.h>
#include <OF_WAR.h>
#include <OGAME.h>
#include <OGODRES.h>
#include <OINFO.h>
#include <OMISC.h>
#include <ONATION.h>
#include <OREMOTE.h>
#include <OSKILL.h>
#include <OSPY.h>
#include <SimEvent.h>
#include <OSYS.h>
#include <OTALKRES.h>
#include <OTECHRES.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OUNITRES.h>
#include <OU_CARA.h>
#include <OU_GOD.h>
#include <OU_MARI.h>
#include <OWORLD.h>

#include <algorithm>
#include <deque>
#include <initializer_list>
#include <string.h>

// ------------------------------------------------------------------ la tabla

static const struct { const char *nombre; bool lista; int cantidad; } tabla[] = {
	{ "seguir", false, 0 },		// no es una orden: en la grabación, que la persona siguió después del final
#define SIM_ORDEN(NOMBRE, metodo, lista, cantidad, ...) { #metodo, lista != 0, cantidad },
	SIM_ORDENES(SIM_ORDEN)
#undef SIM_ORDEN
	{ "dejar_leccion", false, 0 },		// tampoco: que se dejó la lección y la partida siguió como una común
};
enum { DEJAR_LECCION = SIM_CANTIDAD_ORDENES, CUANTAS_EN_LA_TABLA };

#define SIM_MOTIVO(NOMBRE, texto) NOMBRE = SIM_MOTIVO_##NOMBRE,
enum { SIM_MOTIVOS(SIM_MOTIVO) };		// SE_PUEDE, AJENO, LLENO...
#undef SIM_MOTIVO

typedef std::vector<short> Lista;
static int revisar(const Orden &o, Lista &v);
static std::vector<int> torres();

// ------------------------------------------------------------------ quién es quién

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

static Nation *reino(int recno)
{
	return recno >= 1 && recno <= nation_array.size() && !nation_array.is_deleted(recno) ? nation_array[recno] : NULL;
}

static bool en_mapa(int x, int y)
{
	return x >= 0 && y >= 0 && x < MAX_WORLD_X_LOC && y < MAX_WORLD_Y_LOC;
}

static int tierra(int x, int y)
{
	return world.get_loc(x, y)->region_id;
}

static int clase(Unit *u)
{
	return unit_res[u->unit_id]->unit_class;
}

// Obedece al jugador y está en el mapa. También sus espías disfrazados
static bool obedece(Unit *u)
{
	return u && u->is_visible() && u->is_own();
}

// Del color del jugador, no disfrazada
static bool propia(Unit *u)
{
	return obedece(u) && u->nation_recno == jugador();
}

// Por qué una unidad no pasa obedece() o propia(). La que está adentro de algo no es ajena: es que no está en el mapa
static int por_que_no(Unit *u)
{
	return u && (!u->is_own() || u->is_visible()) ? AJENO : NO_ESTA;
}

static bool persona(Unit *u)
{
	return clase(u) == UNIT_CLASS_HUMAN && u->race_id;
}

// De mayor a menor recno, que es como el 2D arma la lista: el reparto de lugares de un grupo depende del orden
static Lista ordenar_lista(const Orden &o)
{
	Lista v;
	for( int32_t r : o.unidades )
		if( obedece(unidad(r)) )
			v.push_back(r);
	std::sort(v.begin(), v.end(), std::greater<short>());
	v.erase(std::unique(v.begin(), v.end()), v.end());
	return v;
}

template <class Condicion> static void dejar(Lista &v, Condicion sirve)
{
	v.erase(std::remove_if(v.begin(), v.end(), [&](short r) { return !sirve(unit_array[r]); }), v.end());
}

template <class Condicion> static bool alguna(const Lista &v, Condicion sirve)
{
	return std::any_of(v.begin(), v.end(), [&](short r) { return sirve(unit_array[r]); });
}

// Un espía disfrazado no ataca. Con que una sepa, van todas
static bool atacan(Lista &v)
{
	dejar(v, propia);
	return alguna(v, [](Unit *u) { return u->attack_count > 0; });
}

// Un edificio del jugador que ya se puede usar
static int mio(Firm *f, int tipo = 0)
{
	if( !f )
		return NO_ESTA;
	if( !f->own_firm() )
		return AJENO;
	if( tipo && f->firm_id != tipo )
		return NO_CORRESPONDE;
	return f->under_construction ? EN_OBRA : SE_PUEDE;
}

static int mio(Town *t)
{
	return !t ? NO_ESTA : t->nation_recno != jugador() ? AJENO : SE_PUEDE;
}

static bool trabajador(Firm *f, int cual)
{
	return f->worker_array && cual >= 1 && cual <= f->worker_count;
}

static int enlace(const short *lista, int cantidad, int recno)		// su lugar desde 1, o 0
{
	for( int i = 0; i < cantidad; i++ )
		if( lista[i] == recno )
			return i+1;
	return 0;
}

static int cambiar_enlace(int lugar, const char *prendidos, bool se_puede, int valor)
{
	if( !lugar || !se_puede )
		return SIN_ENLACE;
	return ((prendidos[lugar-1] & LINK_ED) != 0) == (valor != 0) ? NO_CORRESPONDE : SE_PUEDE;
}

static Spy *espia_adentro(int recno)		// del jugador, en un pueblo o un edificio
{
	if( recno < 1 || recno > spy_array.size() || spy_array.is_deleted(recno) )
		return NULL;
	Spy *e = spy_array[recno];
	return e->true_nation_recno == jugador() && (e->spy_place == SPY_TOWN || e->spy_place == SPY_FIRM) ? e : NULL;
}

// FirmBase::can_invoke olvida al dios que murió: acá sólo se mira
static bool puede_invocar(FirmBase *b)
{
	return (!b->god_unit_recno || unit_array.is_deleted(b->god_unit_recno)) && b->overseer_recno && b->pray_points >= MAX_PRAY_POINTS/10;
}

static int parada_de(Unit *u, int cual)		// el edificio de esa parada, o 0
{
	if( cual < 1 || cual > MAX_STOP_FOR_CARAVAN )
		return 0;
	return clase(u) == UNIT_CLASS_CARAVAN ? ((UnitCaravan *) u)->stop_array[cual-1].firm_recno : ((UnitMarine *) u)->stop_array[cual-1].firm_recno;
}

static bool comercia(Unit *u)
{
	return clase(u) == UNIT_CLASS_CARAVAN || (clase(u) == UNIT_CLASS_SHIP && unit_res[u->unit_id]->carry_goods_capacity > 0);
}

// Se lo puede atacar, según ATACABLE. A los independientes, siempre
static bool en_guerra_posible(int reinoBlanco)
{
	return nation_array[jugador()]->get_relation_should_attack(reinoBlanco);
}

// ------------------------------------------------------------------ hablar con otros reinos

static const size_t LARGO_CABECERA = sizeof(TalkRes) - sizeof(talk_res.talk_msg_array);		// como TalkRes::init
static const size_t LARGO_NOMBRE = sizeof(((Nation *) 0)->nation_name_str);

SinTocar::SinTocar()
{
	static_assert( LARGO_CABECERA <= sizeof(cabecera) && LARGO_NOMBRE <= sizeof(nombres[0]) && MAX_NATION <= 7, "no entra" );
	memcpy(cabecera, (void *) &talk_res, LARGO_CABECERA);
	for( int i = 1; i <= nation_array.size(); i++ )
		if( !nation_array.is_deleted(i) )
			memcpy(nombres[i-1], nation_array[i]->nation_name_str, LARGO_NOMBRE);
}

SinTocar::~SinTocar()
{
	memcpy((void *) &talk_res, cabecera, LARGO_CABECERA);
	for( int i = 1; i <= nation_array.size(); i++ )
		if( !nation_array.is_deleted(i) )
			memcpy(nation_array[i]->nation_name_str, nombres[i-1], LARGO_NOMBRE);
}

// Las opciones las arma el juego (TalkRes::set_talk_choices), con su texto: primero el tema, después lo que pida cada uno.
// Devuelve falso si con esos datos la propuesta ya está completa.
bool preparar_dialogo(int reino, int tema, int dato1, int dato2)
{
	talk_res.init_conversion(reino);
	if( !tema )
		return true;
	talk_res.cur_talk_msg.talk_id = tema;
	bool falta = talk_res.set_talk_choices() != 0;
	if( falta && dato1 )
	{
		talk_res.cur_talk_msg.talk_para1 = dato1;
		falta = talk_res.set_talk_choices() != 0;
	}
	if( falta && dato2 )
	{
		talk_res.cur_talk_msg.talk_para2 = dato2;
		falta = talk_res.set_talk_choices() != 0;
	}
	return falta;
}

bool ofrecida(int dato)
{
	for( int i = 0; i < talk_res.talk_choice_count; i++ )
		if( talk_res.talk_choice_array[i].para == dato )
			return dato != 0;
	return false;
}

int puedo_hablar(int recno)
{
	if( !reino(recno) || recno == jugador() )
		return NO_ESTA;
	if( !nation_array[jugador()]->get_relation(recno)->has_contact )
		return SIN_CONTACTO;
	return talk_res.can_send_any_msg(recno, jugador()) ? SE_PUEDE : MUCHOS_MENSAJES;
}

static int proponer(int recno, int tema, int dato1, int dato2)
{
	int m = puedo_hablar(recno);
	if( m )
		return m;
	if( tema < 1 || tema > MAX_TALK_TYPE )
		return MAL_PEDIDA;
	if( !talk_res.can_send_msg(recno, jugador(), tema) )
		return NO_CORRESPONDE;

	SinTocar aparte;
	const int datos[2] = { dato1, dato2 };
	bool falta = preparar_dialogo(recno, tema, 0, 0);
	for( int i = 0; i < 2; i++ )
	{
		if( !falta )
		{
			if( datos[i] )
				return MAL_PEDIDA;
			continue;
		}
		if( !ofrecida(datos[i]) )
			return MAL_PEDIDA;
		falta = preparar_dialogo(recno, tema, dato1, i ? dato2 : 0);
	}
	return falta ? MAL_PEDIDA : SE_PUEDE;
}

// Los espías disfrazados van aparte, por el color que llevan, en el orden de nation_divide_order (OPOWER.cpp)
template <class Funcion> static void por_reino(const Lista &v, Funcion f)
{
	for( int i = 1; i <= MAX_NATION+1; i++ )
	{
		Lista parte = v;
		dejar(parte, [=](Unit *u) { return u->nation_recno == (i > MAX_NATION ? 0 : i); });
		if( !parte.empty() )
			f(parte.data(), int(parte.size()));
	}
}

// ------------------------------------------------------------------ el clic derecho

// El que mostraría el panel del 2D: decide por todos (is_unit_higher_rank y select_active_unit, OPOWER.cpp)
static Unit *el_que_manda(const Lista &v, bool por_rango)
{
	Unit *mejor = NULL;
	for( short r : v )
	{
		Unit *u = unit_array[r];
		if( !por_rango )
		{
			if( u->can_attack() )
				return u;
			continue;
		}
		if( !mejor || u->rank_id > mejor->rank_id
			 || (u->rank_id == mejor->rank_id && ((clase(u) == UNIT_CLASS_HUMAN && clase(mejor) != UNIT_CLASS_HUMAN)
			 || (!(clase(u) != UNIT_CLASS_HUMAN && clase(mejor) == UNIT_CLASS_HUMAN) && u->skill.skill_id && !mejor->skill.skill_id))) )
			mejor = u;
	}
	return mejor ? mejor : unit_array[v[0]];
}

int32_t unidad_que_manda(const std::vector<int32_t> &unidades)
{
	Lista v(unidades.begin(), unidades.end());
	std::sort(v.begin(), v.end(), std::greater<short>());
	return el_que_manda(v, true)->sprite_recno;
}

// Power::detect_action (OPOWER.cpp), con lo que hay debajo ya elegido: las órdenes que salen de un MANDAR
static std::vector<Orden> ordenes_de_clic(const Orden &o, const Lista &v)
{
	std::vector<Orden> salida;
	int x = o.dato[0], y = o.dato[1], que = o.dato[2], recno = o.dato[3];
	Unit *primero = el_que_manda(v, true);
	auto agregar = [&](int tipo, short *u, int n, int a, int b = 0) {
		Orden nueva = {};
		nueva.tipo = tipo;
		nueva.dato[0] = a;
		nueva.dato[1] = b;
		nueva.unidades.assign(u, u+n);
		salida.push_back(nueva);
	};

	por_reino(v, [&](short *u, int n) {
		int color = unit_array[u[0]]->nation_recno;
		Unit *activa = primero->nation_recno == color ? primero : el_que_manda(Lista(u, u+n), false);
		bool humana = unit_res[activa->unit_id]->race_id > 0;
		auto puede_atacar = [&](int blanco) {
			return color && nation_array[color]->get_relation_should_attack(blanco) && activa->attack_count > 0;
		};
		if( que == 'u' )
		{
			Unit *b = unit_array[recno];
			if( !b->is_own() )
			{
				if( !puede_atacar(b->nation_recno) )
					agregar(SIM_ORDEN_MOVER, u, n, x, y);
				else if( color == jugador() )
					agregar(SIM_ORDEN_ATACAR_UNIDAD, u, n, recno);
			}
			else if( clase(b) == UNIT_CLASS_SHIP && unit_res[b->unit_id]->carry_unit_capacity > 0 )
				agregar(SIM_ORDEN_SUBIR_A_BARCO, u, n, recno);
		}
		else if( que == 'e' )
		{
			Firm *f = firm_array[recno];
			bool entra = unit_array.can_assign_firm(activa->sprite_recno, recno, jugador());
			for( int i = 0; f->firm_id == FIRM_BASE && !entra && i < n; i++ )
				entra = unit_array.can_assign_firm(u[i], recno, jugador());
			if( color == jugador() && puede_atacar(f->nation_recno) )
				agregar(SIM_ORDEN_ATACAR_EDIFICIO, u, n, recno);
			else if( entra && (humana || f->firm_id == FIRM_CAMP || f->firm_id == FIRM_HARBOR) )
				agregar(SIM_ORDEN_ENTRAR_A_EDIFICIO, u, n, recno);
			else
				agregar(SIM_ORDEN_MOVER, u, n, x, y);
		}
		else if( que == 'p' )
		{
			Town *t = town_array[recno];
			if( activa->spy_recno && color == t->nation_recno )
				agregar(SIM_ORDEN_ENTRAR_A_PUEBLO, u, n, recno);
			else if( humana && t->nation_recno == jugador() )
			{
				// los que no tienen oficio entran, los demás se acercan
				Lista entran, van;
				for( int i = 0; i < n; i++ )
				{
					Unit *cada = unit_array[u[i]];
					bool entra = cada->mobile_type == UNIT_LAND && cada->rank_id == RANK_SOLDIER && cada->skill.skill_id <= 0 && color == t->nation_recno;
					(entra ? entran : van).push_back(u[i]);
				}
				if( !van.empty() )
					agregar(SIM_ORDEN_MOVER, van.data(), van.size(), t->loc_x1, t->loc_y1);
				if( !entran.empty() )
					agregar(SIM_ORDEN_ENTRAR_A_PUEBLO, entran.data(), entran.size(), recno);
			}
			else if( puede_atacar(t->nation_recno) )
			{
				if( color == jugador() )
					agregar(SIM_ORDEN_ATACAR_PUEBLO, u, n, recno);
			}
			else
				agregar(SIM_ORDEN_MOVER, u, n, x, y);
		}
		else
			agregar(SIM_ORDEN_MOVER, u, n, x, y);
	});
	return salida;
}

// ------------------------------------------------------------------ ¿se puede?

static int revisar(const Orden &o, Lista &v)
{
	const int32_t *d = o.dato;

	if( o.tipo <= SIM_ORDEN_NINGUNA || o.tipo >= SIM_CANTIDAD_ORDENES )
		return MAL_PEDIDA;
	for( int32_t n : o.dato )		// viajan en 16 bits
		if( n < -32768 || n > 32767 )
			return MAL_PEDIDA;
	if( !jugador() || nation_array.is_deleted(jugador()) )
		return SIN_JUGADOR;
	if( tabla[o.tipo].lista )
	{
		v = ordenar_lista(o);
		if( v.empty() )
			return std::any_of(o.unidades.begin(), o.unidades.end(), [](int32_t r) { return por_que_no(unidad(r)) == AJENO; }) ? AJENO : NO_ESTA;
	}

	Nation *yo = nation_array[jugador()];
	int m;

	switch( o.tipo )
	{
	case SIM_ORDEN_MANDAR:
	{
		if( !en_mapa(d[0], d[1]) || (d[2] && d[2] != 'u' && d[2] != 'e' && d[2] != 'p') )
			return MAL_PEDIDA;
		if( d[2] && !foto_a_la_vista(d[2], d[3]) )
			return NO_ESTA;
		m = d[2] == 'u' && unit_array[d[3]]->is_own() ? ES_PROPIO : NO_SABE;		// si el clic no da ninguna orden: disfrazado de otro reino no se ataca
		for( const Orden &e : ordenes_de_clic(o, v) )
		{
			Lista suyas;
			int m2 = revisar(e, suyas);
			m = m ? m2 : m;		// alcanza con que salga una
		}
		return m;
	}
	case SIM_ORDEN_MOVER:
	case SIM_ORDEN_MARCHAR:
	case SIM_ORDEN_PUNTO_DE_PASO:
		return en_mapa(d[0], d[1]) ? SE_PUEDE : MAL_PEDIDA;

	case SIM_ORDEN_PARAR:
		return SE_PUEDE;

	case SIM_ORDEN_ATACAR_UNIDAD:
	{
		Unit *u = unidad(d[0]);
		if( !u || !foto_a_la_vista('u', d[0]) )
			return NO_ESTA;
		if( !atacan(v) )
			return NO_SABE;
		if( u->is_own() )		// lo único propio que se puede atacar: es la forma de detonarla
			return u->unit_id == UNIT_EXPLOSIVE_CART ? SE_PUEDE : ES_PROPIO;
		return en_guerra_posible(u->nation_recno) ? SE_PUEDE : EN_PAZ;
	}
	case SIM_ORDEN_ATACAR_EDIFICIO:
	case SIM_ORDEN_ATACAR_PUEBLO:
	{
		int blanco;
		if( o.tipo == SIM_ORDEN_ATACAR_EDIFICIO )
		{
			Firm *f = edificio(d[0]);
			if( !f || f->hit_points <= 0 || !foto_a_la_vista('e', d[0]) )
				return NO_ESTA;
			blanco = f->nation_recno;
		}
		else
		{
			Town *t = pueblo(d[0]);
			if( !t || !foto_a_la_vista('p', d[0]) )
				return NO_ESTA;
			blanco = t->nation_recno;
		}
		if( !atacan(v) )
			return NO_SABE;
		return blanco == jugador() ? ES_PROPIO : en_guerra_posible(blanco) ? SE_PUEDE : EN_PAZ;
	}
	case SIM_ORDEN_ENTRAR_A_EDIFICIO:
	{
		Firm *f = edificio(d[0]);
		if( !f || !foto_a_la_vista('e', d[0]) )
			return NO_ESTA;
		dejar(v, [=](Unit *u) { return u->nation_recno == f->nation_recno; });
		if( v.empty() )
			return AJENO;
		if( alguna(v, [=](Unit *u) { return unit_array.can_assign_firm(u->sprite_recno, f->firm_recno, jugador()); }) )
			return SE_PUEDE;
		// un espía sólo entra a uno ajeno si hay lugar para lo que sabe hacer
		return f->nation_recno != jugador() && alguna(v, [=](Unit *u) { return u->firm_can_assign(f->firm_recno); }) ? LLENO : NO_SABE;
	}
	case SIM_ORDEN_ENTRAR_A_PUEBLO:
	{
		Town *t = pueblo(d[0]);
		if( !t || !foto_a_la_vista('p', d[0]) )
			return NO_ESTA;
		dejar(v, [=](Unit *u) { return u->nation_recno == t->nation_recno; });
		if( v.empty() )
			return AJENO;
		dejar(v, [](Unit *u) { return u->rank_id != RANK_KING; });
		return alguna(v, persona) ? SE_PUEDE : NO_SABE;
	}
	case SIM_ORDEN_SUBIR_A_BARCO:
	{
		Unit *b = unidad(d[0]);
		if( !b || !b->is_visible() )
			return NO_ESTA;
		if( !b->is_own() )
			return AJENO;
		if( clase(b) != UNIT_CLASS_SHIP || !unit_res[b->unit_id]->carry_unit_capacity )
			return NO_CORRESPONDE;
		return SE_PUEDE;		// los barcos y lo que vuela se acercan, como en el 2D
	}
	case SIM_ORDEN_ASENTAR:
	{
		dejar(v, [](Unit *u) { return u->rank_id != RANK_KING; });
		if( !alguna(v, persona) )
			return NO_SABE;
		m = OCUPADO;
		for( size_t i = 0; i < v.size() && m; i++ )
			if( persona(unit_array[v[i]]) && lugar_para(unit_array[v[i]], 0, d[0], d[1]) != OCUPADO )
				m = lugar_para(unit_array[v[i]], 0, d[0], d[1]);
		return m;
	}
	case SIM_ORDEN_CONSTRUIR:
	{
		Unit *u = unidad(d[0]);
		if( !propia(u) )		// un espía no construye para otro
			return por_que_no(u);
		if( d[1] < 1 || d[1] > MAX_FIRM_TYPE )
			return MAL_PEDIDA;
		if( !persona(u) || !firm_res[d[1]]->can_build(d[0]) )
			return firm_res[d[1]]->buildable && firm_res[d[1]]->get_nation_tech_level(jugador()) <= 0 ? FALTA_TECNOLOGIA : NO_SABE;
		if( (m = lugar_para(u, d[1], d[2], d[3])) )
			return m;
		return yo->cash < firm_res[d[1]]->setup_cost ? FALTA_DINERO : SE_PUEDE;		// Unit::process_build_firm lo mira al llegar
	}
	case SIM_ORDEN_VOLVER_AL_FUERTE:
		dejar(v, [](Unit *u) {
			Firm *f = edificio(u->home_camp_firm_recno);
			return f && f->region_id == u->region_id() && (clase(u) == UNIT_CLASS_HUMAN || clase(u) == UNIT_CLASS_WEAPON);
		});
		return v.empty() ? NO_CORRESPONDE : SE_PUEDE;

	case SIM_ORDEN_AGRESIVAS:
		return d[0] == 0 || d[0] == 1 ? SE_PUEDE : MAL_PEDIDA;

	case SIM_ORDEN_PREMIAR:
		dejar(v, [](Unit *u) { return persona(u) && u->rank_id != RANK_KING; });
		return v.empty() ? NO_CORRESPONDE : yo->cash < REWARD_COST ? FALTA_DINERO : SE_PUEDE;

	case SIM_ORDEN_DESBANDAR:
		if( !alguna(v, propia) )		// a un espía disfrazado primero hay que sacarle el disfraz
			return AJENO;
		dejar(v, [](Unit *u) { return u->rank_id != RANK_KING && u->can_resign(); });
		return v.empty() ? NO_CORRESPONDE : SE_PUEDE;

	case SIM_ORDEN_ASCENDER:
	case SIM_ORDEN_DEGRADAR:
	{
		Unit *u = unidad(d[0]);
		if( !propia(u) )
			return por_que_no(u);
		if( !persona(u) )
			return NO_SABE;
		if( o.tipo == SIM_ORDEN_DEGRADAR )
			return u->rank_id == RANK_GENERAL ? SE_PUEDE : NO_CORRESPONDE;
		return u->rank_id != RANK_SOLDIER ? NO_CORRESPONDE : u->skill.skill_id == SKILL_LEADING ? SE_PUEDE : NO_SABE;
	}
	case SIM_ORDEN_CORONAR:
	{
		Unit *u = unidad(d[0]);
		if( !propia(u) )
			return por_que_no(u);
		return yo->king_unit_recno ? NO_CORRESPONDE : persona(u) ? SE_PUEDE : NO_SABE;
	}
	case SIM_ORDEN_PODER_DIVINO:
	{
		Unit *u = unidad(d[0]);
		if( !obedece(u) )
			return por_que_no(u);
		int dios = clase(u) == UNIT_CLASS_GOD ? ((UnitGod *) u)->god_id : 0;
		if( !dios || !god_res[dios]->can_cast_power )
			return NO_SABE;
		if( !en_mapa(d[2], d[3]) || d[1] < 1 || d[1] > (dios == GOD_VIKING ? 2 : 1) )
			return MAL_PEDIDA;
		return u->hit_points >= god_res[dios]->power_pray_points ? SE_PUEDE : FALTAN_ORACIONES;		// su vida son las que junta la sede
	}

	case SIM_ORDEN_DISFRAZAR:
		dejar(v, [](Unit *u) { return u->is_own_spy(); });
		if( v.empty() )
			return NO_SABE;
		if( d[0] && !reino(d[0]) )
			return NO_ESTA;
		if( d[0] && d[0] != jugador() && !yo->get_relation(d[0])->has_contact )
			return SIN_CONTACTO;
		dejar(v, [=](Unit *u) { return u->nation_recno != d[0]; });
		if( v.empty() )
			return NO_CORRESPONDE;
		return d[0] == jugador() || alguna(v, [](Unit *u) { return u->can_spy_change_nation(); }) ? SE_PUEDE : ENEMIGOS_CERCA;

	case SIM_ORDEN_AVISAR_DESERCION:
		if( d[0] != 0 && d[0] != 1 )
			return MAL_PEDIDA;
	case SIM_ORDEN_DEJAR_DE_ESPIAR:		// sin break
		dejar(v, [](Unit *u) { return u->is_own_spy(); });
		return v.empty() ? NO_SABE : SE_PUEDE;

	// ------------------------------------------------- caravanas y barcos

	case SIM_ORDEN_PARADA:
	case SIM_ORDEN_QUITAR_PARADA:
	case SIM_ORDEN_CARGAR_EN_PARADA:
	case SIM_ORDEN_COPIAR_RUTA:
	{
		Unit *u = unidad(d[0]);
		if( !obedece(u) )
			return por_que_no(u);
		if( !comercia(u) )
			return NO_SABE;
		if( o.tipo == SIM_ORDEN_COPIAR_RUTA )
		{
			Unit *otra = unidad(d[1]);
			if( !obedece(otra) )
				return por_que_no(otra);
			return u != otra && u->unit_id == otra->unit_id && u->nation_recno == otra->nation_recno
				&& (clase(u) == UNIT_CLASS_CARAVAN || u->unit_id == UNIT_VESSEL) ? SE_PUEDE : NO_CORRESPONDE;
		}
		if( d[1] < 1 || d[1] > MAX_STOP_FOR_CARAVAN )
			return MAL_PEDIDA;
		if( o.tipo == SIM_ORDEN_PARADA )
		{
			Firm *f = edificio(d[2]);
			if( !f || !foto_a_la_vista('e', d[2]) )
				return NO_ESTA;
			if( !f->nation_recno )
				return NO_CORRESPONDE;
			if( clase(u) == UNIT_CLASS_CARAVAN )
			{
				if( !((UnitCaravan *) u)->can_set_stop(d[2]) )
					return f->under_construction ? EN_OBRA : NO_CORRESPONDE;
				return u->region_id() == tierra(f->center_x, f->center_y) ? SE_PUEDE : NO_LLEGA;
			}
			if( !((UnitMarine *) u)->can_set_stop(d[2]) )
				return f->under_construction ? EN_OBRA : NO_CORRESPONDE;
			return u->region_id() == ((FirmHarbor *) f)->sea_region_id ? SE_PUEDE : NO_LLEGA;
		}
		if( !parada_de(u, d[1]) )
			return NO_CORRESPONDE;
		if( o.tipo == SIM_ORDEN_CARGAR_EN_PARADA && (d[2] < AUTO_PICK_UP || d[2] > NO_PICK_UP) )
			return MAL_PEDIDA;
		return o.tipo == SIM_ORDEN_CARGAR_EN_PARADA && !edificio(parada_de(u, d[1])) ? NO_ESTA : SE_PUEDE;		// lo vendieron: queda sacar la parada
	}
	case SIM_ORDEN_COMERCIO_AUTOMATICO:
	case SIM_ORDEN_DESEMBARCAR:
	case SIM_ORDEN_DESEMBARCAR_A_UNO:
	{
		Unit *u = unidad(d[0]);
		if( !obedece(u) )
			return por_que_no(u);
		UnitInfo *info = unit_res[u->unit_id];
		if( clase(u) != UNIT_CLASS_SHIP || !info->carry_unit_capacity )
			return NO_SABE;
		if( o.tipo == SIM_ORDEN_COMERCIO_AUTOMATICO )
			return !info->carry_goods_capacity ? NO_SABE : d[1] == 0 || d[1] == 1 ? SE_PUEDE : MAL_PEDIDA;
		UnitMarine *b = (UnitMarine *) u;
		if( o.tipo == SIM_ORDEN_DESEMBARCAR_A_UNO && (d[1] < 1 || d[1] > b->unit_count) )
			return NO_ESTA;
		return b->can_unload_unit() ? SE_PUEDE : NO_CORRESPONDE;
	}

	// ------------------------------------------------- cualquier edificio

	case SIM_ORDEN_CANCELAR_OBRA:
		m = mio(edificio(d[0]));
		return m == EN_OBRA ? SE_PUEDE : m ? m : NO_CORRESPONDE;

	case SIM_ORDEN_VENDER:
	case SIM_ORDEN_DEMOLER:
		if( (m = mio(edificio(d[0]))) )
			return m;
		return (firm_array[d[0]]->can_sell() != 0) == (o.tipo == SIM_ORDEN_VENDER) ? SE_PUEDE : NO_CORRESPONDE;

	case SIM_ORDEN_PEDIR_REPARACION:
		if( (m = mio(edificio(d[0]))) )
			return m;
		return firm_array[d[0]]->builder_recno ? NO_CORRESPONDE : firm_array[d[0]]->find_idle_builder(0) ? SE_PUEDE : FALTA_CONSTRUCTOR;

	case SIM_ORDEN_SACAR_CONSTRUCTOR:
	{
		Firm *f = edificio(d[0]);
		if( !f )
			return NO_ESTA;
		if( f->under_construction )
			return f->own_firm() ? EN_OBRA : AJENO;
		if( !f->builder_recno )
			return f->own_firm() ? NO_CORRESPONDE : AJENO;
		return unit_array[f->builder_recno]->is_own() ? SE_PUEDE : AJENO;		// también un espía en uno ajeno
	}
	case SIM_ORDEN_SACAR_TRABAJADOR:
	case SIM_ORDEN_MUDAR_TRABAJADOR:
	{
		Firm *f = edificio(d[0]);
		if( (m = mio(f)) )
			return m;
		if( !trabajador(f, d[1]) )
			return NO_ESTA;
		if( !f->worker_array[d[1]-1].is_nation(d[0], jugador()) )
			return AJENO;
		if( o.tipo == SIM_ORDEN_SACAR_TRABAJADOR )
			return SE_PUEDE;
		Town *t = pueblo(d[2]);
		if( !firm_res[f->firm_id]->live_in_town || !f->can_toggle_town_link() )
			return VIVEN_AHI;
		if( !t || !enlace(f->linked_town_array, f->linked_town_count, d[2]) )
			return t ? SIN_ENLACE : NO_ESTA;
		if( f->worker_array[d[1]-1].town_recno == d[2] )
			return SE_PUEDE;
		return t->nation_recno != jugador() ? AJENO : t->population >= MAX_TOWN_POPULATION ? LLENO : SE_PUEDE;
	}
	case SIM_ORDEN_SACAR_TRABAJADORES:
	{
		Firm *f = edificio(d[0]);
		if( (m = mio(f)) )
			return m;
		if( !f->worker_array || f->firm_id == FIRM_CAMP )		// el fuerte sale con PATRULLAR
			return NO_CORRESPONDE;
		return f->have_own_workers() ? SE_PUEDE : FALTA_GENTE;
	}
	case SIM_ORDEN_SACAR_JEFE:
	case SIM_ORDEN_PREMIAR_EN_EDIFICIO:
	{
		Firm *f = edificio(d[0]);
		if( (m = mio(f)) )
			return m;
		if( f->firm_id != FIRM_CAMP && f->firm_id != FIRM_BASE )
			return NO_CORRESPONDE;
		if( o.tipo == SIM_ORDEN_SACAR_JEFE )
			return f->overseer_recno ? SE_PUEDE : NO_ESTA;
		if( d[1] ? !trabajador(f, d[1]) : !f->overseer_recno )
			return NO_ESTA;
		if( !d[1] && unit_array[f->overseer_recno]->rank_id == RANK_KING )
			return NO_CORRESPONDE;
		return yo->cash >= REWARD_COST ? SE_PUEDE : FALTA_DINERO;
	}
	case SIM_ORDEN_TRAER_GENTE:
	{
		Firm *f = edificio(d[0]);
		Town *t = pueblo(d[1]);
		if( (m = mio(f)) || (m = mio(t)) )
			return m;
		if( d[2] < 1 || d[2] > MAX_RACE )
			return MAL_PEDIDA;
		if( !f->worker_array )
			return NADIE_TRABAJA;
		if( !enlace(t->linked_firm_array, t->linked_firm_count, d[0]) || !t->can_toggle_firm_link(d[0]) )
			return SIN_ENLACE;
		if( f->worker_count >= MAX_WORKER )
			return LLENO;
		if( t->recruitable_race_pop(d[2], 1) <= 0 )
			return FALTA_GENTE;
		return t->race_loyalty_array[d[2]-1] < MIN_RECRUIT_LOYALTY ? FALTA_LEALTAD : SE_PUEDE;
	}
	case SIM_ORDEN_ENLAZAR_EDIFICIOS:
	{
		Firm *f = edificio(d[0]);
		if( (m = mio(f)) || !edificio(d[1]) )
			return m ? m : NO_ESTA;
		if( f->firm_id == FIRM_INN )
			return SIN_ENLACE;
		return cambiar_enlace(enlace(f->linked_firm_array, f->linked_firm_count, d[1]), f->linked_firm_enable_array, f->can_toggle_firm_link(d[1]), d[2]);
	}
	case SIM_ORDEN_ENLAZAR_EDIFICIO:
	{
		Firm *f = edificio(d[0]);
		if( (m = mio(f)) || !pueblo(d[1]) )
			return m ? m : NO_ESTA;
		if( f->firm_id == FIRM_INN )
			return SIN_ENLACE;
		return cambiar_enlace(enlace(f->linked_town_array, f->linked_town_count, d[1]), f->linked_town_enable_array, f->can_toggle_town_link(), d[2]);
	}
	case SIM_ORDEN_ENLAZAR_PUEBLO:
	{
		Town *t = pueblo(d[0]);
		if( (m = mio(t)) || !edificio(d[1]) )
			return m ? m : NO_ESTA;
		return cambiar_enlace(enlace(t->linked_firm_array, t->linked_firm_count, d[1]), t->linked_firm_enable_array, t->can_toggle_firm_link(d[1]), d[2]);
	}

	// ------------------------------------------------- cada edificio lo suyo

	case SIM_ORDEN_PATRULLAR:
		if( (m = mio(edificio(d[0]), FIRM_CAMP)) )
			return m;
		return firm_array[d[0]]->overseer_recno || firm_array[d[0]]->worker_count ? SE_PUEDE : FALTA_GENTE;

	case SIM_ORDEN_DEFENDER:
		m = mio(edificio(d[0]), FIRM_CAMP);
		return m ? m : d[1] == 0 || d[1] == 1 ? SE_PUEDE : MAL_PEDIDA;

	case SIM_ORDEN_CONTRATAR:
	{
		if( (m = mio(edificio(d[0]), FIRM_INN)) )
			return m;
		FirmInn *f = (FirmInn *) firm_array[d[0]];
		if( d[1] < 1 || d[1] > f->inn_unit_count )
			return NO_ESTA;
		return yo->cash >= f->inn_unit_array[d[1]-1].hire_cost ? SE_PUEDE : FALTA_DINERO;
	}
	case SIM_ORDEN_TIRAR_MERCADERIA:
	{
		if( (m = mio(edificio(d[0]), FIRM_MARKET)) )
			return m;
		if( d[1] < 1 || d[1] > MAX_MARKET_GOODS )
			return MAL_PEDIDA;
		MarketGoods &g = ((FirmMarket *) firm_array[d[0]])->market_goods_array[d[1]-1];
		return g.raw_id || g.product_raw_id ? SE_PUEDE : NO_CORRESPONDE;
	}
	case SIM_ORDEN_CAMBIAR_REPOSICION:
		return mio(edificio(d[0]), FIRM_MARKET);

	case SIM_ORDEN_CONTRATAR_CARAVANA:
		if( (m = mio(edificio(d[0]), FIRM_MARKET)) )
			return m;
		return yo->cash < 0 ? FALTA_DINERO : ((FirmMarket *) firm_array[d[0]])->can_hire_caravan() ? SE_PUEDE : FALTA_GENTE;

	case SIM_ORDEN_INVESTIGAR:
	case SIM_ORDEN_INVESTIGAR_EN_TODAS:
	{
		int tecnica = d[o.tipo == SIM_ORDEN_INVESTIGAR];
		if( o.tipo == SIM_ORDEN_INVESTIGAR && (m = mio(edificio(d[0]), FIRM_RESEARCH)) )
			return m;
		if( tecnica < 1 || tecnica > tech_res.tech_count )
			return MAL_PEDIDA;
		if( o.tipo == SIM_ORDEN_INVESTIGAR_EN_TODAS && torres().empty() )
			return NO_ESTA;
		return tech_res[tecnica]->can_research(jugador()) ? SE_PUEDE
			: tech_res[tecnica]->get_nation_tech_level(jugador()) >= tech_res[tecnica]->max_tech_level ? NO_CORRESPONDE : FALTA_TECNOLOGIA;
	}
	case SIM_ORDEN_FABRICAR:
	case SIM_ORDEN_QUITAR_DE_LA_COLA:
	case SIM_ORDEN_CANCELAR_FABRICACION:
	{
		Firm *f = edificio(d[0]);
		if( (m = mio(f)) )
			return m;
		if( f->firm_id != FIRM_WAR_FACTORY && f->firm_id != FIRM_HARBOR )
			return NO_CORRESPONDE;
		bool armas = f->firm_id == FIRM_WAR_FACTORY;
		int en_marcha = armas ? ((FirmWar *) f)->build_unit_id : ((FirmHarbor *) f)->build_unit_id;
		int cuantos = armas ? ((FirmWar *) f)->build_queue_count : ((FirmHarbor *) f)->build_queue_count;
		const char *cola = armas ? ((FirmWar *) f)->build_queue_array : ((FirmHarbor *) f)->build_queue_array;
		if( o.tipo == SIM_ORDEN_CANCELAR_FABRICACION )
			return en_marcha ? SE_PUEDE : NO_CORRESPONDE;
		if( d[1] < 1 || d[1] > MAX_UNIT_TYPE || d[2] < 1 || d[2] > (armas ? MAX_BUILD_QUEUE : MAX_BUILD_SHIP_QUEUE) )
			return MAL_PEDIDA;
		if( o.tipo == SIM_ORDEN_QUITAR_DE_LA_COLA )
			return en_marcha == d[1] || std::find(cola, cola+cuantos, d[1]) != cola+cuantos ? SE_PUEDE : NO_CORRESPONDE;
		if( unit_res[d[1]]->unit_class != (armas ? UNIT_CLASS_WEAPON : UNIT_CLASS_SHIP) )
			return NO_CORRESPONDE;
		if( unit_res[d[1]]->get_nation_tech_level(jugador()) <= 0 )
			return FALTA_TECNOLOGIA;
		return cuantos + (en_marcha > 0) >= (armas ? MAX_BUILD_QUEUE : MAX_BUILD_SHIP_QUEUE) ? LLENO : SE_PUEDE;
	}
	case SIM_ORDEN_ZARPAR:
	{
		if( (m = mio(edificio(d[0]), FIRM_HARBOR)) )
			return m;
		FirmHarbor *f = (FirmHarbor *) firm_array[d[0]];
		return enlace(f->ship_recno_array, f->ship_count, d[1]) ? SE_PUEDE : NO_ESTA;
	}
	case SIM_ORDEN_PRODUCIR:
		if( (m = mio(edificio(d[0]), FIRM_FACTORY)) )
			return m;
		return d[1] < 1 || d[1] > MAX_PRODUCT ? MAL_PEDIDA : ((FirmFactory *) firm_array[d[0]])->product_raw_id == d[1] ? NO_CORRESPONDE : SE_PUEDE;

	case SIM_ORDEN_PRODUCIR_SOLA:
		if( (m = mio(edificio(d[0]), FIRM_FACTORY)) )
			return m;
		return d[1] < 0 || d[1] > 1 ? MAL_PEDIDA : ((FirmFactory *) firm_array[d[0]])->auto_product == d[1] ? NO_CORRESPONDE : SE_PUEDE;

	case SIM_ORDEN_INVOCAR_DIOS:
		if( (m = mio(edificio(d[0]), FIRM_BASE)) )
			return m;
	{
		FirmBase *b = (FirmBase *) firm_array[d[0]];
		return puede_invocar(b) ? SE_PUEDE : b->god_unit_recno && !unit_array.is_deleted(b->god_unit_recno) ? YA_HAY_UNO : !b->overseer_recno ? FALTA_JEFE : FALTAN_ORACIONES;
	}

	// ------------------------------------------------- pueblos

	case SIM_ORDEN_RECLUTAR:
	{
		Town *t = pueblo(d[0]);
		if( (m = mio(t)) )
			return m;
		if( d[1] < 1 || d[1] > MAX_RACE )
			return MAL_PEDIDA;
		if( t->can_recruit(d[1]) )
			return SE_PUEDE;
		return !t->has_linked_own_camp && t->has_linked_enemy_camp ? FALTA_FUERTE : t->recruitable_race_pop(d[1], 1) <= 0 ? FALTA_GENTE : FALTA_LEALTAD;
	}
	case SIM_ORDEN_ENTRENAR:
	{
		Town *t = pueblo(d[0]);
		if( (m = mio(t)) )
			return m;
		if( d[1] < 1 || d[1] > MAX_TRAINABLE_SKILL || d[2] < 1 || d[2] > MAX_RACE || d[3] < 1 || d[3] > MAX_TRAIN_QUEUE )
			return MAL_PEDIDA;
		if( !t->can_train(d[2]) )
			return !t->has_linked_own_camp ? FALTA_FUERTE : t->jobless_race_pop_array[d[2]-1] <= 0 ? FALTA_GENTE : FALTA_DINERO;
		return t->train_queue_count + (t->train_unit_recno > 0) >= MAX_TRAIN_QUEUE ? LLENO : SE_PUEDE;
	}
	case SIM_ORDEN_QUITAR_ENTRENAMIENTO:
	{
		Town *t = pueblo(d[0]);
		if( (m = mio(t)) )
			return m;
		if( d[1] < 1 || d[1] > MAX_TRAINABLE_SKILL || d[2] < 1 || d[2] > MAX_TRAIN_QUEUE )
			return MAL_PEDIDA;
		const char *cola = t->train_queue_skill_array, *fin = cola + t->train_queue_count;
		return std::find(cola, fin, d[1]) != fin || (t->train_unit_recno && unit_array[t->train_unit_recno]->skill.skill_id == d[1]) ? SE_PUEDE : NO_CORRESPONDE;
	}
	case SIM_ORDEN_CANCELAR_ENTRENAMIENTO:
		m = mio(pueblo(d[0]));
		return m ? m : town_array[d[0]]->train_unit_recno ? SE_PUEDE : NO_CORRESPONDE;

	case SIM_ORDEN_MIGRAR:
	{
		Town *t = pueblo(d[0]), *a = pueblo(d[1]);
		if( (m = mio(t)) || (m = mio(a)) )
			return m;
		if( t == a || d[2] < 1 || d[2] > MAX_RACE || d[3] < 1 || d[3] > MAX_TOWN_POPULATION )
			return MAL_PEDIDA;
		if( !t->town_network_recno || t->town_network_recno != a->town_network_recno )
			return SIN_ENLACE;
		return a->population >= MAX_TOWN_POPULATION ? LLENO : t->can_migrate(d[1], false, d[2]) ? SE_PUEDE : FALTA_GENTE;
	}
	case SIM_ORDEN_COBRAR_IMPUESTO:
		if( (m = mio(pueblo(d[0]))) )
			return m;
		if( !town_array[d[0]]->has_linked_own_camp )
			return FALTA_FUERTE;
		return town_array[d[0]]->average_loyalty() > COLLECT_TAX_LOYALTY_DECREASE ? SE_PUEDE : FALTA_LEALTAD;

	case SIM_ORDEN_SUBVENCIONAR:
	{
		Town *t = pueblo(d[0]);
		if( !t || !foto_a_la_vista('p', d[0]) )
			return NO_ESTA;
		if( t->nation_recno == jugador() ? !t->has_linked_own_camp : !t->can_grant_to_non_own_town(jugador()) )
			return FALTA_FUERTE;
		return yo->cash > 0 ? SE_PUEDE : FALTA_DINERO;
	}
	case SIM_ORDEN_IMPUESTO_AUTOMATICO:
	case SIM_ORDEN_SUBVENCION_AUTOMATICA:
		if( d[1] && (d[1] < 30 || d[1] > 100 || d[1] % 10) )
			return MAL_PEDIDA;
		if( !d[0] )
			return SE_PUEDE;
		m = mio(pueblo(d[0]));
		return m ? m : town_array[d[0]]->has_linked_own_camp ? SE_PUEDE : FALTA_FUERTE;

	// ------------------------------------------------- espías adentro de algo

	case SIM_ORDEN_CAMBIAR_MISION:
	case SIM_ORDEN_SACAR_ESPIA:
	case SIM_ORDEN_PREMIAR_ESPIA:
	case SIM_ORDEN_ASESINAR:
	case SIM_ORDEN_TOMAR_CON_ESPIA:
	{
		Spy *e = espia_adentro(d[0]);
		if( !e )
			return NO_ESTA;
		if( o.tipo == SIM_ORDEN_SACAR_ESPIA || o.tipo == SIM_ORDEN_PREMIAR_ESPIA )
			return SE_PUEDE;
		if( e->spy_place == SPY_TOWN )
			return o.tipo == SIM_ORDEN_CAMBIAR_MISION && town_array[e->spy_place_para]->nation_recno != jugador() ? SE_PUEDE : NO_CORRESPONDE;
		Firm *f = firm_array[e->spy_place_para];
		if( f->own_firm() )
			return NO_CORRESPONDE;
		if( o.tipo == SIM_ORDEN_CAMBIAR_MISION )
			return f->firm_id != FIRM_INN ? SE_PUEDE : NO_CORRESPONDE;
		if( o.tipo == SIM_ORDEN_TOMAR_CON_ESPIA )
			return e->can_capture_firm() ? SE_PUEDE : NO_CORRESPONDE;
		if( !f->nation_recno || !firm_res[f->firm_id]->need_overseer )
			return NO_CORRESPONDE;
		return !f->overseer_recno ? NO_ESTA : unit_array[f->overseer_recno]->true_nation_recno() != jugador() ? SE_PUEDE : NO_CORRESPONDE;
	}
	case SIM_ORDEN_DELATAR:
	{
		// esté donde esté: si lo sacaron con el informe abierto, en el 2D igual puede caer (RemoteMsg::spy_exposed no mira nada más)
		if( d[0] < 1 || d[0] > spy_array.size() || spy_array.is_deleted(d[0]) || spy_array[d[0]]->true_nation_recno != jugador() )
			return NO_ESTA;
		return SE_PUEDE;
	}
	case SIM_ORDEN_TOMAR_EDIFICIO:
	{
		Firm *f = edificio(d[0]);
		return !f || !foto_a_la_vista('e', d[0]) ? NO_ESTA : f->can_worker_capture(jugador()) ? SE_PUEDE : NO_CORRESPONDE;
	}
	case SIM_ORDEN_SOBORNAR:
	{
		static const int montos[] = { 500, 1000, 1500, 2000, 3000, 4000 };		// bribe_amount_array, OFIRMIF3.cpp
		Firm *f = edificio(d[0]);
		Spy *e = espia_adentro(d[1]);
		if( !f || !e || e->spy_place != SPY_FIRM || e->spy_place_para != d[0] || (d[2] && !trabajador(f, d[2])) )
			return NO_ESTA;
		if( !d[2] && !f->overseer_recno )
			return FALTA_JEFE;
		if( std::find(montos, montos+6, d[3]) == montos+6 )
			return MAL_PEDIDA;
		return f->own_firm() ? NO_CORRESPONDE : f->can_spy_bribe(d[2], jugador()) ? SE_PUEDE : NO_SE_SOBORNA;
	}

	// ------------------------------------------------- reinos

	case SIM_ORDEN_PROPONER:
		return d[1] == TALK_SURRENDER ? MAL_PEDIDA : proponer(d[0], d[1], d[2], d[3]);		// para eso está RENDIRSE

	case SIM_ORDEN_RENDIRSE:
		return proponer(d[0], TALK_SURRENDER, 1, 0);

	case SIM_ORDEN_CONTESTAR:
	{
		if( talk_res.is_talk_msg_deleted(d[0]) || talk_res.get_talk_msg(d[0])->to_nation_recno != jugador() )
			return NO_ESTA;
		if( !talk_res.can_reply_talk_msg(d[0]) )
			return NO_CORRESPONDE;
		if( d[1] && !talk_res.get_talk_msg(d[0])->can_accept() )
		{
			int pide = talk_res.get_talk_msg(d[0])->talk_id;		// qué le falta al jugador: TalkMsg::can_accept()
			return pide == TALK_DEMAND_TRIBUTE || pide == TALK_DEMAND_AID ? FALTA_DINERO : pide == TALK_DEMAND_TECH ? FALTA_TECNOLOGIA : FALTA_COMIDA;
		}
		return SE_PUEDE;
	}
	case SIM_ORDEN_ATACABLE:
		if( !reino(d[0]) || d[0] == jugador() )
			return NO_ESTA;
		if( d[1] != 0 && d[1] != 1 )
			return MAL_PEDIDA;
		return yo->get_relation(d[0])->has_contact ? SE_PUEDE : SIN_CONTACTO;

	case SIM_ORDEN_RETIRARSE:
		return SE_PUEDE;
	}
	return MAL_PEDIDA;
}

// Si entra ahí ese tipo de edificio, o un pueblo si tipo es 0
int lugar_para(Unit *u, int tipo, int x, int y)
{
	int ancho = tipo ? firm_res[tipo]->loc_width : STD_TOWN_LOC_WIDTH, alto = tipo ? firm_res[tipo]->loc_height : STD_TOWN_LOC_HEIGHT;
	if( !en_mapa(x, y) || !en_mapa(x+ancho-1, y+alto-1) )		// World::can_build_firm lee afuera del mapa
		return OCUPADO;
	for( int i = 0; i < ancho*alto; i++ )
		if( !world.get_loc(x+i%ancho, y+i/ancho)->explored() )
			return OCUPADO;		// lo mismo siempre: si no, se sabría qué hay en lo que no se exploró
	int res = tipo ? world.can_build_firm(x, y, tipo, u->sprite_recno) : world.can_build_town(x, y, u->sprite_recno);
	if( !res )
		return OCUPADO;
	if( tipo && firm_res[tipo]->tera_type == 4 )		// el puerto: se llega por el lado de la tierra, como en Unit::build_firm
	{
		x += res == 1 || res == 2 ? 1 : res == 4 ? 2 : 0;
		y += res == 1 ? 2 : res == 2 ? 0 : 1;
	}
	return u->region_id() == tierra(x, y) ? SE_PUEDE : NO_LLEGA;
}

// También las que están en obra, como en set_all_research (OF_RESEIF.cpp): empiezan apenas se terminan
static std::vector<int> torres()
{
	std::vector<int> v;
	for( int i = firm_array.size(); i > 0; i-- )
		if( edificio(i) && firm_array[i]->own_firm() && firm_array[i]->firm_id == FIRM_RESEARCH )
			v.push_back(i);
	return v;
}

int32_t orden_revisar(const Orden &o)
{
	Lista v;
	return revisar(o, v);
}

int32_t orden_que_haria(const Orden &o)
{
	Lista v;
	if( o.tipo == SIM_ORDEN_MANDAR && !revisar(o, v) )
		for( const Orden &e : ordenes_de_clic(o, v) )
			if( !orden_revisar(e) )
				return e.tipo;
	return SIM_ORDEN_NINGUNA;
}

// ------------------------------------------------------------------ mandar los mensajes

// Mientras existe, las funciones del juego creen que la partida es en red: en vez de hacer lo que se les pide, lo
// escriben en la cola de salida.
struct EnRed
{
	EnRed()
	{
		remote.send_queue[0].clear();
		remote.connectivity_mode = Remote::MODE_MP_ENABLED;
	}
	~EnRed() { remote.connectivity_mode = Remote::MODE_DISABLED; }
};

// En una partida en red de verdad la cola es la que sale para los demás, y ya tiene el encabezado del cuadro: se aparta mientras tanto
struct ColaAparte
{
	RemoteQueue suya;
	ColaAparte() { suya.swap(remote.send_queue[0]); }
	~ColaAparte() { remote.send_queue[0].clear(); suya.swap(remote.send_queue[0]); }
};

// Lo que hace Remote::process_receive_queue() con los mensajes de un reino
static void procesar_mensajes()
{
	RemoteQueue cola;
	cola.swap(remote.send_queue[0]);
	RemoteQueueTraverse m(cola);
	remote.nation_processing = jugador();
	remote.refused_count = 0;
	for( m.traverse_set_start(); !m.traverse_finish(); m.traverse_next() )
		m.get_remote_msg()->process_msg();
	remote.nation_processing = 0;
	if( remote.refused_count )		// RemoteMsg::is_allowed() pide algo que revisar() no: es un error de uno de los dos
		sim_aviso("el juego no aceptó una orden que estaba bien (%d)", int(remote.refused_id-FIRST_REMOTE_MSG_ID));
}

// La misma cuenta que hace el 2D al cerrar un informe secreto, con su propio azar (misc2), que no es el de la partida. Con la red
// "prendida" no lo delata: pide que se lo delate, y ese pedido acá es la respuesta
bool sorteo_de_espia(int espia)
{
	if( red_viva() )
	{
		ColaAparte aparte;
		info.viewing_spy_recno = espia;
		info.end_viewing_spy();
		return remote.send_queue[0].length() > 0;
	}
	EnRed red;
	info.viewing_spy_recno = espia;
	info.end_viewing_spy();
	bool salio = remote.send_queue[0].length() > 0;
	remote.send_queue[0].clear();
	return salio;
}

static void mensaje(uint32_t id, std::initializer_list<int> datos)
{
	short *p = (short *) remote.new_send_queue_msg(id, datos.size()*sizeof(short));
	for( int d : datos )
		*p++ = d;
}

static void pedir(const Orden &o, Lista &v)
{
	const int32_t *d = o.dato;
	short *lista = v.data();
	int cuantas = v.size();

	switch( o.tipo )
	{
	case SIM_ORDEN_MANDAR:
		for( const Orden &e : ordenes_de_clic(o, v) )
		{
			Lista suyas;
			if( !revisar(e, suyas) )
				pedir(e, suyas);
		}
		break;
	case SIM_ORDEN_MARCHAR:
		por_reino(v, [=](short *u, int n) {
			short *p = (short *) remote.new_send_queue_msg(MSG_UNIT_SET_FORCE_MOVE, (1+n)*sizeof(short));
			*p = n;
			memcpy(p+1, u, n*sizeof(short));
			unit_array.move_to(d[0], d[1], 0, u, n, COMMAND_PLAYER);
		});
		break;
	case SIM_ORDEN_MOVER:
		por_reino(v, [=](short *u, int n) { unit_array.move_to(d[0], d[1], 0, u, n, COMMAND_PLAYER); });
		break;
	case SIM_ORDEN_PUNTO_DE_PASO:
		unit_array.add_way_point(d[0], d[1], lista, cuantas, COMMAND_PLAYER);
		break;
	case SIM_ORDEN_PARAR:
		unit_array.stop(lista, cuantas, COMMAND_PLAYER);
		break;
	case SIM_ORDEN_ATACAR_UNIDAD:
	{
		Unit *u = unit_array[d[0]];
		unit_array.attack(u->next_x_loc(), u->next_y_loc(), 0, lista, cuantas, COMMAND_PLAYER, d[0]);
		break;
	}
	case SIM_ORDEN_ATACAR_EDIFICIO:
		unit_array.attack(firm_array[d[0]]->loc_x1, firm_array[d[0]]->loc_y1, 0, lista, cuantas, COMMAND_PLAYER, 0);
		break;
	case SIM_ORDEN_ATACAR_PUEBLO:
		unit_array.attack(town_array[d[0]]->loc_x1, town_array[d[0]]->loc_y1, 0, lista, cuantas, COMMAND_PLAYER, 0);
		break;
	case SIM_ORDEN_ENTRAR_A_EDIFICIO:
	{
		Firm *f = firm_array[d[0]];
		if( f->firm_id == FIRM_CAMP )
			unit_array.assign_to_camp(f->loc_x1, f->loc_y1, COMMAND_PLAYER, lista, cuantas);
		else
			unit_array.assign(f->loc_x1, f->loc_y1, 0, COMMAND_PLAYER, lista, cuantas);
		break;
	}
	case SIM_ORDEN_ENTRAR_A_PUEBLO:
		unit_array.assign(town_array[d[0]]->loc_x1, town_array[d[0]]->loc_y1, 0, COMMAND_PLAYER, lista, cuantas);
		break;
	case SIM_ORDEN_SUBIR_A_BARCO:
	{
		Unit *b = unit_array[d[0]];
		por_reino(v, [=](short *u, int n) { unit_array.assign_to_ship(b->next_x_loc(), b->next_y_loc(), 0, u, n, COMMAND_PLAYER, d[0]); });
		break;
	}
	case SIM_ORDEN_ASENTAR:
		unit_array.settle(d[0], d[1], 0, COMMAND_PLAYER, lista, cuantas);
		break;
	case SIM_ORDEN_CONSTRUIR:
		unit_array[d[0]]->build_firm(d[2], d[3], d[1], COMMAND_PLAYER);
		break;
	case SIM_ORDEN_VOLVER_AL_FUERTE:
		std::reverse(v.begin(), v.end());		// return_camp() la recorre del final al principio
		unit_array.return_camp(COMMAND_PLAYER, lista, cuantas);
		break;
	case SIM_ORDEN_AGRESIVAS:
		for( short u : v )
			mensaje(MSG_UNIT_CHANGE_AGGRESSIVE_MODE, { u, d[0] });
		break;
	case SIM_ORDEN_PREMIAR:
		for( short u : v )
			mensaje(MSG_UNIT_REWARD, { u, jugador() });
		break;
	case SIM_ORDEN_DESBANDAR:
		for( short u : v )
			unit_array[u]->resign(COMMAND_PLAYER);
		break;
	case SIM_ORDEN_ASCENDER:
		mensaje(MSG_UNIT_SET_RANK, { d[0], RANK_GENERAL });
		break;
	case SIM_ORDEN_DEGRADAR:
		mensaje(MSG_UNIT_SET_RANK, { d[0], RANK_SOLDIER });
		break;
	case SIM_ORDEN_CORONAR:
		mensaje(MSG_UNIT_SUCCEED_KING, { d[0], jugador() });
		break;
	case SIM_ORDEN_PODER_DIVINO:
	{
		Unit *u = unit_array[d[0]];
		bool lluvia = ((UnitGod *) u)->god_id == GOD_VIKING && d[1] == 1;		// cae donde está él
		u->go_cast_power(lluvia ? u->next_x_loc() : d[2], lluvia ? u->next_y_loc() : d[3], d[1], COMMAND_PLAYER);
		break;
	}
	case SIM_ORDEN_DISFRAZAR:
		for( short u : v )
			unit_array[u]->spy_change_nation(d[0], COMMAND_PLAYER);
		break;
	case SIM_ORDEN_AVISAR_DESERCION:
		for( short u : v )
			mensaje(MSG_SPY_CHANGE_NOTIFY_FLAG, { unit_array[u]->spy_recno, d[0] });
		break;
	case SIM_ORDEN_DEJAR_DE_ESPIAR:
		for( short u : v )
			mensaje(MSG_SPY_DROP_IDENTITY, { unit_array[u]->spy_recno });
		break;

	case SIM_ORDEN_PARADA:
	{
		Unit *u = unit_array[d[0]];
		Firm *f = firm_array[d[2]];
		if( clase(u) == UNIT_CLASS_CARAVAN )
			((UnitCaravan *) u)->set_stop(d[1], f->center_x, f->center_y, COMMAND_PLAYER);
		else
			((UnitMarine *) u)->set_stop(d[1], f->center_x, f->center_y, COMMAND_PLAYER);
		break;
	}
	case SIM_ORDEN_QUITAR_PARADA:
		if( clase(unit_array[d[0]]) == UNIT_CLASS_CARAVAN )
			((UnitCaravan *) unit_array[d[0]])->del_stop(d[1], COMMAND_PLAYER);
		else
			((UnitMarine *) unit_array[d[0]])->del_stop(d[1], COMMAND_PLAYER);
		break;
	case SIM_ORDEN_CARGAR_EN_PARADA:
		if( clase(unit_array[d[0]]) == UNIT_CLASS_CARAVAN )
			((UnitCaravan *) unit_array[d[0]])->set_stop_pick_up(d[1], d[2], COMMAND_PLAYER);
		else
			((UnitMarine *) unit_array[d[0]])->set_stop_pick_up(d[1], d[2], COMMAND_PLAYER);
		break;
	case SIM_ORDEN_COPIAR_RUTA:
		if( clase(unit_array[d[0]]) == UNIT_CLASS_CARAVAN )
			((UnitCaravan *) unit_array[d[0]])->copy_route(d[1], COMMAND_PLAYER);
		else
			((UnitMarine *) unit_array[d[0]])->copy_route(d[1], COMMAND_PLAYER);
		break;
	case SIM_ORDEN_COMERCIO_AUTOMATICO:
		mensaje(MSG_U_SHIP_CHANGE_MODE, { d[0], d[1] });
		break;
	case SIM_ORDEN_DESEMBARCAR:
		((UnitMarine *) unit_array[d[0]])->unload_all_units(COMMAND_PLAYER);
		break;
	case SIM_ORDEN_DESEMBARCAR_A_UNO:
		((UnitMarine *) unit_array[d[0]])->unload_unit(d[1], COMMAND_PLAYER);
		break;

	case SIM_ORDEN_VENDER:
		firm_array[d[0]]->sell_firm(COMMAND_PLAYER);
		break;
	case SIM_ORDEN_DEMOLER:
		firm_array[d[0]]->destruct_firm(COMMAND_PLAYER);
		break;
	case SIM_ORDEN_CANCELAR_OBRA:
		firm_array[d[0]]->cancel_construction(COMMAND_PLAYER);
		break;
	case SIM_ORDEN_PEDIR_REPARACION:
		firm_array[d[0]]->send_idle_builder_here(COMMAND_PLAYER);
		break;
	case SIM_ORDEN_SACAR_CONSTRUCTOR:
		if( firm_array[d[0]]->own_firm() )		// si es un espía en uno ajeno, sin_mensaje()
			mensaje(MSG_FIRM_MOBL_BUILDER, { d[0] });
		break;
	case SIM_ORDEN_SACAR_TRABAJADOR:
		firm_array[d[0]]->mobilize_worker(d[1], COMMAND_PLAYER);
		break;
	case SIM_ORDEN_SACAR_TRABAJADORES:
		firm_array[d[0]]->mobilize_all_workers(COMMAND_PLAYER);
		break;
	case SIM_ORDEN_SACAR_JEFE:
		mensaje(MSG_FIRM_MOBL_OVERSEER, { d[0] });
		break;
	case SIM_ORDEN_PREMIAR_EN_EDIFICIO:
		firm_array[d[0]]->reward(d[1], COMMAND_PLAYER);
		break;
	case SIM_ORDEN_MUDAR_TRABAJADOR:
		firm_array[d[0]]->set_worker_home_town(d[2], COMMAND_PLAYER, d[1]);
		break;
	case SIM_ORDEN_TRAER_GENTE:
		firm_array[d[0]]->pull_town_people(d[1], COMMAND_PLAYER, d[2], 1);
		break;
	case SIM_ORDEN_ENLAZAR_EDIFICIOS:
	{
		Firm *f = firm_array[d[0]];
		f->toggle_firm_link(enlace(f->linked_firm_array, f->linked_firm_count, d[1]), d[2] != 0, COMMAND_PLAYER);
		break;
	}
	case SIM_ORDEN_ENLAZAR_EDIFICIO:
	{
		Firm *f = firm_array[d[0]];
		f->toggle_town_link(enlace(f->linked_town_array, f->linked_town_count, d[1]), d[2] != 0, COMMAND_PLAYER);
		break;
	}
	case SIM_ORDEN_ENLAZAR_PUEBLO:
	{
		Town *t = town_array[d[0]];
		t->toggle_firm_link(enlace(t->linked_firm_array, t->linked_firm_count, d[1]), d[2] != 0, COMMAND_PLAYER);
		break;
	}

	case SIM_ORDEN_PATRULLAR:
		mensaje(MSG_F_CAMP_PATROL, { d[0] });
		break;
	case SIM_ORDEN_DEFENDER:
		mensaje(MSG_F_CAMP_TOGGLE_PATROL, { d[0], d[1] });
		break;
	case SIM_ORDEN_CONTRATAR:
	{
		InnUnit &u = ((FirmInn *) firm_array[d[0]])->inn_unit_array[d[1]-1];
		mensaje(MSG_F_INN_HIRE, { d[0], u.unit_id, u.skill.combat_level, u.skill.skill_id, u.skill.skill_level, u.hire_cost, u.spy_recno, jugador() });
		break;
	}
	case SIM_ORDEN_TIRAR_MERCADERIA:
		mensaje(MSG_F_MARKET_SCRAP, { d[0], d[1]-1 });
		break;
	case SIM_ORDEN_CAMBIAR_REPOSICION:
		mensaje(MSG_F_MARKET_RESTOCK, { d[0] });
		break;
	case SIM_ORDEN_CONTRATAR_CARAVANA:
		((FirmMarket *) firm_array[d[0]])->hire_caravan(COMMAND_PLAYER);
		break;
	case SIM_ORDEN_INVESTIGAR:
		((FirmResearch *) firm_array[d[0]])->start_research(d[1], COMMAND_PLAYER);
		break;
	case SIM_ORDEN_INVESTIGAR_EN_TODAS:
		for( int f : torres() )
			((FirmResearch *) firm_array[f])->start_research(d[0], COMMAND_PLAYER);
		break;
	case SIM_ORDEN_FABRICAR:
		mensaje(firm_array[d[0]]->firm_id == FIRM_HARBOR ? MSG_F_HARBOR_BUILD_SHIP : MSG_F_WAR_BUILD_WEAPON, { d[0], d[1], d[2] });
		break;
	case SIM_ORDEN_QUITAR_DE_LA_COLA:
		if( firm_array[d[0]]->firm_id == FIRM_HARBOR )
			mensaje(MSG_F_HARBOR_BUILD_SHIP, { d[0], -d[1], d[2] });
		else
			mensaje(MSG_F_WAR_CANCEL_WEAPON, { d[0], d[1], d[2] });
		break;
	case SIM_ORDEN_CANCELAR_FABRICACION:
		mensaje(firm_array[d[0]]->firm_id == FIRM_HARBOR ? MSG_F_HARBOR_SKIP_SHIP : MSG_F_WAR_SKIP_WEAPON, { d[0] });
		break;
	case SIM_ORDEN_ZARPAR:
		((FirmHarbor *) firm_array[d[0]])->sail_ship(d[1], COMMAND_PLAYER);
		break;
	case SIM_ORDEN_PRODUCIR:
		mensaje(MSG_F_FACTORY_CHG_PROD, { d[0], d[1] });
		break;
	case SIM_ORDEN_PRODUCIR_SOLA:
		mensaje(MSG_F_FACTORY_CHG_PROD, { d[0], MAX_PRODUCT + (d[1] ? 1 : 2) });
		break;
	case SIM_ORDEN_INVOCAR_DIOS:
		mensaje(MSG_F_BASE_INVOKE_GOD, { d[0] });
		break;

	case SIM_ORDEN_RECLUTAR:
		town_array[d[0]]->recruit(-1, d[1], COMMAND_PLAYER);
		break;
	case SIM_ORDEN_ENTRENAR:
		mensaje(MSG_TOWN_RECRUIT, { d[0], d[1], d[2], d[3] });
		break;
	case SIM_ORDEN_QUITAR_ENTRENAMIENTO:
		mensaje(MSG_TOWN_RECRUIT, { d[0], d[1], -1, d[2] });
		break;
	case SIM_ORDEN_CANCELAR_ENTRENAMIENTO:
		mensaje(MSG_TOWN_SKIP_RECRUIT, { d[0] });
		break;
	case SIM_ORDEN_MIGRAR:
		town_array[d[0]]->migrate_to(d[1], COMMAND_PLAYER, d[2], d[3]);
		break;
	case SIM_ORDEN_COBRAR_IMPUESTO:
		town_array[d[0]]->collect_tax(COMMAND_PLAYER);
		break;
	case SIM_ORDEN_SUBVENCIONAR:
		if( town_array[d[0]]->nation_recno == jugador() )
			town_array[d[0]]->reward(COMMAND_PLAYER);
		else
			town_array[d[0]]->grant_to_non_own_town(jugador(), COMMAND_PLAYER);
		break;
	case SIM_ORDEN_IMPUESTO_AUTOMATICO:
		mensaje(MSG_TOWN_AUTO_TAX, { d[0] ? d[0] : -jugador(), d[1] });
		break;
	case SIM_ORDEN_SUBVENCION_AUTOMATICA:
		mensaje(MSG_TOWN_AUTO_GRANT, { d[0] ? d[0] : -jugador(), d[1] });
		break;

	case SIM_ORDEN_CAMBIAR_MISION:
		mensaje(MSG_SPY_CYCLE_ACTION, { d[0] });
		break;
	case SIM_ORDEN_SACAR_ESPIA:
		mensaje(spy_array[d[0]]->spy_place == SPY_TOWN ? MSG_SPY_LEAVE_TOWN : MSG_SPY_LEAVE_FIRM, { d[0] });
		break;
	case SIM_ORDEN_PREMIAR_ESPIA:
		spy_array[d[0]]->reward(COMMAND_PLAYER);
		break;
	case SIM_ORDEN_ASESINAR:
		spy_array[d[0]]->assassinate(firm_array[spy_array[d[0]]->spy_place_para]->overseer_recno, COMMAND_PLAYER);
		break;
	case SIM_ORDEN_DELATAR:
		mensaje(MSG_SPY_EXPOSED, { d[0] });
		break;
	case SIM_ORDEN_TOMAR_CON_ESPIA:
		mensaje(MSG_SPY_CAPTURE_FIRM, { d[0] });
		break;
	case SIM_ORDEN_TOMAR_EDIFICIO:
		mensaje(MSG_FIRM_CAPTURE, { d[0], jugador() });
		break;
	case SIM_ORDEN_SOBORNAR:
		mensaje(MSG_FIRM_BRIBE, { d[0], d[1], d[2], d[3] });
		break;

	case SIM_ORDEN_PROPONER:
	case SIM_ORDEN_RENDIRSE:
	{
		TalkMsg m;
		memset((void *) &m, 0, sizeof(m));
		m.from_nation_recno = jugador();
		m.to_nation_recno = d[0];
		m.talk_id = o.tipo == SIM_ORDEN_RENDIRSE ? int(TALK_SURRENDER) : d[1];
		m.talk_para1 = o.tipo == SIM_ORDEN_RENDIRSE ? 1 : d[2];
		m.talk_para2 = o.tipo == SIM_ORDEN_RENDIRSE ? 0 : d[3];
		talk_res.send_talk_msg(&m, COMMAND_PLAYER);
		break;
	}
	case SIM_ORDEN_CONTESTAR:
		talk_res.reply_talk_msg(d[0], d[1] ? REPLY_ACCEPT : REPLY_REJECT, COMMAND_PLAYER);
		break;
	case SIM_ORDEN_ATACABLE:
		nation_array[jugador()]->set_relation_should_attack(d[0], d[1], COMMAND_PLAYER);
		break;
	}
}

// Lo que no viaja por la red porque el 2D lo hace directo, también en una partida de varios
static void sin_mensaje(const Orden &o)
{
	if( o.tipo == SIM_ORDEN_SACAR_CONSTRUCTOR && !firm_array[o.dato[0]]->own_firm() )
		firm_array[o.dato[0]]->set_builder(0);
	if( o.tipo == SIM_ORDEN_RETIRARSE )
		game.game_end(0, 0, 0, 1);
}

// ------------------------------------------------------------------ la cola y la grabación

struct Anotada
{
	int32_t  cuadro;
	uint32_t azar;			// el generador justo antes: si al repetirla es otro, la partida ya no es la misma
	Orden    orden;
	bool     repetida;		// viene de una grabación
};

static std::deque<Anotada>  cola;			// esperan el próximo paso
static std::deque<Anotada>  por_repetir;	// las de la grabación que todavía no llegaron
static std::vector<Anotada> hechas;			// las que ya entraron, sirvieran o no
static std::string          encabezado;		// qué partida es: lo escribe sim.cpp
static bool                 separada;

void ordenes_empezar(const std::string &partida)
{
	cola.clear();
	hechas.clear();
	encabezado = partida;
	separada = false;
}

int32_t orden_encolar(const Orden &o)
{
	if( !por_repetir.empty() )
		return REPITIENDO;
	int32_t m = orden_revisar(o);
	if( !m )
		cola.push_back({ 0, 0, o, false });
	return m;
}

bool ordenes_se_va()
{
	return std::any_of(cola.begin(), cola.end(), [](const Anotada &a) { return a.orden.tipo == SIM_ORDEN_RETIRARSE; });
}

// Antes de Sys::process(), que es cuando el 2D ya atendió los clics
void ordenes_aplicar()
{
	int32_t cuadro = sys.frame_count - 1;

	while( !por_repetir.empty() && por_repetir.front().cuadro <= cuadro )
	{
		cola.push_back(por_repetir.front());
		por_repetir.pop_front();
	}
	while( !cola.empty() && (cola.front().orden.tipo || !(sys.signal_exit_flag || game.result.pending)) )	// seguir espera a termino()
	{
		Anotada a = cola.front();
		cola.pop_front();
		uint32_t azar = misc.get_random_seed();
		if( a.repetida && !separada && (a.cuadro != cuadro || a.azar != azar || !a.orden.tipo) )
		{
			separada = true;
			sim_aviso("la repetición ya no es la partida grabada: se separó antes del cuadro %d", cuadro);
		}
		if( !a.orden.tipo )		// en la partida grabada hubo un final, y en esta no: no hay nada que seguir
			continue;
		hechas.push_back({ cuadro, azar, a.orden, false });
		if( a.orden.tipo == DEJAR_LECCION )
		{
			game.game_mode = GAME_SINGLE_PLAYER;
			continue;
		}

		Lista v;
		if( int m = revisar(a.orden, v) )		// una anterior de la misma cola cambió algo
		{
			eventos_no_se_pudo(a.orden.tipo, m);
			continue;
		}
		if( red_viva() )		// viaja con lo de este cuadro, y entra en todas las PC a la vez, unos pasos después
		{
			if( a.orden.tipo == SIM_ORDEN_SACAR_CONSTRUCTOR && !firm_array[a.orden.dato[0]]->own_firm() )
				continue;		// el 2D lo hace directo: en red, sólo de este lado, y las partidas dejarían de ser iguales
			pedir(a.orden, v);
			if( a.orden.tipo == SIM_ORDEN_RETIRARSE )
				sin_mensaje(a.orden);
			continue;
		}
		{
			EnRed red;
			pedir(a.orden, v);
		}
		procesar_mensajes();
		if( a.orden.tipo == SIM_ORDEN_SACAR_ESPIA && !spy_array.is_deleted(a.orden.dato[0]) && spy_array[a.orden.dato[0]]->spy_place == SPY_MOBILE )
		{
			sim_events.select_none();		// que quede elegido, como los demás que salen: el 2D no lo hace, y no se sabe dónde quedó
			sim_events.select_unit(spy_array[a.orden.dato[0]]->spy_place_para, 1);
		}
		if( a.orden.tipo == SIM_ORDEN_SACAR_CONSTRUCTOR || a.orden.tipo == SIM_ORDEN_RETIRARSE )
			sin_mensaje(a.orden);
	}
}

void ordenes_seguir()
{
	hechas.push_back({ int32_t(sys.frame_count - 1), uint32_t(misc.get_random_seed()), Orden(), false });
}

// Lo que hace el botón del 2D: la partida sigue, y desde ahí la computadora juega como siempre. Entra en el momento, porque entre un paso y otro no pasa nada
bool orden_dejar_leccion()
{
	if( game.game_mode != GAME_TUTORIAL || !por_repetir.empty() )
		return false;
	Orden o = Orden();
	o.tipo = DEJAR_LECCION;
	hechas.push_back({ int32_t(sys.frame_count - 1), uint32_t(misc.get_random_seed()), o, false });
	game.game_mode = GAME_SINGLE_PLAYER;
	return true;
}

// Si en la partida grabada la persona siguió después de este final
bool ordenes_toca_seguir()
{
	std::deque<Anotada> &donde = cola.empty() ? por_repetir : cola;		// si se rindió, ya pasó a la cola junto con esa orden
	if( donde.empty() || donde.front().orden.tipo || donde.front().cuadro > int32_t(sys.frame_count - 1) )
		return false;
	donde.pop_front();
	return true;
}

const char *ordenes_grabacion()
{
	static std::string texto;
	texto = encabezado;
	for( const Anotada &a : hechas )
	{
		char s[120];
		snprintf(s, sizeof(s), "%d %08x %s", a.cuadro, a.azar, tabla[a.orden.tipo].nombre);
		texto += s;
		for( int i = 0; i < tabla[a.orden.tipo].cantidad; i++ )
			texto += " " + std::to_string(a.orden.dato[i]);
		if( tabla[a.orden.tipo].lista )
		{
			texto += " :";
			for( int32_t u : a.orden.unidades )
				texto += " " + std::to_string(u);
		}
		texto += "\n";
	}
	return texto.c_str();
}

// Un renglón de una grabación. Falso si no se entiende
bool ordenes_leer(const char *renglon)
{
	Anotada a = {};
	a.repetida = true;
	char nombre[40];
	int leido;

	if( sscanf(renglon, "%d %x %39s%n", &a.cuadro, &a.azar, nombre, &leido) != 3 )
		return false;
	while( a.orden.tipo < CUANTAS_EN_LA_TABLA && strcmp(nombre, tabla[a.orden.tipo].nombre) )
		a.orden.tipo++;
	if( a.orden.tipo == CUANTAS_EN_LA_TABLA || (!por_repetir.empty() && a.cuadro < por_repetir.back().cuadro) )
		return false;

	char *p = const_cast<char *>(renglon) + leido, *fin;
	for( int i = 0; i < tabla[a.orden.tipo].cantidad; i++, p = fin )
	{
		a.orden.dato[i] = strtol(p, &fin, 10);
		if( fin == p )
			return false;
	}
	if( tabla[a.orden.tipo].lista )
	{
		p += strspn(p, " ");
		if( *p++ != ':' )
			return false;
		for( long u = strtol(p, &fin, 10); fin != p; p = fin, u = strtol(p, &fin, 10) )
			a.orden.unidades.push_back(u);
	}
	if( p[strspn(p, " \r\n")] )
		return false;
	por_repetir.push_back(a);
	return true;
}

void ordenes_olvidar()
{
	por_repetir.clear();
}
