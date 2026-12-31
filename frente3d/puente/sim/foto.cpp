// La foto: copia lo que el jugador puede ver a los registros planos de sim.h. GPL-3.0-or-later.
//
// Qué se copia y de dónde: docs/analisis/03, secciones 2 a 4. Sólo lee. Prohibido acá, porque cambia algo:
// misc.random, draw(), update_abs_pos(), set_rank_data(), el cursor de los DynArray (start, fwd, go, recno,
// operator()) y nation_name(), que escribe en el reino.
//
// El ocultamiento copia las condiciones del dibujo 2D: ZoomMatrix::draw_objects (OWORLD_Z.cpp), Unit::draw y
// Unit::is_shealth (OUNITDRW.cpp), Sprite::is_shealth (OSPRITE.cpp) y should_show_info() de cada clase.
#include "interno.h"

#include <ALL.h>
#include <OBULLET.h>
#include <OB_PROJ.h>
#include <OCONFIG.h>
#include <OEFFECT.h>
#include <OFILE.h>
#include <OFIRM.h>
#include <OFIRMDIE.h>
#include <OFIRMRES.h>
#include <OF_FACT.h>
#include <OF_MARK.h>
#include <OF_MINE.h>
#include <OGAME.h>
#include <OINFO.h>
#include <ONATION.h>
#include <OROCK.h>
#include <OROCKRES.h>
#include <OSITE.h>
#include <OSPRITE.h>
#include <OSPRTRES.h>
#include <OSPY.h>
#include <OSYS.h>
#include <OTERRAIN.h>
#include <OTORNADO.h>
#include <OTOWN.h>
#include <OTOWNRES.h>
#include <OUNIT.h>
#include <OUNITRES.h>
#include <OU_CART.h>
#include <OU_GOD.h>
#include <OU_MARI.h>
#include <OWORLD.h>

#include <algorithm>
#include <string.h>
#include <vector>

#define SIM_CAMPO(nombre) + 1
#define SIM_LISTA(plural, Tipo, X) \
	static_assert(sizeof(Sim##Tipo) == sizeof(int32_t) * (0 SIM_CAMPOS_##X(SIM_CAMPO)), "un registro con huecos"); \
	static std::vector<Sim##Tipo> plural;
SIM_LISTAS(SIM_LISTA)
#undef SIM_LISTA
#undef SIM_CAMPO

static SimFoto foto;
static int32_t numero;			// de la foto en curso
static bool    primera;

// ------------------------------------------------------------------ quién es quién
//
// Los recno se reciclan (DynArrayB). Un objeto conserva su id mientras su recno siga ocupado por algo con la
// misma clave.

struct Rastro
{
	int32_t id;
	int64_t clave;				// -1 = libre
	int32_t x, y, altura;		// donde estaba en la última foto en la que se vio
	int32_t visto;				// el número de esa foto
};

typedef std::vector<Rastro> Rastros;

static Rastros rastro_unidades, rastro_edificios, rastro_pueblos, rastro_proyectiles, rastro_efectos,
	rastro_tornados, rastro_sitios, rastro_rocas, rastro_suelos, rastro_ruinas;
static int32_t ultimo_id;

static Rastro &seguir(Rastros &rastros, int recno, int64_t clave)
{
	static const Rastro libre = { 0, -1, 0, 0, 0, 0 };
	if( (int) rastros.size() <= recno )
		rastros.resize(recno+32, libre);
	Rastro &r = rastros[recno];
	if( r.clave != clave )
	{
		r = libre;
		r.clave = clave;
		if( clave != -1 )
			r.id = ++ultimo_id;
	}
	return r;
}

// Desde dónde interpolar. Hay que saltar si no estaba en la foto anterior o si salió de adentro de algo, que es
// lo mismo: adentro no se la ve (03, sección 1.5).
template <class Registro> static void desde_antes(Registro &d, Rastro &r)
{
	d.seguida = r.visto == numero-1 && !primera;
	d.x_antes = d.seguida ? r.x : d.x;
	d.y_antes = d.seguida ? r.y : d.y;
	r.x = d.x;
	r.y = d.y;
	r.visto = numero;
}

// ------------------------------------------------------------------ qué se ve

static int  jugador;			// 0: no hay a quién ocultarle nada
static bool muestra_todo;		// el truco show_ai_info
static bool hay_fenix;			// el jugador tiene uno, que revela lo que hay debajo

static bool en_mapa(int x, int y)
{
	return x >= 0 && y >= 0 && x < SIM_MAPA && y < SIM_MAPA;
}

static bool explorado(int x, int y)
{
	return en_mapa(x, y) && world.get_loc(x, y)->explored();
}

static bool explorado(int x1, int y1, int x2, int y2)
{
	for( int y = y1; y <= y2; y++ )
		for( int x = x1; x <= x2; x++ )
			if( explorado(x, y) )
				return true;
	return false;
}

// is_shealth() no alcanza: con la niebla apagada y el mapa sin explorar no oculta nada, y el 2D tapa todo con negro
static bool a_la_vista(Sprite *s)
{
	return s->cur_x >= 0 && explorado((s->cur_x+16) >> 5, (s->cur_y+16) >> 5) && !s->is_shealth();
}

static bool a_la_vista(Unit *u)
{
	return u->is_visible() && explorado((u->cur_x+16) >> 5, (u->cur_y+16) >> 5)
		&& en_mapa(u->next_x_loc(), u->next_y_loc()) && !u->is_shealth();
}

// should_show_info() recorre todas las unidades buscando un fénix del jugador: con cientos de unidades se come la
// foto. Se la llama sólo si puede dar que sí por algo que no se vio antes.
static bool muestra_datos(Unit *u)
{
	return !jugador || muestra_todo || u->is_own() || (hay_fenix && u->should_show_info());
}

static bool muestra_datos(Firm *f)
{
	return !jugador || muestra_todo || f->nation_recno == jugador || f->player_spy_count > 0
		|| ((hay_fenix || f->builder_recno || f->have_own_workers(1)) && f->should_show_info());
}

static void mirar_como(int jugadorActual)
{
	jugador = jugadorActual;
	muestra_todo = config.show_ai_info != 0;
	hay_fenix = false;
	for( int i = 1; i <= unit_array.size() && jugador && !hay_fenix; i++ )
	{
		Unit *u = (Unit *) unit_array.get_ptr(i);
		hay_fenix = u && u->unit_id == UNIT_PHOENIX && u->nation_recno == jugador;
	}
}

bool foto_a_la_vista(int clase, int recno)
{
	if( recno < 1 )
		return false;
	switch( clase )
	{
	case 'u':
		return recno <= unit_array.size() && unit_array.get_ptr(recno) && a_la_vista((Unit *) unit_array.get_ptr(recno));
	case 'e':
	{
		Firm *f = recno <= firm_array.size() ? (Firm *) firm_array.get_ptr(recno) : NULL;
		return f && explorado(f->loc_x1, f->loc_y1, f->loc_x2, f->loc_y2);
	}
	case 'p':
	{
		Town *t = recno <= town_array.size() ? (Town *) town_array.get_ptr(recno) : NULL;
		return t && explorado(t->loc_x1, t->loc_y1, t->loc_x2, t->loc_y2);
	}
	case 'r':
		return recno <= nation_array.size() && !nation_array.is_deleted(recno);
	}
	return false;
}

template <class Registro> static bool figura(const std::vector<Registro> &lista, int recno)
{
	return std::any_of(lista.begin(), lista.end(), [=](const Registro &r) { return r.recno == recno; });
}

bool foto_estaba(int clase, int recno)
{
	return clase == 'u' ? figura(unidades, recno) : clase == 'e' ? figura(edificios, recno) : clase == 's' ? figura(sitios, recno)
		: clase == 'p' && figura(pueblos, recno);
}

// Los que se fueron desde la última foto: se anotan con lo que esa foto decía de ellos, que es lo que se veía
static std::vector<SimBaja> se_fueron;

const SimEdificio *foto_edificio(int recno)
{
	for( const SimEdificio &e : edificios )
		if( e.recno == recno )
			return &e;
	return NULL;
}

void foto_baja(int recno, int motivo)
{
	const SimEdificio *e = foto_edificio(recno);
	if( e && std::none_of(se_fueron.begin(), se_fueron.end(), [=](const SimBaja &b) { return b.id == e->id; }) )
		se_fueron.push_back({ e->id, recno, motivo });
}

static std::vector<SimLicenciada> licenciaron;		// lo mismo, con las unidades

const SimUnidad *foto_unidad(int recno)
{
	for( const SimUnidad &u : unidades )
		if( u.recno == recno )
			return &u;
	return NULL;
}

void foto_licenciada(int recno)
{
	const SimUnidad *u = foto_unidad(recno);
	if( u && std::none_of(licenciaron.begin(), licenciaron.end(), [=](const SimLicenciada &l) { return l.id == u->id; }) )
		licenciaron.push_back({ u->id, recno });
}

static std::vector<SimAsustada> asustaron;

// Lo que pasa entre dos reinos ajenos no se cuenta: el jugador no lo sabría
void foto_asustada(int recno, int dios)
{
	const SimUnidad *u = foto_unidad(recno), *d = foto_unidad(dios);
	if( u && d && (!jugador || u->reino == jugador || d->reino == jugador) )
		asustaron.push_back({ u->id, d->id });
}

// ------------------------------------------------------------------ móviles

// Qué cuadro de su animación muestra y cuántos tiene, como Sprite::cur_sprite_frame. Parada puede arrastrar un
// cur_frame de cuando marchaba: el 2D muestra el primero.
template <class Registro> static void animacion(Registro &d, Sprite *s)
{
	SpriteInfo *info = s->sprite_info;
	int dir = s->cur_dir, dir8 = s->cur_dir & 7, guardia = s->guard_count;

	d.accion = s->cur_action;
	d.cuadro = s->cur_frame;
	switch( s->cur_action )
	{
	case SPRITE_ATTACK:
		d.cuadros = info->attack_array[s->cur_attack][dir8].frame_count;
		break;
	case SPRITE_TURN:
	case SPRITE_IDLE:
	case SPRITE_WAIT:
		d.cuadros = info->stop_array[dir].frame_count;
		if( d.cuadro > d.cuadros )
			d.cuadro = 1;
		break;
	case SPRITE_DIE:
		d.cuadros = info->die.first_frame_recno ? info->die.frame_count : info->move_array[dir].frame_count;
		guardia = 0;
		break;
	default:
		d.cuadros = guardia ? info->guard_move_array[dir8].frame_count : info->move_array[dir].frame_count;
		guardia = 0;
	}
	if( guardia )
	{
		d.cuadros = info->guard_stop_array[dir8].frame_count;
		d.cuadro = std::min(guardia, d.cuadros);
	}
	d.cuadros = std::max(d.cuadros, 1);
	d.cuadro = std::max(d.cuadro, 1);
}

static void sacar_unidades()
{
	unidades.clear();
	for( int i = 1; i <= unit_array.size(); i++ )
	{
		Unit *u = (Unit *) unit_array.get_ptr(i);		// no is_deleted(): da por borradas a las que están muriendo
		Rastro &r = seguir(rastro_unidades, i, u ? (int64_t) u->unit_id << 16 | u->name_id : -1);
		if( !u || !a_la_vista(u) )
			continue;

		UnitInfo *info = unit_res[u->unit_id];
		bool espia = u->is_own_spy();
		bool propia = jugador && u->is_own();
		SimUnidad d;
		memset(&d, 0, sizeof(d));
		d.id = r.id;
		d.recno = i;
		d.tipo = u->unit_id;
		d.nombre = u->name_id;
		d.clase = info->unit_class;
		d.movil = u->mobile_type;
		d.sprite = u->sprite_id;
		d.reino = u->nation_recno;
		d.raza = u->race_id;
		d.x = u->cur_x;
		d.y = u->cur_y;
		desde_antes(d, r);
		d.ocupa_x = u->next_x;
		d.ocupa_y = u->next_y;
		bool camino = propia || muestra_todo || !jugador;		// UnitArray::draw_dot
		d.va_x = camino ? u->go_x : u->next_x;
		d.va_y = camino ? u->go_y : u->next_y;
		d.dir = u->cur_dir;
		d.dir_final = u->final_dir;
		d.giro = u->turn_delay;
		d.velocidad = u->sprite_info->speed;
		animacion(d, u);
		d.ataque = u->cur_attack;
		d.espera = u->remain_attack_delay;
		d.guardia = u->guard_count;
		d.vida = u->hit_points > 0 ? std::max(1, (int) u->hit_points) : 0;
		d.vida_max = u->max_hit_points;
		d.rango = u->rank_id;
		if( propia || muestra_todo || !jugador || u->skill.skill_id == SKILL_LEADING )		// Unit::draw
			d.oficio = u->skill.skill_id;
		if( d.oficio == SKILL_SPYING && !espia && jugador )
			d.oficio = 0;
		d.nivel = muestra_datos(u) ? u->skill.combat_level : -1;
		d.propia = propia;
		d.espia = jugador && espia;
		d.grupo = grupo_de(u);
		d.poder_x = d.poder_y = -1;
		switch( info->unit_class )
		{
		case UNIT_CLASS_SHIP:
		{
			UnitMarine *barco = (UnitMarine *) u;
			d.vaiven = barco->wave_height();
			d.en_playa = barco->in_beach;
			d.pasajeros = !jugador || barco->should_show_info() ? barco->unit_count : -1;
			break;
		}
		case UNIT_CLASS_GOD:
			d.dios = ((UnitGod *) u)->god_id;
			if( u->cur_action == SPRITE_ATTACK && u->action_mode2 == ACTION_GO_CAST_POWER )
			{
				d.poder_x = u->action_x_loc2;
				d.poder_y = u->action_y_loc2;
			}
			break;
		case UNIT_CLASS_MONSTER:
			d.monstruo = u->get_monster_id();
			break;
		case UNIT_CLASS_WEAPON:
			d.version = u->get_weapon_version();
			if( u->unit_id == UNIT_EXPLOSIVE_CART )
				d.detonada = ((UnitExpCart *) u)->triggered;
			break;
		}
		unidades.push_back(d);
	}
}

static void sacar_proyectiles()
{
	proyectiles.clear();
	for( int i = 1; i <= bullet_array.size(); i++ )
	{
		Bullet *b = (Bullet *) bullet_array.get_ptr(i);
		Rastro &r = seguir(rastro_proyectiles, i,
			b ? (int64_t) b->sprite_id << 32 | (uint32_t) (b->origin_x << 16 ^ b->origin_y) : -1);
		if( !b || !a_la_vista(b) )
			continue;

		SimProyectil d;
		memset(&d, 0, sizeof(d));
		char clase = b->sprite_info->sprite_sub_type;
		d.id = r.id;
		d.recno = i;
		d.sprite = b->sprite_id;
		d.clase = clase == 'P' || clase == 'H' || clase == 'F' ? clase : 'S';
		d.reino = b->nation_recno;
		d.x = b->cur_x;
		d.y = b->cur_y;
		desde_antes(d, r);
		if( clase == 'P' && b->cur_action == SPRITE_MOVE )		// Projectile::draw
			d.altura = std::max(0, (int) (((Projectile *) b)->z_coff * (b->cur_step+1) * (b->total_step+1 - b->cur_step)));
		d.altura_antes = d.seguida ? r.altura : d.altura;
		r.altura = d.altura;
		d.origen_x = b->origin_x;
		d.origen_y = b->origin_y;
		d.destino_x = b->go_x;
		d.destino_y = b->go_y;
		d.blanco_x = b->target_x_loc * ZOOM_LOC_WIDTH;
		d.blanco_y = b->target_y_loc * ZOOM_LOC_HEIGHT;
		d.paso = b->cur_step;
		d.pasos = b->total_step;
		d.dir = b->cur_dir & 7;
		animacion(d, b);
		d.blanco = b->target_mobile_type;
		proyectiles.push_back(d);
	}
}

static void sacar_efecto(Sprite *s, Rastros &rastros, int recno, bool tornado)
{
	Rastro &r = seguir(rastros, recno, s ? (int64_t) s->sprite_id << 32 | (uint32_t) (s->go_x << 16 ^ s->go_y) : -1);
	if( !s || !a_la_vista(s) )
		return;

	SimEfecto d;
	memset(&d, 0, sizeof(d));
	d.id = r.id;
	d.recno = recno;
	d.tornado = tornado;
	d.sprite = s->sprite_id;
	d.x = s->cur_x;
	d.y = s->cur_y;
	desde_antes(d, r);
	d.dir = s->cur_dir & 7;
	animacion(d, s);
	d.vida = tornado ? ((Tornado *) s)->life_time : ((Effect *) s)->life;
	d.capa = tornado ? 8 : ((Effect *) s)->layer;
	efectos.push_back(d);
}

// ------------------------------------------------------------------ fijos

static void poner_pila(SimEdificio &d, int n, int materia, int producto, float cantidad)
{
	if( !materia && !producto )
		return;
	int32_t *pila = &d.pila1 + n*2;
	pila[0] = materia ? materia : producto+10;
	pila[1] = (int) cantidad;
}

static void sacar_edificios()
{
	edificios.clear();
	for( int i = 1; i <= firm_array.size(); i++ )
	{
		Firm *f = (Firm *) firm_array.get_ptr(i);
		Rastro &r = seguir(rastro_edificios, i, f ? (int64_t) f->firm_id << 32 | (uint32_t) f->setup_date : -1);
		if( !f || !explorado(f->loc_x1, f->loc_y1, f->loc_x2, f->loc_y2) )
			continue;

		FirmBuild *modelo = firm_res.get_build(f->firm_build_id);
		bool adentro = muestra_datos(f);
		SimEdificio d;
		memset(&d, 0, sizeof(d));
		d.id = r.id;
		d.recno = i;
		d.tipo = f->firm_id;
		d.modelo = f->firm_build_id;
		d.reino = f->nation_recno;
		d.raza = modelo->race_id;
		d.x1 = f->loc_x1;
		d.y1 = f->loc_y1;
		d.x2 = f->loc_x2;
		d.y2 = f->loc_y2;
		d.vida = f->hit_points > 0 ? std::max(1, (int) f->hit_points) : 0;
		d.vida_max = (int) f->max_hit_points;
		d.en_obra = f->under_construction != 0;
		d.etapas = modelo->under_construction_bitmap_count;
		if( d.en_obra )		// Firm::construction_frame
			d.etapa = std::min(int(f->hit_points * d.etapas / f->max_hit_points), d.etapas-1);
		d.activo = !d.en_obra && f->is_operating();
		d.cuadro = f->cur_frame;
		d.cuadros = std::max(1, (int) modelo->frame_count);
		d.atacado = info.game_date - f->last_attacked_date <= 2;		// FirmArray::draw_dot
		d.propio = jugador && f->nation_recno == jugador;
		d.espia = jugador && f->player_spy_count > 0;
		d.trabajadores = adentro ? f->worker_count : -1;
		if( !d.en_obra )
		{
			// las de la mina y la fábrica se dibujan sólo si se puede ver adentro; las del mercado, siempre
			if( FirmMarket *mercado = f->cast_to_FirmMarket() )
			{
				d.pila_max = (int) mercado->max_stock_qty;
				for( int n = 0; n < MAX_MARKET_GOODS; n++ )
				{
					const MarketGoods &g = mercado->market_goods_array[n];
					poner_pila(d, n, g.raw_id, g.product_raw_id, g.stock_qty);
				}
			}
			else if( FirmMine *mina = adentro ? f->cast_to_FirmMine() : NULL )
			{
				d.pila_max = (int) mina->max_stock_qty;
				poner_pila(d, 0, mina->raw_id, 0, mina->stock_qty);
			}
			else if( FirmFactory *fabrica = adentro ? f->cast_to_FirmFactory() : NULL )
			{
				d.pila_max = (int) fabrica->max_stock_qty;
				poner_pila(d, 0, 0, fabrica->product_raw_id, fabrica->stock_qty);
			}
		}
		edificios.push_back(d);
	}
}

static void sacar_pueblos()
{
	pueblos.clear();
	lugares.clear();
	for( int i = 1; i <= town_array.size(); i++ )
	{
		Town *t = (Town *) town_array.get_ptr(i);
		Rastro &r = seguir(rastro_pueblos, i, t ? (int64_t) t->town_name_id << 32 | (uint32_t) t->setup_date : -1);
		if( !t || !explorado(t->loc_x1, t->loc_y1, t->loc_x2, t->loc_y2) )
			continue;

		SimPueblo d;
		memset(&d, 0, sizeof(d));
		d.id = r.id;
		d.recno = i;
		d.nombre = t->town_name_id;
		d.reino = t->nation_recno;
		d.raza = t->majority_race();
		d.x1 = t->loc_x1;
		d.y1 = t->loc_y1;
		d.x2 = t->loc_x2;
		d.y2 = t->loc_y2;
		d.traza = t->layout_id;
		d.poblacion = t->population;
		d.atacado = info.game_date - t->last_being_attacked_date <= 2;		// TownArray::draw_dot
		d.propio = jugador && t->nation_recno == jugador;
		d.espia = jugador && t->has_player_spy();

		//--- lo mismo que Town::draw ---//

		TownLayout *traza = town_res.get_layout(t->layout_id);
		TownSlot *lugar = town_res.get_slot(traza->first_slot_recno);
		d.primer_lugar = lugares.size();
		for( int n = 0; n < traza->slot_count; n++, lugar++ )
		{
			if( lugar->build_type == TOWN_OBJECT_FLAG && !t->nation_recno )
				continue;
			SimLugar l;
			memset(&l, 0, sizeof(l));
			l.pueblo = d.id;
			l.tipo = lugar->build_type;
			l.objeto = lugar->build_type == TOWN_OBJECT_FARM ? lugar->build_code : t->slot_object_id_array[n];
			if( lugar->build_type == TOWN_OBJECT_HOUSE )
			{
				TownBuild *casa = town_res.get_build(l.objeto);
				l.raza = casa->race_id;
				l.codigo = casa->build_code;
			}
			l.x = t->loc_x1*32 + lugar->base_x;
			l.y = t->loc_y1*32 + lugar->base_y;
			lugares.push_back(l);
		}
		d.lugares = lugares.size() - d.primer_lugar;
		pueblos.push_back(d);
	}
}

static void sacar_sitios()
{
	sitios.clear();
	for( int i = 1; i <= site_array.size(); i++ )
	{
		Site *s = site_array.is_deleted(i) ? NULL : (Site *) site_array.get(i);
		Rastro &r = seguir(rastro_sitios, i, s ? (int64_t) s->site_type << 40 | (int64_t) s->map_x_loc << 20 | s->map_y_loc : -1);
		if( !s || !explorado(s->map_x_loc, s->map_y_loc) )
			continue;

		SimSitio d;
		d.id = r.id;
		d.recno = i;
		d.tipo = s->site_type;
		d.objeto = s->object_id;
		d.reserva = s->reserve_qty;
		d.con_mina = s->has_mine;
		d.tapado = !world.get_loc(s->map_x_loc, s->map_y_loc)->walkable(3);
		d.x = s->map_x_loc;
		d.y = s->map_y_loc;
		sitios.push_back(d);
	}
}

static void sacar_rocas(RockArray &arreglo, Rastros &rastros, int suelo)
{
	for( int i = 1; i <= arreglo.size(); i++ )
	{
		Rock *k = (Rock *) arreglo.get(i);
		if( !k || !k->rock_recno )
			continue;
		RockInfo *info = rock_res.get_rock_info(k->rock_recno);
		SimRoca d;
		d.suelo = suelo;
		d.recno = i;
		d.modelo = k->rock_recno;
		d.x1 = k->loc_x;
		d.y1 = k->loc_y;
		d.x2 = k->loc_x + info->loc_width - 1;
		d.y2 = k->loc_y + info->loc_height - 1;
		d.cuadro = k->cur_frame;
		d.id = seguir(rastros, i, (int64_t) k->rock_recno << 40 | (int64_t) k->loc_x << 20 | k->loc_y).id;
		if( explorado(d.x1, d.y1, d.x2, d.y2) )
			rocas.push_back(d);
	}
}

static void sacar_ruinas()
{
	ruinas.clear();
	for( int i = 1; i <= firm_die_array.size(); i++ )
	{
		FirmDie *f = firm_die_array.is_deleted(i) ? NULL : (FirmDie *) firm_die_array.get(i);
		Rastro &r = seguir(rastro_ruinas, i, f ? (int64_t) f->firm_build_id << 40 | (int64_t) f->loc_x1 << 20 | f->loc_y1 : -1);
		if( !f || !explorado(f->loc_x1, f->loc_y1, f->loc_x2, f->loc_y2) )
			continue;

		SimRuina d;
		d.id = r.id;
		d.recno = i;
		d.tipo = f->firm_id;
		d.modelo = f->firm_build_id;
		d.reino = f->nation_recno;
		d.x1 = f->loc_x1;
		d.y1 = f->loc_y1;
		d.x2 = f->loc_x2;
		d.y2 = f->loc_y2;
		d.cuadro = f->frame;
		ruinas.push_back(d);
	}
}

static uint8_t paleta[256][3];		// los colores del 2D, sólo para que el reino tenga el suyo

static void leer_paleta()			// como Vga::load_pal
{
	File archivo;
	archivo.file_open(DIR_RES"PAL_STD.RES");
	archivo.file_seek(8);
	archivo.file_read(paleta, sizeof(paleta));
	archivo.file_close();
}

const uint8_t *paleta_del_juego()
{
	if( !paleta[255][0] )		// el 255 es el blanco: todavía no hubo ninguna partida
		leer_paleta();
	return paleta[0];
}

static void sacar_reinos()
{
	reinos.clear();
	for( int i = 1; i <= nation_array.size(); i++ )
	{
		if( nation_array.is_deleted(i) )
			continue;

		Nation *n = nation_array[i];
		const uint8_t *color = paleta[(uint8_t) n->nation_color];
		SimReino d;
		memset(&d, 0, sizeof(d));
		d.recno = i;
		d.esquema = n->color_scheme_id;
		d.color = color[0] << 16 | color[1] << 8 | color[2];
		d.raza = n->race_id;
		d.maquina = n->nation_type == NATION_AI;
		d.propio = i == jugador;
		d.contacto = !jugador || d.propio || nation_array[jugador]->get_relation(i)->has_contact;
		d.relacion = !jugador || d.propio ? -1 : nation_array[jugador]->get_relation(i)->status;
		d.caja = d.comida = d.reputacion = d.poblacion = -1;
		if( !jugador || d.propio || muestra_todo )
		{
			d.caja = (int) n->cash;
			d.comida = (int) n->food;
			d.reputacion = (int) n->reputation;
			d.poblacion = n->all_population();
			d.caja_anio = (int) n->profit_365days();
			d.comida_anio = (int) n->food_change_365days();
			d.reputacion_anio = (int) n->reputation_change_365days();
		}
		reinos.push_back(d);
	}
}

// ------------------------------------------------------------------ el mapa

static const int bytes_capa[] = {
#define SIM_CAPA(nombre, bytes) bytes,
	SIM_CAPAS(SIM_CAPA)
#undef SIM_CAPA
};

static std::vector<uint8_t> capa[SIM_CANTIDAD_CAPAS];
static int32_t  cambio_capa[SIM_CANTIDAD_CAPAS];
static int32_t  cambio_parche[SIM_CANTIDAD_CAPAS][SIM_PARCHES*SIM_PARCHES];
static Location sombra[SIM_MAPA*SIM_MAPA];		// el mapa como estaba en la foto anterior
static char     sombra_niebla;
static uint8_t  altura[SIM_VERTICES*SIM_VERTICES];

static void marcar(int c, int x, int y)
{
	cambio_capa[c] = numero;
	cambio_parche[c][std::min(y / SIM_PARCHE, SIM_PARCHES-1)*SIM_PARCHES + std::min(x / SIM_PARCHE, SIM_PARCHES-1)] = numero;
}

template <class T> static void poner(int c, int x, int y, T valor)
{
	T *casillero = (T *) capa[c].data() + y*SIM_MAPA + x;
	if( *casillero == valor )
		return;
	*casillero = valor;
	marcar(c, x, y);
}

// Una altura se conoce cuando se exploró alguno de los casilleros que la tocan
static void poner_altura(int x, int y)
{
	int donde = y*SIM_VERTICES + x;
	uint8_t valor = explorado(x-1, y-1, x, y) ? altura[donde] : 0;
	if( capa[SIM_CAPA_ALTURA][donde] == valor )
		return;
	capa[SIM_CAPA_ALTURA][donde] = valor;
	marcar(SIM_CAPA_ALTURA, x, y);
}

static void sacar_casillero(Location *l, int x, int y)
{
	bool visto = l->explored();
	TerrainInfo *t = visto ? terrain_res[l->terrain_id] : NULL;
	int suelo = 0, cosas = 0, vista = 0;
	uint32_t esquinas = 0, dato = 0;

	if( visto )
	{
		suelo = t->average_type | t->secondary_type << 3 | (t->can_snow() ? 0x80 : 0);
		uint8_t e[4] = { uint8_t(t->nw_type | t->nw_subtype << 4), uint8_t(t->ne_type | t->ne_subtype << 4),
							  uint8_t(t->sw_type | t->sw_subtype << 4), uint8_t(t->se_type | t->se_subtype << 4) };
		memcpy(&esquinas, e, 4);

		int bloque = (l->loc_flag & LOCATE_BLOCK_MASK) >> 8, encima = (l->loc_flag & LOCATE_SITE_MASK) >> 4;
		if( l->has_site() ? !l->walkable(3) : !l->has_dirt() )
			encima = 0;
		cosas = bloque | encima << 4;
		if( bloque )		// sin bloque, cargo_recno es una unidad: puede estar oculta
			dato = (uint16_t) l->cargo_recno;
		if( encima || l->has_hill() || l->is_plant() || l->is_wall() )
			dato |= l->extra_para << 16;
		vista = config.fog_of_war ? l->visibility() : FULL_VISIBILITY;
	}
	poner<uint8_t>(SIM_CAPA_SUELO, x, y, suelo);
	poner<uint32_t>(SIM_CAPA_ESQUINAS, x, y, esquinas);
	poner<uint16_t>(SIM_CAPA_TERRENO, x, y, visto ? l->terrain_id : 0);
	poner<uint8_t>(SIM_CAPA_COSAS, x, y, cosas);
	poner<uint32_t>(SIM_CAPA_DATO, x, y, dato);
	poner<uint8_t>(SIM_CAPA_PASO, x, y, !visto ? 0 : (l->walkable() ? 1 : 0) | (l->sailable() ? 2 : 0)
		| (l->is_coast() ? 4 : 0) | (l->can_build_whole_harbor() ? 8 : 0));
	poner<uint8_t>(SIM_CAPA_TERRITORIO, x, y, visto ? l->power_nation_recno : 0);
	poner<uint8_t>(SIM_CAPA_VISTA, x, y, vista);
	poner<uint8_t>(SIM_CAPA_FUEGO, x, y, visto && l->fire_str() > 0 ? l->fire_str() : 0);
}

static void sacar_mapa()
{
	bool todo = primera || sombra_niebla != config.fog_of_war;
	sombra_niebla = config.fog_of_war;

	for( int y = 0; y < SIM_MAPA; y++ )
	{
		Location *l = world.get_loc(0, y), *s = sombra + y*SIM_MAPA;
		if( !todo && !memcmp(l, s, sizeof(Location)*SIM_MAPA) )
			continue;
		for( int x = 0; x < SIM_MAPA; x++ )
		{
			if( !todo && !memcmp(l+x, s+x, sizeof(Location)) )
				continue;
			sacar_casillero(l+x, x, y);
			if( todo || l[x].explored() != s[x].explored() )
				for( int v = 0; v < 4; v++ )
					poner_altura(x + (v & 1), y + (v >> 1));
			s[x] = l[x];
		}
	}
}

// Sin las alturas del generador, las del medio de cada tipo de suelo, vértice por vértice (03, sección 3)
static void deducir_alturas()
{
	for( int y = 0; y < SIM_VERTICES; y++ )
		for( int x = 0; x < SIM_VERTICES; x++ )
		{
			bool este = x == SIM_MAPA, sur = y == SIM_MAPA;
			TerrainInfo *t = terrain_res[world.get_loc(x-este, y-sur)->terrain_id];
			int tipo = este ? sur ? t->se_type : t->ne_type : sur ? t->sw_type : t->nw_type;
			int mascara = este ? sur ? t->se_subtype : t->ne_subtype : sur ? t->sw_subtype : t->nw_subtype;
			int suma = 0, n = 0;
			for( int m = BOTTOM_MASK; m <= TOP_MASK; m <<= 1 )
				if( mascara & m )
				{
					suma += TerrainRes::min_height(TerrainTypeCode(tipo), SubTerrainMask(m));
					n++;
				}
			altura[y*SIM_VERTICES + x] = n ? suma/n : TerrainRes::min_height(TerrainTypeCode(tipo));
		}
}

// ------------------------------------------------------------------ afuera

void foto_empezar(bool alturaExacta)
{
	Rastros *todos[] = { &rastro_unidades, &rastro_edificios, &rastro_pueblos, &rastro_proyectiles, &rastro_efectos,
								&rastro_tornados, &rastro_sitios, &rastro_rocas, &rastro_suelos, &rastro_ruinas };
	for( Rastros *r : todos )
		r->clear();
	for( int c = 0; c < SIM_CANTIDAD_CAPAS; c++ )
	{
		int lado = SIM_MAPA + (c == SIM_CAPA_ALTURA);
		capa[c].assign(lado*lado*bytes_capa[c], 0);
	}
	if( alturaExacta )
		memcpy(altura, altura_generada, sizeof(altura));
	else
		deducir_alturas();
	leer_paleta();
	edificios.clear();
	se_fueron.clear();
	unidades.clear();
	licenciaron.clear();
	asustaron.clear();
	primera = true;
}

const SimFoto *foto_sacar()
{
	numero++;
	mirar_como(nation_array.player_recno);

	if( primera )		// el mapa es otro: cambió todo, aunque algún casillero coincida
		for( int c = 0; c < SIM_CANTIDAD_CAPAS; c++ )
		{
			cambio_capa[c] = numero;
			std::fill_n(cambio_parche[c], SIM_PARCHES*SIM_PARCHES, numero);
		}

	sacar_mapa();
	bajas.swap(se_fueron);
	se_fueron.clear();
	licenciadas.swap(licenciaron);
	licenciaron.clear();
	asustadas.swap(asustaron);
	asustaron.clear();
	sacar_unidades();
	sacar_edificios();
	sacar_pueblos();
	sacar_proyectiles();
	efectos.clear();
	for( int i = 1; i <= effect_array.size(); i++ )
		sacar_efecto((Sprite *) effect_array.get_ptr(i), rastro_efectos, i, false);
	for( int i = 1; i <= tornado_array.size(); i++ )
		sacar_efecto((Sprite *) tornado_array.get_ptr(i), rastro_tornados, i, true);
	sacar_sitios();
	rocas.clear();
	sacar_rocas(rock_array, rastro_rocas, 0);
	sacar_rocas(dirt_array, rastro_suelos, 1);
	sacar_ruinas();
	sacar_reinos();
	primera = false;

	foto.numero = numero;
	leer_estado(&foto.estado);
	for( int c = 0; c < SIM_CANTIDAD_CAPAS; c++ )
	{
		SimCapa &d = foto.capas[c];
		d.datos = capa[c].data();
		d.lado = SIM_MAPA + (c == SIM_CAPA_ALTURA);
		d.bytes = bytes_capa[c];
		d.cambio = cambio_capa[c];
		d.parches = cambio_parche[c];
	}
#define SIM_LISTA(plural, Tipo, X) foto.plural = plural.data(); foto.cantidad_##plural = plural.size();
	SIM_LISTAS(SIM_LISTA)
#undef SIM_LISTA
	return &foto;
}
