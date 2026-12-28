// Graba la partida de "./sk probar repeticion" (7k-moderno, GPL-2.0-or-later). Lo usa grabar.py: dos juegos en red, uno
// que crea la partida (JUGADOR=1) y otro que se une (JUGADOR=2), con este programa en lugar de las dos personas.
// Con LISTA=rutas da las órdenes de copiar rutas en lugar de las otras, y con LISTA=paradas, las de tocar una parada que se
// acaba de vender.
// Con JUGADOR=3 no juega: deja el CONFIG.DAT de quien va a mirar la grabación, con todo distinto.
//
// En la sala aprieta los botones. Jugando manda, de a una y en orden, las órdenes de la lista del final, con las mismas
// funciones que llaman los paneles: como la partida es en red, cada una viaja como un mensaje y queda en la grabación.
// Entrenar, premiar y sacar la tropa los manda el panel mismo, así que acá también (mensaje()).
#include <stdio.h>
#include <stdlib.h>
#include <string>
#include <vector>
#include <ALL.h>
#include <ConfigAdv.h>
#include <OCONFIG.h>
#include <OF_CAMP.h>
#include <OF_HARB.h>
#include <OF_MARK.h>
#include <OFIRM.h>
#include <OFIRMRES.h>
#include <OHELP.h>
#include <OINFO.h>
#include <OMISC.h>
#include <OMOUSE.h>
#include <ONATION.h>
#include <OREMOTE.h>
#include <OSKILL.h>
#include <OSPY.h>
#include <OSYS.h>
#include <OTALKRES.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OU_CARA.h>
#include <OU_MARI.h>
#include <OVGA.h>
#include <OWORLD.h>
#include <SDL.h>

enum { PERSONA=0 };		// lo que va en remoteAction cuando la orden es de quien juega

static int jugador()
{
	static int j = atoi(getenv("JUGADOR"));
	return j;
}

// ------------------------------------------------------------------ la sala

static struct { int x, y; } pendiente;

static void apretar(int x, int y)
{
	mouse.cur_x = x;
	mouse.cur_y = y;
	mouse.add_event(LEFT_BUTTON);
	pendiente = { x, y };
}

static void en_la_sala()
{
	static uint32_t empezo, ultimo;
	static int paso;
	uint32_t ahora = misc.get_time();
	if( !empezo )
	{
		empezo = ahora;
		// acá y no en config.txt: puestas ahí quedarían en la grabación, y el juego avisaría al verla que no son las mismas
		config_adv.game_new_default_frame_speed = 99;
		config_adv.remote_compare_object_crc = 0;		// si no, la grabación pesa el triple
	}
	if( pendiente.x && ahora-ultimo > 150 )
	{
		mouse.add_event(LEFT_BUTTON_RELEASE);
		pendiente = { 0, 0 };
	}
	if( ahora-ultimo < 700 || ahora-empezo < 1500 )
		return;
	ultimo = ahora;
	paso++;
	if( paso == 1 )
		apretar(400, 283);			// partida nueva
	else if( jugador() == 1 )
	{
		if( paso == 2 )
			apretar(200, 555);		// crear
		else if( paso == 3 )
			mouse.add_key_event(SDLK_RETURN, ahora);		// con el nombre que propone
		else if( paso == 5 )
			apretar(200, 555);		// listo
		else if( paso > 7 )
			apretar(400, 555);		// empezar, cuando el otro también esté
	}
	else if( paso == 6 )
		apretar(400, 555);			// unirse
	else if( paso == 10 )
		apretar(200, 555);			// listo
}

static void otra_configuracion()
{
	config.default_game_setting();
	config.default_preference();
	config.change_difficulty(OPTION_VERY_HARD);
	strcpy(config.player_name, "Carla");
	config.race_id = 3;
	config.player_nation_color = 4;
	config.ai_nation_count = 2;
	config.terrain_set = 2;
	config.land_mass = OPTION_HIGH;
	config.random_start_up ^= 1;
	config.goal_year_limit_flag ^= 1;
	config.goal_year_limit = 35;
	config.opaque_report ^= 1;
	config.disp_news_flag = 0;
	config.scroll_speed = 9;
	config.frame_speed = 6;
	config.help_mode = NO_HELP;
	config.show_all_unit_icon ^= 1;
	config.show_unit_path = 0;
	config.music_flag ^= 1;
	config.wav_music_volume = 31;
	config.sound_effect_flag ^= 1;
	config.sound_effect_volume = 37;
	sys.signal_exit_flag = 1;		// se guarda al salir
}

extern "C" void __real__ZN3Vga15handle_messagesEv(Vga *);
extern "C" void __wrap__ZN3Vga15handle_messagesEv(Vga *self)
{
	__real__ZN3Vga15handle_messagesEv(self);
	if( jugador() == 3 )
		otra_configuracion();
	else if( !nation_array.player_recno )
		en_la_sala();
}

// ------------------------------------------------------------------ las órdenes: devuelven si se pudo

static int yo()		{ return nation_array.player_recno; }

static int el_otro()
{
	for( int i=1 ; i<=nation_array.size() ; i++ )
		if( !nation_array.is_deleted(i) && nation_array[i]->is_remote() )
			return i;
	return 0;
}

static Town *pueblo_de(int reino)
{
	for( int i=1 ; i<=town_array.size() ; i++ )
		if( !town_array.is_deleted(i) && town_array[i]->nation_recno == reino )
			return town_array[i];
	return NULL;
}

static Firm *mi_edificio(int que, int cual=1)		// el primero, el segundo... de los terminados
{
	for( int i=1 ; i<=firm_array.size() ; i++ )
		if( !firm_array.is_deleted(i) && firm_array[i]->nation_recno == yo() && firm_array[i]->firm_id == que && !firm_array[i]->under_construction && !--cual )
			return firm_array[i];
	return NULL;
}

static FirmCamp *mi_fuerte()		{ return (FirmCamp *) mi_edificio(FIRM_CAMP); }

// Mis unidades a la vista: con ese oficio, o las que no tienen ninguno (0)
static std::vector<short> mias(int oficio)
{
	std::vector<short> v;
	for( int i=1 ; i<=unit_array.size() ; i++ )
	{
		if( unit_array.is_deleted(i) || unit_array[i]->nation_recno != yo() || !unit_array[i]->is_visible() || !unit_array[i]->race_id )
			continue;
		if( unit_array[i]->rank_id == RANK_KING || unit_array[i]->spy_recno )
			continue;
		if( unit_array[i]->skill.skill_id == oficio )
			v.push_back(i);
	}
	return v;
}

static int mensaje(int que, std::vector<short> datos)
{
	memcpy(remote.new_send_queue_msg(que, datos.size()*sizeof(short)), datos.data(), datos.size()*sizeof(short));
	return 1;
}

static int proponer(int que, int dato=0)
{
	TalkMsg m;
	m.from_nation_recno = yo();
	m.to_nation_recno = el_otro();
	m.talk_id = que;
	m.talk_para1 = dato;
	if( !el_otro() || !talk_res.can_send_msg(m.to_nation_recno, m.from_nation_recno, que) )
		return 0;
	talk_res.send_talk_msg(&m, PERSONA);
	return 1;
}

static int contestar(int que)
{
	for( int i=1 ; i<=talk_res.talk_msg_count() ; i++ )
	{
		if( talk_res.is_talk_msg_deleted(i) )
			continue;
		TalkMsg *m = talk_res.get_talk_msg(i);
		if( m->talk_id == que && m->to_nation_recno == yo() && m->from_nation_recno == el_otro() && m->reply_type == REPLY_WAITING )
		{
			talk_res.reply_talk_msg(i, REPLY_ACCEPT, PERSONA);
			return 1;
		}
	}
	return 0;
}

static int construir(int que)
{
	std::vector<short> v = mias(SKILL_CONSTRUCTION);
	while( !v.empty() && unit_array[v[0]]->action_mode2 == ACTION_BUILD_FIRM )		// ése ya va a construir otra cosa
		v.erase(v.begin());
	Town *t = pueblo_de(yo());
	if( v.empty() || !t )
		return 0;
	for( int radio=3 ; radio<(que==FIRM_HARBOR ? 60 : 14) ; radio++ )
		for( int y=t->loc_y1-radio ; y<=t->loc_y2+radio ; y++ )
			for( int x=t->loc_x1-radio ; x<=t->loc_x2+radio ; x++ )
			{
				int entra = x > 0 && y > 0 && x < MAX_WORLD_X_LOC-6 && y < MAX_WORLD_Y_LOC-6 ? world.can_build_firm(x, y, que, v[0]) : 0;
				int tierra_x = x, tierra_y = y;
				if( que == FIRM_HARBOR )		// "entra" dice para dónde mira, y sólo es tierra seguro el medio del lado de atrás
				{
					tierra_x = x + (entra & 3 ? 1 : entra & 4 ? 2 : 0);
					tierra_y = y + (entra & 12 ? 1 : entra & 1 ? 2 : 0);
				}
				if( entra && world.get_loc(tierra_x, tierra_y)->region_id == unit_array[v[0]]->region_id() )
				{
					unit_array[v[0]]->build_firm(x, y, que, PERSONA);
					return 1;
				}
			}
	return 0;
}

static int raza()		{ return pueblo_de(yo())->majority_race(); }

static int mandar(int lejos)
{
	std::vector<short> v = mias(0);
	Town *t = pueblo_de(yo());
	if( v.empty() || !t )
		return 0;
	unit_array.move_to(MIN(t->loc_x2+lejos, MAX_WORLD_X_LOC-3), MIN(t->loc_y2+lejos, MAX_WORLD_Y_LOC-3), 0, v.data(), v.size(), PERSONA);
	return 1;
}

static int atacar()
{
	std::vector<short> v = mias(0);
	Town *t = pueblo_de(el_otro());
	if( v.size() < 3 || !t )
		return 0;
	unit_array.attack(t->loc_x1, t->loc_y1, 0, v.data(), v.size(), PERSONA, 0);
	return 1;
}

// ------------------------------------------------------------------ rutas

static std::vector<short> de_tipo(int que)		// caravanas o barcos míos
{
	std::vector<short> v;
	for( int i=1 ; i<=unit_array.size() ; i++ )
		if( !unit_array.is_deleted(i) && unit_array[i]->nation_recno == yo() && unit_array[i]->unit_id == que )
			v.push_back(i);
	return v;
}

// Lo que levanta en la primera parada: "010010" son el segundo y el quinto
template <class T> static std::string cargas(short u)
{
	std::string s;
	for( char c : ((T *) unit_array[u])->stop_array[0].pick_up_array )
		s += c ? '1' : '0';
	return s;
}

// El primero elige dos cargas que el juego no pone solo, y el segundo le copia la ruta en el mismo cuadro
template <class T> static int copiar_ruta(int que)
{
	std::vector<short> v = de_tipo(que);
	if( v.size() < 2 || !((T *) unit_array[v[0]])->stop_defined_num || !unit_array[v[0]]->is_visible() || !unit_array[v[1]]->is_visible() )
		return 0;
	T *modelo = (T *) unit_array[v[0]];
	modelo->set_stop_pick_up(1, 2, PERSONA);
	modelo->set_stop_pick_up(1, 5, PERSONA);
	((T *) unit_array[v[1]])->copy_route(v[0], PERSONA);
	return 1;
}

template <class T> static int quedo_copiada(int que)
{
	std::vector<short> v = de_tipo(que);
	return v.size() >= 2 && cargas<T>(v[0]) == "010010" && cargas<T>(v[1]) == "010010";
}

static int entrenar_constructores()
{
	return mensaje(MSG_TOWN_RECRUIT, { pueblo_de(yo())->town_recno, SKILL_CONSTRUCTION, (short) raza(), 2 });
}

static int contratar_caravanas()
{
	FirmMarket *m = (FirmMarket *) mi_edificio(FIRM_MARKET);
	if( !m || m->can_hire_caravan() < 2 )
		return 0;
	m->hire_caravan(PERSONA);
	m->hire_caravan(PERSONA);
	return 1;
}

static int encargar_barcos()
{
	Firm *p = mi_edificio(FIRM_HARBOR);
	return p ? mensaje(MSG_F_HARBOR_BUILD_SHIP, { p->firm_recno, UNIT_VESSEL, 2 }) : 0;
}

static int sacar_barcos()		// los que estén en el puerto
{
	FirmHarbor *p = (FirmHarbor *) mi_edificio(FIRM_HARBOR);
	if( !p || p->ship_count < 2 )
		return 0;
	for( int i=0 ; i<p->ship_count ; i++ )
		p->sail_ship(p->ship_recno_array[i], PERSONA);
	return 1;
}

// ------------------------------------------------------------------ paradas que ya no están

template <class T> static T *nave(int que, int cual)
{
	std::vector<short> v = de_tipo(que);
	return (int) v.size() > cual ? (T *) unit_array[v[cual]] : NULL;
}

// La primera caravana va y viene entre los dos mercados; la segunda tiene sólo el segundo. Los barcos, el puerto
static int poner_paradas()
{
	UnitCaravan *c[] = { nave<UnitCaravan>(UNIT_CARAVAN, 0), nave<UnitCaravan>(UNIT_CARAVAN, 1) };
	UnitMarine *b[] = { nave<UnitMarine>(UNIT_VESSEL, 0), nave<UnitMarine>(UNIT_VESSEL, 1) };
	Firm *otro = mi_edificio(FIRM_MARKET, 2), *puerto = mi_edificio(FIRM_HARBOR);
	if( !c[1] || !b[1] || !otro || !puerto || !c[0]->is_visible() || !c[1]->is_visible() )
		return 0;
	c[0]->set_stop(2, otro->loc_x1, otro->loc_y1, PERSONA);
	c[1]->set_stop(1, otro->loc_x1, otro->loc_y1, PERSONA);
	b[0]->set_stop(1, puerto->loc_x1, puerto->loc_y1, PERSONA);
	b[1]->set_stop(1, puerto->loc_x1, puerto->loc_y1, PERSONA);
	return 1;
}

// Prender una carga, vender el edificio y apagarla: cuando llega lo último, la parada ya no está
static int vender_y_tocar()
{
	UnitCaravan *c = nave<UnitCaravan>(UNIT_CARAVAN, 0);
	UnitMarine *b = nave<UnitMarine>(UNIT_VESSEL, 0);
	if( c->stop_defined_num != 2 || !c->is_visible() || b->stop_defined_num != 1 || nave<UnitCaravan>(UNIT_CARAVAN, 1)->stop_defined_num != 1 )
		return 0;
	c->set_stop_pick_up(2, 2, PERSONA);
	b->set_stop_pick_up(1, 2, PERSONA);
	firm_array[c->stop_array[1].firm_recno]->sell_firm(PERSONA);
	firm_array[b->stop_array[0].firm_recno]->sell_firm(PERSONA);
	c->set_stop_pick_up(2, 2, PERSONA);
	b->set_stop_pick_up(1, 2, PERSONA);
	return 1;
}

// Unos cuadros después: la parada sigue en el panel, pero cuando llegue la orden ya se habrá ido sola
static int sacar_paradas()
{
	nave<UnitCaravan>(UNIT_CARAVAN, 1)->del_stop(1, PERSONA);
	nave<UnitMarine>(UNIT_VESSEL, 1)->del_stop(1, PERSONA);
	return 1;
}

static int quedaron_bien()
{
	return nave<UnitCaravan>(UNIT_CARAVAN, 1)->stop_defined_num == 0 && nave<UnitMarine>(UNIT_VESSEL, 0)->stop_defined_num == 0
		&& nave<UnitMarine>(UNIT_VESSEL, 1)->stop_defined_num == 0;
}

// ------------------------------------------------------------------ las listas

struct Orden
{
	const char *nombre;
	int quien;				// 1, 2 o 3, los dos
	int (*dar)();
	int espera;				// cuadros hasta la próxima; 0, los 60 de siempre
	int insiste;			// si no se puede, cuántos cuadros se vuelve a probar; 0, los 400 de siempre
};

static const Orden ruta_array[] =
{
	{ "entrenar constructores", 1, entrenar_constructores },
	{ "construir puerto", 1, [] { return construir(FIRM_HARBOR); } },		// primero: si no hay costa, esta partida no sirve
	{ "construir mercado", 1, [] { return construir(FIRM_MARKET); } },
	{ "contratar dos caravanas", 1, contratar_caravanas, 0, 1000 },
	{ "copiar la ruta de una caravana", 1, [] { return copiar_ruta<UnitCaravan>(UNIT_CARAVAN); }, 20 },
	{ "la caravana quedó con las cargas", 1, [] { return quedo_copiada<UnitCaravan>(UNIT_CARAVAN); } },
	{ "encargar dos barcos", 1, encargar_barcos, 0, 1000 },
	{ "sacar los barcos", 1, sacar_barcos, 0, 2000 },
	{ "parada del barco", 1, [] { std::vector<short> v = de_tipo(UNIT_VESSEL); Firm *p = mi_edificio(FIRM_HARBOR); if( v.size() < 2 || !p ) return 0;
		((UnitMarine *) unit_array[v[0]])->set_stop(1, p->loc_x1, p->loc_y1, PERSONA); return 1; } },
	{ "copiar la ruta de un barco", 1, [] { return copiar_ruta<UnitMarine>(UNIT_VESSEL); }, 20 },
	{ "el barco quedó con las cargas", 1, [] { return quedo_copiada<UnitMarine>(UNIT_VESSEL); } },
};

static const Orden parada_array[] =
{
	{ "entrenar constructores", 1, entrenar_constructores },
	{ "construir puerto", 1, [] { return construir(FIRM_HARBOR); } },
	{ "construir mercado", 1, [] { return construir(FIRM_MARKET); } },
	{ "contratar dos caravanas", 1, contratar_caravanas, 0, 1000 },
	{ "construir otro mercado", 1, [] { return construir(FIRM_MARKET); }, 0, 1000 },
	{ "encargar dos barcos", 1, encargar_barcos, 0, 1000 },
	{ "sacar los barcos", 1, sacar_barcos, 0, 2000 },
	{ "poner las paradas", 1, poner_paradas, 0, 1000 },
	{ "vender los edificios y tocar la carga", 1, vender_y_tocar, 4 },
	{ "sacar las paradas que ya no están", 1, sacar_paradas, 30 },
	{ "quedaron bien", 1, quedaron_bien },
};

static const Orden orden_array[] =
{
	{ "reclutar", 3, [] { Town *t = pueblo_de(yo()); if( !t->can_recruit(raza()) ) return 0; for( int i=0 ; i<4 ; i++ ) t->recruit(-1, raza(), PERSONA); return 1; } },
	{ "entrenar constructores", 3, entrenar_constructores },
	{ "mover", 3, [] { return mandar(6); } },
	{ "proponer comercio", 1, [] { return proponer(TALK_PROPOSE_TRADE_TREATY); } },
	{ "aceptar comercio", 2, [] { return contestar(TALK_PROPOSE_TRADE_TREATY); } },
	{ "cobrar impuesto", 3, [] { pueblo_de(yo())->collect_tax(PERSONA); return 1; } },
	{ "premiar", 3, [] { std::vector<short> v = mias(0); if( v.empty() ) return 0; return mensaje(MSG_UNIT_REWARD, { v[0], (short) yo() }); } },
	{ "construir mercado", 3, [] { return construir(FIRM_MARKET); } },
	{ "subvencionar", 1, [] { pueblo_de(yo())->reward(PERSONA); return 1; } },
	{ "dar dinero", 2, [] { return proponer(TALK_GIVE_TRIBUTE, 100); } },
	{ "entrar al fuerte", 2, [] { std::vector<short> v = mias(0); FirmCamp *f = mi_fuerte(); if( v.empty() || !f ) return 0;
		unit_array.assign(f->loc_x1, f->loc_y1, 0, PERSONA, v.data(), v.size()); return 1; } },
	{ "entrenar espía", 1, [] { return mensaje(MSG_TOWN_RECRUIT, { pueblo_de(yo())->town_recno, SKILL_SPYING, (short) raza(), 1 }); } },
	{ "construir fuerte", 3, [] { return construir(FIRM_CAMP); } },
	{ "reclutar más", 3, [] { Town *t = pueblo_de(yo()); for( int i=0 ; i<3 ; i++ ) t->recruit(-1, raza(), PERSONA); return 1; } },
	{ "terminar el comercio", 2, [] { return proponer(TALK_END_TRADE_TREATY); } },
	{ "sacar al rey y su tropa", 2, [] { FirmCamp *f = mi_fuerte(); if( !f || !f->overseer_recno ) return 0; return mensaje(MSG_F_CAMP_PATROL, { f->firm_recno }); } },
	{ "declarar la guerra", 1, [] { return proponer(TALK_DECLARE_WAR); } },
	{ "atacar", 3, atacar },
	{ "asentar", 1, [] { std::vector<short> v = mias(SKILL_CONSTRUCTION); Town *t = pueblo_de(yo()); if( v.empty() ) return 0;
		for( int r=8 ; r<20 ; r++ ) if( world.can_build_town(t->loc_x1+r, t->loc_y1, v[0]) )
			{ unit_array.settle(t->loc_x1+r, t->loc_y1, 0, PERSONA, v.data(), v.size()); return 1; }
		return 0; } },
	{ "seguir atacando", 3, atacar },
};

// ------------------------------------------------------------------ jugar

// Dibujar un barco mueve su espuma, que se guarda con él y entra en la suma del estado. Acá se la deja como estaba: así lo
// que se jugó con el barco en pantalla se puede comparar con la grabación vista sin dibujar
#define SIN_MOVER_LA_ESPUMA(simbolo) \
	extern "C" void __real_##simbolo(UnitMarine *); \
	extern "C" void __wrap_##simbolo(UnitMarine *barco) \
	{ \
		std::string antes((char *) &barco->splash, sizeof(barco->splash)); \
		__real_##simbolo(barco); \
		memcpy((void *) &barco->splash, antes.data(), antes.size()); \
	}
SIN_MOVER_LA_ESPUMA(_ZN10UnitMarine4drawEv)
SIN_MOVER_LA_ESPUMA(_ZN10UnitMarine13draw_outlinedEv)

extern "C" void __real__ZN3Sys6detectEv(Sys *);
extern "C" void __wrap__ZN3Sys6detectEv(Sys *self)
{
	static int cual, desde=30, hasta=getenv("CUADROS") ? atoi(getenv("CUADROS")) : 4000;
	static const std::string cual_lista = getenv("LISTA") ? getenv("LISTA") : "";
	static const bool rutas = cual_lista == "rutas", paradas = cual_lista == "paradas";
	static const Orden *lista = rutas ? ruta_array : paradas ? parada_array : orden_array;
	static const int cuantas = rutas ? sizeof(ruta_array)/sizeof(Orden) : paradas ? sizeof(parada_array)/sizeof(Orden) : sizeof(orden_array)/sizeof(Orden);
	int cuadro = sys.frame_count;

	if( cuadro >= hasta )
	{
		Nation *n = nation_array[yo()];
		int edificios = 0;
		for( int i=1 ; i<=firm_array.size() ; i++ )
			edificios += !firm_array.is_deleted(i) && firm_array[i]->nation_recno == yo();
		fprintf(stderr, "FINAL %d cuadro %d: %d edificios, soldados muertos míos %d y ajenos %d, civiles ajenos %d, edificios ajenos %d\n", jugador(),
			cuadro, edificios, n->own_soldier_killed, n->enemy_soldier_killed, n->enemy_civilian_killed, n->enemy_firm_destroyed);
		sys.signal_exit_flag = 1;
	}
	else if( cual < cuantas && cuadro >= desde && pueblo_de(yo()) )
	{
		const Orden &o = lista[cual];
		int hecha = (o.quien & jugador()) ? o.dar() : -1;
		if( hecha || cuadro >= desde + (o.insiste ? o.insiste : 400) )
		{
			if( hecha >= 0 )
				fprintf(stderr, "ORDEN %d cuadro %d: %s%s\n", jugador(), cuadro, o.nombre, hecha ? "" : " NO SE PUDO");
			if( !hecha && lista != orden_array )
				sys.signal_exit_flag = 1;		// ya no sirve: que se pruebe otra
			cual++;
			desde = hecha >= 0 ? cuadro + (o.espera ? o.espera : 60) : desde;
		}
	}
	__real__ZN3Sys6detectEv(self);
}
