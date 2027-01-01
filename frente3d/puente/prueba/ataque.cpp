// Lo que haría alguien que entra a una partida con un programa suyo en vez del juego. GPL-3.0-or-later.
// Se compila adentro de la simulación (ataque.mk) y lo llama probar_sim. Nunca va en el juego que se reparte.
#include <ALL.h>
#include <multiplayer.h>
#include <OERRCTRL.h>
#include <OF_BASE.h>
#include <OFIRM.h>
#include <OFIRMRES.h>
#include <OINFO.h>
#include <ONATION.h>
#include <OREMOTE.h>
#include <OSPY.h>
#include <OSYS.h>
#include <OTALKRES.h>
#include <OTECHRES.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OWORLD.h>

#include <stdio.h>
#include <string.h>
#include <string>
#include <vector>

#define AFUERA extern "C" __attribute__((visibility("default")))

static uint64_t azar;
static int dado(int n)			// no el del juego: eso ya cambiaría la partida
{
	azar = azar*6364136223846793005ull + 1442695040888963407ull;
	return n > 0 ? int((azar >> 33) % n) : 0;
}
template <class T> static T uno(const std::vector<T> &v) { return v.empty() ? T() : v[dado(v.size())]; }

static std::vector<short> unidades, edificios, pueblos, espias;		// del reino que ataca
static std::vector<std::pair<short, short>> lugares;
static int yo;
static int probadas[REMOTE_MSG_TYPE_COUNT], aceptadas[REMOTE_MSG_TYPE_COUNT];

static short de_borde()
{
	static const short v[] = { -32768, -32767, -256, -101, -8, -2, -1, 0, 1, 2, 3, 7, 8, 9, 10, 11, 20, 31, 99, 100, 127, 128, 199, 200, 201, 255, 256, 1000, 4000, 32766, 32767 };
	return v[dado(sizeof(v)/sizeof(v[0]))];
}

static short cualquiera()
{
	switch( dado(12) )
	{
	case 0: case 1: return de_borde();
	case 2:  return short(dado(65536));
	case 3:  return uno(unidades);
	case 4:  return uno(edificios);
	case 5:  return uno(pueblos);
	case 6:  return uno(espias);
	case 7:  return yo;
	case 8:  return 1 + dado(nation_array.size()+1);
	case 9:  return unit_array.size() + dado(3) - 1;
	default: return dado(22);
	}
}

static void mirar_lo_mio()
{
	unidades.clear(), edificios.clear(), pueblos.clear(), espias.clear(), lugares.clear();
	for( int i = 1; i <= unit_array.size(); i++ )
		if( !unit_array.is_deleted(i) && unit_array[i]->is_visible() && unit_array[i]->is_nation(yo) )
			unidades.push_back(i), lugares.push_back({ unit_array[i]->next_x_loc(), unit_array[i]->next_y_loc() });
	for( int i = 1; i <= firm_array.size(); i++ )
		if( !firm_array.is_deleted(i) && firm_array[i]->nation_recno == yo )
			edificios.push_back(i), lugares.push_back({ firm_array[i]->center_x, firm_array[i]->center_y });
	for( int i = 1; i <= town_array.size(); i++ )
		if( !town_array.is_deleted(i) && town_array[i]->nation_recno == yo )
			pueblos.push_back(i), lugares.push_back({ town_array[i]->center_x, town_array[i]->center_y });
	for( int i = 1; i <= spy_array.size(); i++ )
		if( !spy_array.is_deleted(i) && spy_array[i]->true_nation_recno == yo )
			espias.push_back(i);
}

static std::string mensaje(uint32_t id, const std::string &datos)
{
	uint16_t largo = sizeof(id) + datos.size();
	return std::string((const char *) &largo, 2) + std::string((const char *) &id, 4) + datos;
}
static std::string cortos(std::vector<short> v) { return std::string((const char *) v.data(), v.size()*sizeof(short)); }

static bool en_red;		// ataca uno solo, y tiene que seguir hasta el final: ahí no entrega su reino

// Un mensaje con el tamaño que le corresponde. Los datos, lo que salga: la mitad de las veces, algo que podría servir
static std::string bien_armado(int cual)
{
	uint32_t id = FIRST_REMOTE_MSG_ID + cual;
	int      donde, mide = remote_msg_shape(id, &donde);
	bool     sensato = dado(4) != 0;
	std::vector<short> d;
	if( mide < 0 )
		for( int n = 2 + dado(60); n-- > 0; )
			d.push_back(cualquiera());
	else
		for( int i = 0; i < (mide+1)/2; i++ )
			d.push_back(cualquiera());

	if( sensato && !d.empty() )
	{
		if( donde >= 0 || (id >= MSG_UNIT_STOP && id <= MSG_UNIT_ADD_WAY_POINT) || id == MSG_U_CARA_COPY_ROUTE || id == MSG_U_SHIP_COPY_ROUTE )
			d[0] = uno(unidades);
		else if( (id >= MSG_FIRM_SELL && id <= MSG_F_BASE_INVOKE_GOD) || id == MSG_FIRM_REQ_BUILDER || id == MSG_F_MARKET_RESTOCK )
			d[0] = uno(edificios);
		else if( id >= MSG_TOWN_RECRUIT && id <= MSG_TOWN_GRANT_INDEPENDENT )
			d[0] = uno(pueblos);
		else if( id >= MSG_SPY_CYCLE_ACTION && id <= MSG_SPY_EXPOSED )
			d[0] = uno(espias);
		else if( id >= MSG_NATION_CONTACT && id <= MSG_NATION_SET_SHOULD_ATTACK )
			d[0] = yo;
		if( id == MSG_SPY_CHANGE_NOTIFY_FLAG || id == MSG_SPY_ASSASSINATE )
			d[0] = uno(espias);
		if( id == MSG_U_CARA_COPY_ROUTE || id == MSG_U_SHIP_COPY_ROUTE )
			d[1] = uno(unidades);
		if( id == MSG_UNIT_REWARD || id == MSG_UNIT_RESIGN || id == MSG_UNIT_SUCCEED_KING || id == MSG_FIRM_CAPTURE || id == MSG_TOWN_GRANT_INDEPENDENT || id == MSG_CHAT )
			d[1] = yo;
		if( id == MSG_F_INN_HIRE )
			d[7] = yo;
		if( id == MSG_TOWN_GRANT_INDEPENDENT || id == MSG_FIRM_CAPTURE )
			d[0] = 1 + dado(id == MSG_FIRM_CAPTURE ? firm_array.size() : town_array.size());
		if( id == MSG_UNIT_SPY_NATION )
			d[2] = 0;
		if( id == MSG_FIRM_BRIBE && !espias.empty() && !spy_array.is_deleted(espias[0]) )
			d[1] = espias[0], d[0] = spy_array[d[1]]->spy_place_para, d[2] = dado(9), d[3] = 500;

		// <x> <y>, cerca de algo suyo
		std::pair<short, short> l = uno(lugares);
		int x = -1;
		if( donde >= 2 )
			x = 0;
		else if( id == MSG_UNIT_BUILD_FIRM || id == MSG_U_GOD_CAST )
			x = 1, d[3] = 1 + dado(id == MSG_U_GOD_CAST ? 2 : 10);
		else if( id == MSG_U_CARA_SET_STOP || id == MSG_U_SHIP_SET_STOP )
			x = 2, d[1] = 1 + dado(3), l = { short(l.first), short(l.second) };
		if( x >= 0 )
			d[x] = l.first + (dado(3) ? dado(21)-10 : 0), d[x+1] = l.second + (dado(3) ? dado(21)-10 : 0);
	}
	if( donde >= 0 )
	{
		int n = dado(8) ? dado(6) : dado(400);
		d[donde] = n;
		for( int i = 0; i < n; i++ )
			d.push_back(dado(4) ? uno(unidades) : cualquiera());
	}

	std::string datos((const char *) d.data(), d.size()*sizeof(short));
	if( mide >= 0 && donde < 0 )
		datos.resize(mide);
	if( id == MSG_NEW_KINGDOM && sensato )		// un reino para alguien que no está
	{
		datos = cortos({ short(2 + dado(300)), short(dado(12)), short(dado(12)) });
		for( int i = 0; i < HUMAN_NAME_LEN; i++ )
			datos += char(dado(256));
		datos += '\0';
	}
	if( id == MSG_CHAT )
	{
		datos.resize(4);
		for( int i = dado(CHAT_STR_LEN); i-- > 0; )
			datos += char(1 + dado(255));
		datos += '\0';
	}
	else if( id == MSG_SEND_TALK_MSG )
	{
		TalkMsg *m = (TalkMsg *) &datos[0];
		if( sensato )
			m->from_nation_recno = yo, m->to_nation_recno = 1 + dado(nation_array.size()), m->talk_id = 1 + dado(MAX_TALK_TYPE);
		if( m->talk_id == TALK_SURRENDER && (en_red || dado(50)) )		// si no, dura poco
			m->talk_id = 0;
	}
	else if( id == MSG_REPLY_TALK_MSG )
	{
		int32_t n = dado(3) ? 1 + dado(talk_res.talk_msg_count()+1) : dado(3) ? -1 : 1 << 30;
		memcpy(&datos[0], &n, 4);
		datos[4] = char(dado(3) ? 1 + dado(5) : dado(256));
		if( en_red && datos[4] == REPLY_ACCEPT )		// otro reino le ofrece comprarle el suyo. Aceptar lo prueban las partidas sin red. Mirar qué se contesta no alcanza: mientras viaja, en ese número puede haber otra oferta
			datos[4] = REPLY_REJECT;
	}
	uint16_t largo = sizeof(id) + datos.size();
	return std::string((const char *) &largo, 2) + std::string((const char *) &id, 4) + datos;
}

// Las que deshacen lo que hay. Si entran siempre, a los cien pasos no queda nada que atacar
static bool destruye(uint32_t id)
{
	return id == MSG_FIRM_SELL || id == MSG_FIRM_DESTRUCT || id == MSG_FIRM_CANCEL || id == MSG_UNIT_RESIGN || id == MSG_SPY_DROP_IDENTITY || id == MSG_FIRM_MOBL_ALL_WORKERS;
}

static void ayudar()		// con plata y con todo inventado, entran más
{
	Nation *n = nation_array[yo];
	n->cash = 50000;
	n->food = 50000;
	for( int i = 1; i <= tech_res.tech_count; i++ )
		if( !tech_res[i]->get_nation_tech_level(yo) && dado(2) )
			tech_res[i]->set_nation_tech_level(yo, 1);
	for( short i : edificios )
		if( firm_array[i]->firm_id == FIRM_BASE )
			((FirmBase *) firm_array[i])->pray_points = MAX_PRAY_POINTS;
}

// Cada unidad tiene que figurar en su lugar del mapa. Si no, alguna orden la sacó sin avisarle, y se rompe mucho después
static void revisar_mapa(const char *cuando)
{
	for( int i = 1; i <= unit_array.size(); i++ )
	{
		if( unit_array.is_deleted(i) )
			continue;
		Unit *u = unit_array[i];
		if( !u->is_visible() || u->hit_points <= 0 || u->cur_action == SPRITE_DIE || world.get_unit_recno(u->next_x_loc(), u->next_y_loc(), u->mobile_type) == i )
			continue;
		fprintf(stderr, "ataque: FALLA: la unidad %d (tipo %d, reino %d, modo %d, pedido %d) no está en su lugar %d,%d del mapa %s, cuadro %d\n", i, u->unit_id, u->nation_recno,
			u->unit_mode, u->action_mode2, u->next_x_loc(), u->next_y_loc(), cuando, int(sys.frame_count));
		abort();
	}
}

// en_la_cola: en una partida en red, salen con las órdenes de ese cuadro. Si no, se hacen ya
AFUERA void atacar(unsigned semilla, int cuantas, int en_la_cola)
{
	azar = semilla*2654435761ull + 77;
	dado(1);
	yo = nation_array.player_recno;
	en_red = en_la_cola;
	if( !yo || nation_array.is_deleted(yo) )
		return;
	mirar_lo_mio();
	if( !en_la_cola && semilla%50 == 0 )
		ayudar();
	if( !en_la_cola )
		revisar_mapa("después del paso");
	for( int i = 0; i < cuantas; i++ )
	{
		int      cual = dado(REMOTE_MSG_TYPE_COUNT);
		uint32_t id = FIRST_REMOTE_MSG_ID + cual;
		int      donde;
		if( (destruye(id) && dado(150)) || id == MSG_QUEUE_HEADER || id == MSG_QUEUE_TRAILER || id == MSG_NEXT_FRAME )
			continue;
		if( en_la_cola && (id == MSG_SET_SPEED || id == MSG_TELL_RANDOM_SEED || (id >= MSG_COMPARE_NATION && id <= MSG_COMPARE_TALK) || id == MSG_COMPARE_CRC || remote_msg_shape(id, &donde) == -1) )
			continue;		// lo primero deja afuera a cualquiera; lo otro es mentir sobre la propia partida
		if( en_la_cola && id == MSG_NEW_KINGDOM && dado(60) )		// si no, llena la partida el primer día y nadie llega a entrar
			continue;
		std::string m = bien_armado(cual);
		if( en_la_cola )
		{
			// lo que no pasaría ni la primera mirada va aparte, en atacar_red: acá dejaría afuera al tramposo antes de empezar
			uint32_t    cuadro = 0;
			short       r = yo;
			std::string p = mensaje(MSG_QUEUE_HEADER, std::string(4, 0) + cortos({ r })) + m + mensaje(MSG_NEXT_FRAME, cortos({ r })) + mensaje(MSG_QUEUE_TRAILER, cortos({ r }));
			static bool dicho[REMOTE_MSG_TYPE_COUNT];
			if( remote_packet_kind(p.data(), p.size(), yo, &cuadro) != REMOTE_PACKET_FRAME )
			{
				if( !dicho[cual] )
					fprintf(stderr, "ataque: el %d no pasa la primera mirada\n", cual);
				dicho[cual] = true;
				continue;
			}
			memcpy(remote.send_queue[0].reserve(m.size()), m.data(), m.size());
			continue;
		}
		RemoteQueue cola;
		memcpy(cola.reserve(m.size()), m.data(), m.size());
		if( !cola.validate_queue() )
		{
			fprintf(stderr, "ataque: un mensaje %d bien armado no pasa\n", cual);
			abort();
		}
		remote.connectivity_mode = Remote::MODE_MP_ENABLED;
		remote.nation_processing = yo;
		int antes = remote.refused_count;
		probadas[cual]++;
		RemoteQueueTraverse(cola).get_remote_msg()->process_msg();
		aceptadas[cual] += remote.refused_count == antes;
		remote.nation_processing = 0;
		remote.send_queue[0].clear();
		remote.connectivity_mode = Remote::MODE_DISABLED;
		remote.sync_test_level = 0;
		if( nation_array.player_recno != yo || nation_array.is_deleted(yo) )
			return;
	}

	if( !en_la_cola )
		revisar_mapa("después de las órdenes");

	// Lo que ni se parece a un mensaje. En un pedazo de memoria justo, para que el detector vea si se lee de más
	for( int i = 0; !en_la_cola && i < cuantas; i++ )
	{
		std::string p;
		for( int k = dado(6); k-- >= 0; )
			p += bien_armado(dado(4) ? MSG_QUEUE_HEADER-FIRST_REMOTE_MSG_ID : dado(REMOTE_MSG_TYPE_COUNT));
		for( int k = dado(4); k-- > 0; )
			p[dado(p.size())] = char(dado(256));
		p.resize(dado(p.size()+1));
		char *justo = (char *) malloc(p.size() ? p.size() : 1);
		memcpy(justo, p.data(), p.size());
		uint32_t cuadro;
		remote_packet_kind(justo, p.size(), yo, &cuadro);
		free(justo);
		RemoteQueue cola;
		if( !p.empty() )
			memcpy(cola.reserve(p.size()), p.data(), p.size());
		cola.validate_queue();
	}
}

AFUERA void contar_ataque()
{
	printf("{\"ataque\": [");
	for( int i = 0; i < REMOTE_MSG_TYPE_COUNT; i++ )
		printf("%s[%d, %d]", i ? ", " : "", probadas[i], aceptadas[i]);
	printf("]}\n");
}

// Paquetes que el juego nunca manda. Con cualquiera de éstos, los demás tienen que seguir sin quien lo mandó
AFUERA void atacar_red(unsigned semilla, int cual)
{
	azar = semilla*99991ull + cual;
	dado(1);
	if( cual >= 16 )		// quien entra con la partida empezada, antes de pedir su reino como se debe. Con 17, además, lo que no es un pedido: eso ya lo deja sin reino. Sigue conectado y ve la partida, como cualquiera que entra a una abierta
	{
		for( int i = 0; i < 300; i++ )
		{
			std::string b;
			for( int n = dado(80); n-- > 0; )
				b += char(dado(256));
			if( cual == 17 )
			{
				mp_relay.send(0, b.data(), b.size());
				mp_relay.send(0, (b = bien_armado(dado(REMOTE_MSG_TYPE_COUNT))).data(), b.size());
			}
			remote.send_request(dado(2) ? -dado(200) : 11 + dado(30000), dado(300), b.c_str());
		}
		fprintf(stderr, "ataque: basura al entrar\n");
		return;
	}
	short    yo = nation_array.player_recno, otro = yo == 1 ? 2 : 1;
	uint32_t cuadro = remote.send_frame_count[0];
	auto encabezado = [&](uint32_t c, short r) { return mensaje(MSG_QUEUE_HEADER, std::string((const char *) &c, 4) + cortos({ r })); };
	std::string listo = mensaje(MSG_NEXT_FRAME, cortos({ yo })), cola = mensaje(MSG_QUEUE_TRAILER, cortos({ yo }));
	std::string bueno = encabezado(cuadro, yo) + listo + cola, p;
	switch( cual )
	{
	case 0:  for( int i = 0; i < 300; i++ ) p += char(dado(256)); break;
	case 1:  p = "abc"; break;
	case 2:  p = bueno.substr(0, bueno.size()-3); break;
	case 3:  p = encabezado(cuadro + 1000000000, yo) + listo + cola; break;
	case 4:  p = encabezado(cuadro, otro) + listo + cola; break;
	case 5:  p = bueno + bueno; break;
	case 6:  p = encabezado(cuadro, yo) + mensaje(LAST_REMOTE_MSG_ID, "") + listo + cola; break;
	case 7:  p = encabezado(cuadro, yo) + mensaje(MSG_UNIT_MOVE, cortos({ 10, 10, 30000, 0, 1 })) + listo + cola; break;
	case 8:  p = bueno, p[0] = char(255), p[1] = char(255); break;
	case 9:  p = encabezado(cuadro, yo) + listo + listo + cola; break;
	case 10: p = encabezado(cuadro, yo) + mensaje(MSG_NEW_NATION, std::string(40, 1)) + listo + cola; break;
	case 11: p = mensaje(MSG_PLAYER_QUIT, cortos({ otro, 0 })); break;
	case 12: p = mensaje(MSG_SET_SPEED, cortos({ -5 })); break;
	case 13: p = mensaje(MSG_NEXT_FRAME, cortos({ otro })); break;
	case 14: p = encabezado(cuadro-1, yo) + listo + cola; break;
	case 15: p = encabezado(cuadro, yo) + std::string(50000, 'x') + listo + cola; break;
	}
	fprintf(stderr, "ataque: paquete roto %d\n", cual);
	mp_relay.send(0, p.data(), p.size());
}

// Caen los reinos desde ese en adelante. En una partida en red, todos lo hacen en el mismo cuadro: así no hace falta vencerlos
AFUERA void sin_los_demas(int desde)
{
	for( int i = nation_array.size(); i >= desde; i-- )
		if( !nation_array.is_deleted(i) )
			nation_array[i]->defeated();
}
