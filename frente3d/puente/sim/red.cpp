// Jugar con otras personas. Es la red del 2D, sin sus pantallas: los mismos mensajes (MpLobbyMsg.h) y en el mismo orden que Game::multi_player_game() y
// Game::mp_select_option() (OGAMEMP.cpp), y ya jugando, lo que hacen Sys::yield() y Sys::main_loop(). Cada PC corre la partida entera, y sólo viajan las órdenes.
// GPL-3.0-or-later.
// Con SIN_RED (sin enet) las funciones están pero dicen que no hay: al final.

#include "interno.h"

#ifndef SIN_RED

#include <ALL.h>
#include <CharConv.h>
#include <ConfigAdv.h>
#include <FilePath.h>
#include <MpLobbyMsg.h>
#include <OCONFIG.h>
#include <OERRCTRL.h>
#include <OGAME.h>
#include <OINFO.h>
#include <OMISC.h>
#include <OCRC_STO.h>
#include <ONATION.h>
#include <ORACERES.h>
#include <OPOWER.h>
#include <OREMOTE.h>
#include <OSYS.h>
#include <OVQUEUE.h>
#include <OWORLD.h>
#include <multiplayer.h>
#include "gettext.h"

#include <algorithm>
#include <deque>
#include <string.h>
#include <unistd.h>

bool red_hay() { return true; }

// En el 2D están con lo de pantalla. De power, la red mira sólo si la partida ya empezó: con eso, las órdenes entran por reino, en el mismo orden en todas las PC
MultiPlayer mp_obj;
Power       power;
Power::Power() { memset(this, 0, sizeof(*this)); enable_flag = 1; }
Power::~Power() {}

enum { NADA, BUSCANDO, CONECTANDO, SALA, EMPIEZA, CORTADA };
static const char *const ETAPAS[] = { "nada", "buscando", "conectando", "sala", "empieza", "cortada" };

enum { ESPERA_CONEXION = 30000, ESPERA_A_TODOS = 20000, ESPERA_AVISO = 2000, ESPERA_DESPEDIDA = 1000, ESPERA_ACUSES = 4000 };		// milisegundos

struct Jugador
{
	uint32_t id;
	bool     listo;
	int      raza, color;		// sólo los sabe quien creó la sala
};

static int                  etapa = NADA;
static bool                 conexion;		// hay algo abierto en mp_obj: se puede recibir
static bool                 jugando;
static bool                 pide_clave;
static std::string          motivo;
static std::string          mapa;
static ConfigAdv            la_mia;		// la de antes de entrar
static Config               ajustes;		// los de la sala, con mi raza y mi color
static std::vector<Jugador> jugadores;
static std::deque<std::pair<std::string, std::string>> dichos;
static std::string          comienzo;		// el mensaje de empezar, tal como llegó
static std::vector<uint32_t> avisaron;		// quiénes dijeron que ya leyeron todo
static uint32_t             desde;			// cuándo empezó a conectar
static uint32_t             falta_desde;	// cuándo se empezó a esperar a alguien, o 0
static int                  faltan;			// a quiénes: un bit por reino
static int32_t              semilla;		// el generador tal como quedó después del último paso
static bool                 distinta;
static bool                 mirando;		// una partida de otros, por Internet: sin reino, y sin mandar nada
static bool                 abierta;		// se puede entrar con la partida empezada
static int                  entrada;		// la mía a una ya empezada: SIM_ENTRA_...
static bool                 puede_surgir;

bool red_viva() { return jugando; }
bool red_abierta() { return etapa != NADA; }

static uint32_t yo() { return mp_obj.get_my_player_id(); }

static void cortar(const char *por_que)
{
	if( etapa != CORTADA )
		motivo = por_que;
	etapa = CORTADA;
}

// Lo que el compilador deja sin usar entre campo y campo también viaja: que no lleve nada de la memoria de esta PC
template <class Mensaje> static void mandar(uint32_t a, Mensaje m)
{
	__builtin_clear_padding(&m);
	mp_obj.send(a, (void *) &m, sizeof(m));
}

// Las de casa, las de una VPN y la de la misma PC
static bool de_la_red_local(const ENetAddress &a)
{
	uint32_t n = ENET_NET_TO_HOST_32(a.host);
	return n == 0 || n >> 24 == 10 || n >> 24 == 127 || n >> 20 == 0xac1 || n >> 16 == 0xc0a8 || n >> 16 == 0xa9fe || n >> 22 == 0x191;		// 100.64.0.0/10
}

// Lo que viaja termina en 0 aunque del otro lado no lo hayan puesto, y no lleva lo que acá separa columnas
template <size_t N> static std::string limpio(const char (&de)[N])
{
	std::string s(de, strnlen(de, N-1));
	for( char &c : s )
		if( (unsigned char) c < ' ' )
			c = ' ';
	return s;
}

static std::vector<Jugador>::iterator quien(uint32_t id)
{
	return std::find_if(jugadores.begin(), jugadores.end(), [=](const Jugador &j) { return j.id == id; });
}

static std::string nombre_de(uint32_t id)
{
	if( id == yo() )
		return Config::disp_player_name(ajustes.player_name);
	PlayerDesc *d = mp_obj.search_player(id);
	return d ? Config::disp_player_name(limpio(d->name).c_str()) : "";
}

static bool color_libre(int color)
{
	return color >= 1 && color <= MAX_COLOR_SCHEME && std::none_of(jugadores.begin(), jugadores.end(), [=](const Jugador &j) { return j.color == color; });
}

// ------------------------------------------------------------------ abrir y cerrar

void red_cerrar()
{
	if( jugando )
	{
		// El 2D lo deja en la cola, que ya no sale. Con esto, a los demás les dice que se fue, y no que se perdió la conexión
		RemoteMsg *m = remote.new_msg(MSG_PLAYER_QUIT, 2*sizeof(short));
		((short *) m->data_buf)[0] = nation_array.player_recno;
		((short *) m->data_buf)[1] = game.result.retire_flag;
		if( nation_array.player_recno )
			remote.send_free_msg(m);
		// Que a todos les haya llegado hasta el último cuadro: si no, cada uno lo da por ido en un cuadro distinto, y los que quedan ya no juegan la misma partida
		for( uint32_t empieza = misc.get_time(); !ec_remote.is_all_sent() && misc.get_time() - empieza < ESPERA_ACUSES; )
		{
			ec_remote.yield();
			ec_remote.re_transmit(5);
			usleep(1000);
		}
	}
	else if( etapa == SALA && remote.is_host )
		mandar(BROADCAST_PID, MpStructBase(MPMSG_ABORT_GAME));
	if( conexion )
	{
		int quedan = mp_obj.close_session();
		for( uint32_t empieza = misc.get_time(); quedan > 0 && misc.get_time() - empieza < ESPERA_DESPEDIDA; )
		{
			uint32_t de, largo;
			int      sistema = 0;
			if( !mp_obj.receive(&de, &largo, &sistema) && !sistema )
				usleep(1000);
			if( sistema < 0 )
				quedan--;
		}
	}
	if( jugando )
	{
		remote.disable_process_queue();
		remote.disable_poll_msg();
	}
	remote.deinit();
	mp_obj.deinit();
	if( etapa != NADA )
		config_adv = la_mia;		// las reglas de quien creó la partida son para esa partida
	sys.is_mp_game = 0;
	misc.unlock_seed();
	conexion = jugando = pide_clave = mirando = abierta = false;
	remote.init_newcomers(0);
	entrada = SIM_ENTRA_NADA;
	etapa = NADA;
	motivo.clear();
	comienzo.clear();
	jugadores.clear();
	dichos.clear();
	falta_desde = 0;
}

// Cuando la simulación falló no se la puede hacer andar más, pero sí soltar el puerto y despedirse
void red_soltar()
{
	if( etapa == NADA )
		return;
	etapa = NADA;
	conexion = jugando = false;
	mp_obj.deinit();
}

static void las_fijas(Config &c);

enum { VELOCIDAD_MAXIMA = 99 };

// Entre qué velocidades se puede cambiar durante la partida: lo elige quien la crea. Si son la misma, no se cambia. La pausa no entra en esto
static bool tomar_velocidades(int desde_cual, int hasta_cual)
{
	if( desde_cual < 1 || hasta_cual > VELOCIDAD_MAXIMA || desde_cual > hasta_cual )
		return false;
	remote.speed_min = desde_cual, remote.speed_max = hasta_cual;
	return true;
}

int32_t red_abrir(const char *jugador)
{
	remote.is_host = 0;		// el de la sala anterior
	remote.speed_min = 1, remote.speed_max = VELOCIDAD_MAXIMA;
	remote.speed_by = 0;
	mp_obj.init(TCPIP);
	if( !mp_obj.is_initialized() )
	{
		sim_aviso("no se pudo abrir la red");
		return SIM_ERROR;
	}
	la_mia = config_adv;
	memset((void *) &ajustes, 0, sizeof(ajustes));
	ajustes = config;
	las_fijas(ajustes);
	if( jugador && *jugador )
		Config::store_player_name(ajustes.player_name, jugador);
	mp_obj.create_my_player(ajustes.player_name);
	etapa = BUSCANDO;
	distinta = mirando = abierta = puede_surgir = false;
	entrada = SIM_ENTRA_NADA;
	avisaron.clear();
	return SIM_SIGUE;
}

static void empezar_sala()
{
	remote.init(&mp_obj);
	remote.create_game();
	mapa = std::to_string(misc.get_time() % 9999 + 1);
	ajustes.race_id = yo() % MAX_RACE + 1;
	ajustes.player_nation_color = 1;
	jugadores.push_back({ yo(), false, ajustes.race_id, ajustes.player_nation_color });
	etapa = SALA;
}

int32_t red_crear_sala(const char *nombre, const char *clave)
{
	char como[MP_FRIENDLY_NAME_LEN+1], cual[MP_FRIENDLY_NAME_LEN+1];

	memset(cual, 0, sizeof(cual));
	copy_utf8(como, nombre ? nombre : "", MP_FRIENDLY_NAME_LEN);
	copy_utf8(cual, clave ? clave : "", MP_FRIENDLY_NAME_LEN);
	if( !mp_obj.create_session(como, cual, MAX_NATION) )
	{
		sim_aviso("no se pudo crear la partida: ¿hay otra abierta en esta PC?");
		red_cerrar();
		return SIM_ERROR;
	}
	conexion = true;
	empezar_sala();
	return SIM_SIGUE;
}

// Por Internet: el servidor ya dijo quién soy (servidor/sala), y de llevar y traer se ocupa quien llama. Lo demás es como en la red local
int32_t red_por_internet(int32_t papel, int32_t cual_soy, const char *nombre)
{
	if( etapa != BUSCANDO || papel < SIM_RED_INVITADO || papel > SIM_RED_ENTRA || cual_soy < 1 || cual_soy > 255 || (papel == SIM_RED_CREA) != (cual_soy == 1) )
	{
		sim_aviso("así no se entra a una partida por Internet");
		red_cerrar();
		return SIM_ERROR;
	}
	mirando = papel == SIM_RED_MIRA;
	entrada = papel == SIM_RED_ENTRA ? SIM_ENTRA_REPASA : SIM_ENTRA_NADA;
	static const int papeles[] = { Relay::GUEST, Relay::HOST, Relay::WATCHER, Relay::NEWCOMER };
	mp_obj.start_relay(papeles[papel], cual_soy, nombre ? nombre : "");
	conexion = true;
	if( papel == SIM_RED_CREA )
	{
		empezar_sala();
		return SIM_SIGUE;
	}
	etapa = CONECTANDO;
	desde = misc.get_time();
	return SIM_SIGUE;
}

bool red_mirando() { return mirando; }

static void presentarse()
{
	MpStructNewPlayer soy(ajustes.player_name, mp_obj.get_current_session()->password);
	soy.name[MP_FRIENDLY_NAME_LEN] = soy.pass[MP_FRIENDLY_NAME_LEN] = 0;
	mandar(1, soy);
}

int32_t red_entrar(int32_t cual, const char *direccion, const char *clave)
{
	if( etapa != BUSCANDO )
	{
		sim_aviso("sólo se entra buscando");
		return SIM_ERROR;
	}
	if( direccion && *direccion )
	{
		std::string copia = direccion;
		if( !mp_obj.init_lobbied(MAX_NATION, &copia[0]) )
		{
			cortar(_("Unable to connect"));
			return SIM_ERROR;
		}
		for( cual = 1; mp_obj.get_session(cual+1); cual++ ) {}
	}
	SessionDesc *sala = mp_obj.get_session(cual);
	if( !sala )
	{
		cortar(_("The session you selected no longer exists."));
		return SIM_ERROR;
	}
	memset(sala->password, 0, sizeof(sala->password));
	copy_utf8(sala->password, clave ? clave : "", MP_FRIENDLY_NAME_LEN);
	if( !mp_obj.join_session(sala) )
	{
		cortar(_("Failed to initiate connection"));
		return SIM_ERROR;
	}
	conexion = true;
	etapa = CONECTANDO;
	desde = misc.get_time();
	return SIM_SIGUE;
}

int32_t red_otra_clave(const char *clave)
{
	if( etapa != CONECTANDO || !pide_clave )
		return SIM_ERROR;
	char *donde = mp_obj.get_current_session()->password;
	memset(donde, 0, MP_FRIENDLY_NAME_LEN+1);
	copy_utf8(donde, clave ? clave : "", MP_FRIENDLY_NAME_LEN);
	pide_clave = false;
	desde = misc.get_time();
	presentarse();
	return SIM_SIGUE;
}

// ------------------------------------------------------------------ la sala

static void se_fue(uint32_t id)
{
	mp_obj.delete_player(id);
	auto j = quien(id);
	if( j != jugadores.end() )
		jugadores.erase(j);
}

static void llega_uno(uint32_t de, MpStructNewPlayer *m)
{
	if( m->ver1 != SKVERMAJ || m->ver2 != SKVERMED || m->ver3 != SKVERMIN || m->flags != config_adv.flags )
		return mandar(de, MpStructRefuseNewPlayer(REFUSE_REASON_SKVER_MISMATCH));
	if( quien(de) != jugadores.end() )
		return;
	if( jugadores.size() >= MAX_NATION )
		return mandar(de, MpStructRefuseNewPlayer(REFUSE_REASON_GAME_FULL));
	m->name[MP_FRIENDLY_NAME_LEN] = m->pass[MP_FRIENDLY_NAME_LEN] = 0;
	if( !mp_obj.auth_player(de, m->name, m->pass) )
		return mandar(de, MpStructRefuseNewPlayer(REFUSE_REASON_NOT_AUTHORIZED));

	mandar(de, MpStructPlayerId(de));
	mandar(BROADCAST_PID, MpStructAcceptNewPlayer(de, m->name, mp_obj.search_player(de)->address, 1));
	for( int i = 1; i <= MAX_NATION; i++ )
	{
		PlayerDesc *d = mp_obj.get_player(i);
		if( d && d->id != de )
			mandar(de, MpStructAcceptNewPlayer(d->id, d->name, d->address, 0));
	}

	Jugador j = { de, false, 1, 1 };
	int r = misc.get_time() % MAX_RACE;
	for( int i = 0; i < MAX_RACE; i++ )
	{
		j.raza = (r + i) % MAX_RACE + 1;
		if( std::none_of(jugadores.begin(), jugadores.end(), [&](const Jugador &otro) { return otro.raza == j.raza; }) )
			break;
	}
	for( int i = 0; i < MAX_COLOR_SCHEME && !color_libre(j.color); i++ )
		j.color = (r + i) % MAX_COLOR_SCHEME + 1;
	mandar(de, MpStructAcceptRace(de, j.raza));
	mandar(de, MpStructAcceptColor(de, j.color));
	mandar(de, MpStructSeedStr(&mapa[0]));
	mandar(de, MpStructConfig(ajustes, config_adv));
	mandar(de, MpStructSpeedRange(remote.speed_min, remote.speed_max));
	for( const Jugador &otro : jugadores )
		if( otro.listo )
			mandar(de, MpStructPlayerReady(otro.id));
	mandar(de, MpStructVersionChecksum(config_adv.checksum));
	mandar(de, MpStructSyncLevel(remote.sync_test_level));
	jugadores.push_back(j);
}

static void rechazado(uint32_t por_que)
{
	switch( por_que )
	{
	case REFUSE_REASON_NOT_AUTHORIZED:
		pide_clave = true;
		break;
	case REFUSE_REASON_SKVER_MISMATCH:
		cortar(_("Your game version does not match the host's version."));
		break;
	case REFUSE_REASON_GAME_FULL:
		cortar(_("The game you tried to join is currently full."));
		break;
	case REFUSE_REASON_SAVEFILE_REQUIRED:
		cortar(_("You cannot join the game because the host is loading a save."));
		break;
	default:
		cortar(_("The host refused the connection."));
	}
}

// Cuánto mide cada mensaje: uno más corto no se lee
static size_t medida(uint32_t cual)
{
	switch( cual )
	{
	case MPMSG_NEW_PLAYER: return sizeof(MpStructNewPlayer);
	case MPMSG_ACCEPT_NEW_PLAYER: return sizeof(MpStructAcceptNewPlayer);
	case MPMSG_REFUSE_NEW_PLAYER: return sizeof(MpStructRefuseNewPlayer);
	case MPMSG_ACQUIRE_COLOR: return sizeof(MpStructAcquireColor);
	case MPMSG_ACCEPT_COLOR: return sizeof(MpStructAcceptColor);
	case MPMSG_ACQUIRE_RACE: return sizeof(MpStructAcquireRace);
	case MPMSG_ACCEPT_RACE: return sizeof(MpStructAcceptRace);
	case MPMSG_PLAYER_READY: return sizeof(MpStructPlayerReady);
	case MPMSG_PLAYER_UNREADY: return sizeof(MpStructPlayerUnready);
	case MPMSG_SEND_CHAT_MSG: return sizeof(MpStructChatMsg);
	case MPMSG_SEND_SYNC_TEST_LEVEL: return sizeof(MpStructSyncLevel);
	case MPMSG_SEND_CONFIG: return sizeof(MpStructConfig);
	case MPMSG_RANDOM_SEED: return sizeof(MpStructSeed);
	case MPMSG_RANDOM_SEED_STR: return sizeof(MpStructSeedStr);
	case MPMSG_DECLARE_NATION: return sizeof(MpStructNation);
	case MPMSG_SET_PROCESS_FRAME_DELAY: return sizeof(MpStructProcessFrameDelay);
	case MPMSG_PLAYER_ID: return sizeof(MpStructPlayerId);
	case MPMSG_PLAYER_DISCONNECT: return sizeof(MpStructPlayerDisconnect);
	case MPMSG_VERSION_CHECKSUM: return sizeof(MpStructVersionChecksum);
	case MPMSG_SPEED_RANGE: return sizeof(MpStructSpeedRange);
	case MPMSG_OPEN_GAME: return sizeof(MpStructOpenGame);
	}
	return sizeof(MpStructBase);
}

// Las reglas que van en la configuración y no se pueden elegir en ningún lado: en todas las PC son las del juego
static void las_fijas(Config &c)
{
	static Config comun;		// en cero
	comun.default_game_setting();
	c.weather_effect = comun.weather_effect;
	c.fire_spread_rate = comun.fire_spread_rate;
	c.wind_spread_fire_rate = comun.wind_spread_fire_rate;
	c.fire_fade_rate = comun.fire_fade_rate;
	c.fire_restore_prob = comun.fire_restore_prob;
	c.rain_reduce_fire_rate = comun.rain_reduce_fire_rate;
	c.fire_damage = comun.fire_damage;
}

// Los de quien creó la partida, si son de los que se pueden elegir
static bool tomar_ajustes(MpStructConfig *m)
{
	Config     suyos = ajustes;
	ConfigAdv  antes = config_adv;
	SimAjustes a;
	suyos.change_game_setting(m->game_config);
	las_fijas(suyos);
	if( suyos.latitude < 0 || suyos.latitude > 90 )
		return false;
	ajustes_sacar(suyos, a);
	if( a.reinos == 1 )		// en el 2D se puede sin ninguno de la computadora
		a.reinos = 2;
	if( ajustes_revisar(a) )
		return false;
	config_adv.read_record(&m->adv_config);
	bool sirve = config_adv.race_random_list_max >= 1 && config_adv.race_random_list_max <= MAX_RACE
		&& config_adv.monster_attack_divisor >= 1 && config_adv.monster_attack_divisor <= 6;
	for( int i = 0; sirve && i < config_adv.race_random_list_max; i++ )
		sirve = config_adv.race_random_list[i] >= 1 && config_adv.race_random_list[i] <= MAX_RACE;
	if( sirve )
		ajustes = suyos;
	else
		config_adv = antes;
	return sirve;
}

static void anotar_dicho(const std::string &quien_es, const std::string &que)
{
	dichos.push_back({ quien_es, que });
	while( dichos.size() > 4 )
		dichos.pop_front();
}

static void leer(uint32_t de, char *dato, uint32_t largo)
{
	uint32_t cual = largo >= sizeof(MpStructBase) ? ((MpStructBase *) dato)->msg_id : 0;
	if( largo < medida(cual) )
		return;
	if( !remote.is_host && de == 1 )
	{
		switch( cual )		// lo que sólo puede decir quien la creó
		{
		case MPMSG_START_GAME:
			comienzo.assign(dato, largo);
			etapa = EMPIEZA;
			return;
		case MPMSG_ABORT_GAME:
			return cortar(_("The game host has aborted the game."));
		case MPMSG_REFUSE_NEW_PLAYER:
			return rechazado(((MpStructRefuseNewPlayer *) dato)->reason);
		case MPMSG_SEND_CONFIG:
			if( !tomar_ajustes((MpStructConfig *) dato) )
				cortar(_("Connection string from host is corrupted"));
			return;
		case MPMSG_SPEED_RANGE:
			if( !tomar_velocidades(((MpStructSpeedRange *) dato)->speed_min, ((MpStructSpeedRange *) dato)->speed_max) )
				cortar(_("Connection string from host is corrupted"));
			return;
		case MPMSG_RANDOM_SEED_STR:
			mapa = limpio(((MpStructSeedStr *) dato)->seed_str);
			return;
		case MPMSG_ACCEPT_NEW_PLAYER:
		{
			MpStructAcceptNewPlayer *m = (MpStructAcceptNewPlayer *) dato;
			m->player_name[MP_FRIENDLY_NAME_LEN] = 0;
			if( m->player_id == yo() || (quien(m->player_id) == jugadores.end() && jugadores.size() >= MAX_NATION) )
				return;
			if( !mp_obj.is_relayed() && !de_la_red_local(m->address) )
			{
				PlayerDesc *anfitrion = mp_obj.search_player(de);
				if( !anfitrion || de_la_red_local(anfitrion->address) )
					return;		// en una red local no hay por qué mandarle nada a una PC de afuera, aunque lo pida quien creó la partida
			}
			mp_obj.add_player(m->player_id, m->player_name, &m->address, m->make_contact);
			if( quien(m->player_id) == jugadores.end() )
				jugadores.push_back({ m->player_id, false, 0, 0 });
			else
				quien(m->player_id)->listo = false;
			return;
		}
		case MPMSG_ACCEPT_RACE:
			if( ((MpStructAcceptRace *) dato)->request_player_id == yo() && ((MpStructAcceptRace *) dato)->race_id >= 1 && ((MpStructAcceptRace *) dato)->race_id <= MAX_RACE )
				ajustes.race_id = char(((MpStructAcceptRace *) dato)->race_id);
			return;
		case MPMSG_ACCEPT_COLOR:
			if( ((MpStructAcceptColor *) dato)->request_player_id == yo() && ((MpStructAcceptColor *) dato)->color_scheme_id >= 1 && ((MpStructAcceptColor *) dato)->color_scheme_id <= MAX_COLOR_SCHEME )
				ajustes.player_nation_color = char(((MpStructAcceptColor *) dato)->color_scheme_id);
			return;
		case MPMSG_SEND_SYNC_TEST_LEVEL:
			remote.sync_test_level = ((MpStructSyncLevel *) dato)->sync_test_level & 3;		// lo demás es para anotar que algo salió mal
			return;
		case MPMSG_PLAYER_ID:
			// una sola vez, y por Internet el número ya lo dio el servidor
			if( etapa != CONECTANDO || (mp_obj.is_relayed() && ((MpStructPlayerId *) dato)->your_id != yo()) )
				return;
			mp_obj.set_my_player_id(((MpStructPlayerId *) dato)->your_id);
			if( quien(yo()) == jugadores.end() )
				jugadores.push_back({ yo(), false, 0, 0 });
			etapa = SALA;
			return;
		case MPMSG_PLAYER_DISCONNECT:
			se_fue(((MpStructPlayerDisconnect *) dato)->lost_player_id);
			return;
		case MPMSG_VERSION_CHECKSUM:
			if( ((MpStructVersionChecksum *) dato)->checksum != config_adv.checksum )
				cortar(_("The host is using a modified game which you are not running."));
			return;
		}
	}
	else if( remote.is_host )
	{
		auto j = quien(de);
		switch( cual )
		{
		case MPMSG_NEW_PLAYER:
			return llega_uno(de, (MpStructNewPlayer *) dato);
		case MPMSG_LOAD_GAME_NEW_PLAYER:
			return mandar(de, MpStructRefuseNewPlayer(REFUSE_REASON_SAVEFILE_NOT_REQUIRED));
		case MPMSG_ACQUIRE_RACE:
		{
			int r = ((MpStructAcquireRace *) dato)->race_id;
			if( j == jugadores.end() || r < 1 || r > MAX_RACE )
				return mandar(de, MpStructRefuseRace(de, r));
			j->raza = r;
			return mandar(de, MpStructAcceptRace(de, r));
		}
		case MPMSG_ACQUIRE_COLOR:
		{
			int c = ((MpStructAcquireColor *) dato)->color_scheme_id;
			if( j == jugadores.end() || !color_libre(c) )
				return mandar(de, MpStructRefuseColor(de, c));
			j->color = c;
			return mandar(de, MpStructAcceptColor(de, c));
		}
		}
	}
	switch( cual )		// lo que puede decir cualquiera, de sí mismo
	{
	case MPMSG_PLAYER_READY:
	case MPMSG_PLAYER_UNREADY:
	{
		uint32_t id = ((MpStructPlayerReady *) dato)->player_id;
		if( (id == de || de == 1) && quien(id) != jugadores.end() )
			quien(id)->listo = cual == MPMSG_PLAYER_READY;
		break;
	}
	case MPMSG_SEND_CHAT_MSG:
		if( quien(de) != jugadores.end() )
			anotar_dicho(nombre_de(de), limpio(((MpStructChatMsg *) dato)->content));
		break;
	case MPMSG_END_SETTING:
		if( std::find(avisaron.begin(), avisaron.end(), de) == avisaron.end() )
			avisaron.push_back(de);		// el de otro invitado puede llegar antes que el comienzo
	}
}

static void atender_la_sala()
{
	if( etapa == BUSCANDO )
	{
		mp_obj.poll_sessions();
		return;
	}
	if( !conexion || etapa == EMPIEZA || etapa == CORTADA )		// lo que llegue desde ahora es de la partida
		return;
	mp_obj.poll_players();
	for( int i = 0; i < 200 && etapa != EMPIEZA && etapa != CORTADA; i++ )
	{
		uint32_t de = 0, largo = 0;
		int      sistema = 0;
		char    *dato = mp_obj.receive(&de, &largo, &sistema);
		if( sistema < 0 )
		{
			if( remote.is_host && de )
			{
				mandar(BROADCAST_PID, MpStructPlayerDisconnect(de));
				se_fue(de);
			}
			else if( etapa == CONECTANDO )
				cortar(_("Unable to connect"));
			else if( !remote.is_host && de == 1 )
				cortar(_("The game host has disconnected."));
		}
		else if( sistema > 0 && etapa == CONECTANDO && mp_obj.is_player_connecting(1) && !remote.is_enable() )
		{
			remote.init(&mp_obj);
			remote.connect_game();
			if( !mirando && !entrada )
				presentarse();
		}
		else if( dato )
			leer(de, dato, largo);
		else if( !sistema )
			break;
	}
	if( etapa == CONECTANDO && !pide_clave && !mirando && !entrada && misc.get_time() - desde > ESPERA_CONEXION )
		cortar(_("Unable to connect"));
}

static bool juega_alguien()
{
	for( int i = 1; i <= nation_array.size(); i++ )
		if( !nation_array.is_deleted(i) && nation_array[i]->nation_type != NATION_AI )
			return true;
	return false;
}

enum { AL_DIA = 15 };		// pasos

// Quien llega con la partida empezada: cuando ya la repasó entera, pide su reino, y los demás se lo dan. Ver RemoteJoin.cpp
static void seguir_entrando()
{
	uint32_t soy = mp_relay.player_id();		// 0 mientras no le llegó todo
	if( nation_array.player_recno )
		entrada = SIM_ENTRA_NADA;
	else if( (entrada == SIM_ENTRA_REPASA || entrada == SIM_ENTRA_AL_DIA) && soy && red_faltan_pasos() <= AL_DIA )
	{
		entrada = SIM_ENTRA_AL_DIA;
		if( !puede_surgir )
			return;
		mp_obj.set_my_player_id(soy);
		remote.send_request(ajustes.race_id, ajustes.player_nation_color, ajustes.player_name);
		entrada = SIM_ENTRA_PIDIO;
	}
	else if( entrada == SIM_ENTRA_PIDIO && remote.turned_away == soy )
		entrada = SIM_ENTRA_NO;
	else if( entrada == SIM_ENTRA_PIDIO && !juega_alguien() && !mp_relay.waiting() )
		entrada = SIM_ENTRA_NADIE;
}

int32_t red_entrada() { return entrada; }
void red_surgir() { puede_surgir = true; }

// Cuántos reinos más entran, si me toca a mí decirlo: al primero de los que juegan. Si no, -1
int32_t red_lugares()
{
	if( !jugando || !abierta || !nation_array.player_recno )
		return -1;
	for( int i = 1; i < nation_array.player_recno; i++ )
		if( !nation_array.is_deleted(i) && nation_array[i]->nation_type != NATION_AI )
			return -1;
	return MAX_NATION - nation_array.nation_count;
}

void red_escuchar()
{
	if( !jugando )
		return atender_la_sala();
	remote.poll_msg();		// como Sys::yield()
	remote.process_specific_msg(MSG_SET_SPEED);
	remote.process_specific_msg(MSG_PLAYER_QUIT);
	if( entrada )
		seguir_entrando();
	if( config.frame_speed > 0 )
	{
		remote.process_specific_msg(MSG_TELL_SEND_TIME);
		remote.process_specific_msg(MSG_REQUEST_RESEND);
	}
}

static bool todos_listos()
{
	return etapa == SALA && remote.is_host && jugadores.size() >= (abierta ? 1 : 2) && std::all_of(jugadores.begin(), jugadores.end(), [](const Jugador &j) { return j.listo; });
}

int32_t red_pedir(const char *que, int32_t valor)
{
	auto mio = quien(yo());
	std::string cual = que ? que : "";
	if( entrada && etapa == CONECTANDO )		// no pasa por la sala: es lo que va a pedir cuando esté al día. Si el color ya es de otro, le dan uno libre
	{
		if( cual == "raza" && valor >= 1 && valor <= MAX_RACE )
			ajustes.race_id = valor;
		else if( cual == "color" && valor >= 1 && valor <= MAX_COLOR_SCHEME )
			ajustes.player_nation_color = valor;
		else
			return SIM_ERROR;
		return SIM_SIGUE;
	}
	if( etapa != SALA || mio == jugadores.end() )
		return SIM_ERROR;
	if( cual == "listo" )
	{
		mio->listo = valor;
		if( valor )
			mandar(BROADCAST_PID, MpStructPlayerReady(yo()));
		else
			mandar(BROADCAST_PID, MpStructPlayerUnready(yo()));
		return SIM_SIGUE;
	}
	if( cual == "empezar" && todos_listos() )
	{
		etapa = EMPIEZA;
		return SIM_SIGUE;
	}
	if( mio->listo )		// como en el 2D: con «Listo», lo suyo ya no se toca
		return SIM_ERROR;
	if( cual == "raza" && valor >= 1 && valor <= MAX_RACE )
	{
		if( remote.is_host )
			ajustes.race_id = mio->raza = valor;
		else
			mandar(1, MpStructAcquireRace(valor));
		return SIM_SIGUE;
	}
	if( cual == "color" && valor >= 1 && valor <= MAX_COLOR_SCHEME )
	{
		if( !remote.is_host )
			mandar(1, MpStructAcquireColor(valor));
		else if( color_libre(valor) )
			ajustes.player_nation_color = mio->color = valor;
		return SIM_SIGUE;
	}
	if( cual == "mapa" && remote.is_host && valor )
	{
		mapa = std::to_string(valor);
		mandar(BROADCAST_PID, MpStructSeedStr(&mapa[0]));
		return SIM_SIGUE;
	}
	if( cual == "abierta" && remote.is_host )
	{
		abierta = valor && mp_obj.is_relayed();
		return SIM_SIGUE;
	}
	if( cual == "velocidades" && remote.is_host && tomar_velocidades(valor / 100, valor % 100) )
	{
		mandar(BROADCAST_PID, MpStructSpeedRange(remote.speed_min, remote.speed_max));
		return SIM_SIGUE;
	}
	return SIM_ERROR;
}

void red_ver_ajustes(SimAjustes *a)
{
	ajustes_sacar(ajustes, *a);
}

int32_t red_cambiar_ajustes(const SimAjustes &a)
{
	if( !remote.is_host || etapa != SALA )
		return SIM_ERROR;
	ajustes_poner(a, ajustes);
	mandar(BROADCAST_PID, MpStructConfig(ajustes, config_adv));
	return SIM_SIGUE;
}

int32_t red_hablar(const char *texto)
{
	char que[MpStructChatMsg::MSG_LENGTH+1];

	copy_utf8(que, texto ? texto : "", MpStructChatMsg::MSG_LENGTH);
	if( etapa != SALA || !*que )
		return SIM_ERROR;
	anotar_dicho(nombre_de(yo()), limpio(que));
	mandar(BROADCAST_PID, MpStructChatMsg(ajustes.player_name, que));
	return SIM_SIGUE;
}

// ------------------------------------------------------------------ lo que se muestra

std::string red_lista()
{
	std::string s;
	SessionDesc *d;
	if( etapa == BUSCANDO )
		for( int i = 1; (d = mp_obj.get_session(i)) != NULL; i++ )
			s += std::to_string(i) + "\t" + limpio(d->session_name) + "\t" + (d->flags & SessionFlags::Password ? "1" : "0") + "\t"
				+ (d->flags & SessionFlags::Full ? "1" : "0") + "\n";
	return s;
}

std::string red_en_la_sala()
{
	std::string s = std::string("#\t") + ETAPAS[etapa] + "\t" + (conexion && remote.is_host ? "1" : "0") + "\t" + (todos_listos() ? "1" : "0") + "\t"
		+ std::to_string(ajustes.race_id) + "\t" + std::to_string(ajustes.player_nation_color) + "\t" + (pide_clave ? "clave" : motivo) + "\t" + mapa + "\t"
		+ std::to_string(remote.speed_min) + "\t" + std::to_string(remote.speed_max) + "\n";
	for( const Jugador &j : jugadores )
		s += std::to_string(j.id) + "\t" + nombre_de(j.id) + "\t" + (j.listo ? "1" : "0") + "\t" + (j.id == yo() ? "1" : "0") + "\n";
	return s;
}

std::string red_dichos()
{
	std::string s;
	for( const auto &d : dichos )
		s += d.first + "\t" + d.second + "\n";
	return s;
}

std::string red_que_avisa()
{
	std::string s;
	if( !jugando )
		return s;
	if( falta_desde && misc.get_time() - falta_desde > ESPERA_AVISO )
		for( int i = 1; i <= nation_array.size(); i++ )
			if( (faltan & 1 << (i-1)) && !nation_array.is_deleted(i) )
			{
				char texto[200];
				snprintf(texto, sizeof(texto), _("Waiting for %s's Kingdom"), nation_array[i]->king_name(1));
				s += "espera\t" + texto_limpio(texto) + "\n";
			}
	if( distinta )
		s += "distinta\t\n";
	if( remote.speed_by && !nation_array.is_deleted(remote.speed_by) )		// una sola vez
		s += "velocidad\t" + texto_limpio(nation_array[remote.speed_by]->king_name(1)) + "\t" + std::to_string(remote.speed_to) + "\n";
	remote.speed_by = 0;
	return s;
}

// ------------------------------------------------------------------ empezar

static const char *leer_comienzo(NewNationPara *reinos, int *cuantos)
{
	int semillas = 0, configuraciones = 0, soy = 0, demora = 0, nivel = 0;
	*cuantos = 0;
	for( size_t van = 0; van < comienzo.size(); )
	{
		std::vector<char> copia(comienzo.begin() + van, comienzo.end());		// alineada
		copia.resize(copia.size() + sizeof(uint32_t));
		uint32_t cual = ((MpStructBase *) copia.data())->msg_id;
		size_t mide = medida(cual);
		if( van + mide > comienzo.size() || (cual != MPMSG_START_GAME && !van) )
			return _("Connection string from host is corrupted");
		switch( cual )
		{
		case MPMSG_START_GAME:
			break;
		case MPMSG_RANDOM_SEED:
			info.init_random_seed(((MpStructSeed *) copia.data())->seed);
			semillas++;
			break;
		case MPMSG_SEND_CONFIG:
			if( !tomar_ajustes((MpStructConfig *) copia.data()) )
				return _("Connection string from host is corrupted");
			config = ajustes;		// nation_array.new_nation() la mira
			configuraciones++;
			break;
		case MPMSG_DECLARE_NATION:
		{
			MpStructNation *m = (MpStructNation *) copia.data();
			if( *cuantos == MAX_NATION || m->nation_recno != *cuantos+1 || m->race_id < 1 || m->race_id > MAX_RACE || m->color_scheme < 1 || m->color_scheme > MAX_COLOR_SCHEME )
				return _("Connection string from host is corrupted");
			for( int i = 0; i < *cuantos; i++ )
				if( reinos[i].dp_player_id == m->dp_player_id )
					return _("Connection string from host is corrupted");
			if( !*cuantos )
				info.init();
			m->player_name[HUMAN_NAME_LEN] = 0;
			reinos[(*cuantos)++].init(m->nation_recno, m->dp_player_id, m->color_scheme, m->race_id, m->player_name);
			soy += m->dp_player_id == yo();
			config.difficulty_rating = config.multi_player_difficulty(*cuantos-1);
			break;
		}
		case MPMSG_SPEED_RANGE:
			if( !tomar_velocidades(((MpStructSpeedRange *) copia.data())->speed_min, ((MpStructSpeedRange *) copia.data())->speed_max) )
				return _("Connection string from host is corrupted");
			break;
		case MPMSG_OPEN_GAME:
			abierta = ((MpStructOpenGame *) copia.data())->is_open != 0;
			break;
		case MPMSG_SET_PROCESS_FRAME_DELAY:
			if( ((MpStructProcessFrameDelay *) copia.data())->common_process_frame_delay < 1 || ((MpStructProcessFrameDelay *) copia.data())->common_process_frame_delay > Remote::MAX_PROCESS_FRAME_DELAY )
				return _("Connection string from host is corrupted");
			remote.set_process_frame_delay(((MpStructProcessFrameDelay *) copia.data())->common_process_frame_delay);
			demora++;
			break;
		case MPMSG_SEND_SYNC_TEST_LEVEL:
			remote.sync_test_level = ((MpStructSyncLevel *) copia.data())->sync_test_level & 3;
			nivel++;
			break;
		default:
			return _("Connection string from host is corrupted");
		}
		van += mide;
	}
	if( !semillas )
		return _("Cannot get random seeds from the host");
	if( !configuraciones )
		return _("Cannot get game configuration information from the host");
	if( !*cuantos )
		return _("Cannot get kingdom information from the host");
	if( soy != !(mirando || entrada) )
		return _("The host cannot recognize your machine.");
	if( !demora || !nivel )
		return _("Cannot receive important information from the host");
	return NULL;
}

template <class Mensaje> static void sumar(std::string &s, Mensaje m)
{
	__builtin_clear_padding(&m);
	s.append((const char *) &m, sizeof(m));
}

static const char *escribir_comienzo(NewNationPara *reinos, int *cuantos)
{
	comienzo.clear();
	sumar(comienzo, MpStructBase(MPMSG_START_GAME));
	do
		info.init_random_seed(strtol(mapa.c_str(), NULL, 10));
	while( !misc.get_random_seed() );
	sumar(comienzo, MpStructSeed(misc.get_random_seed()));
	sumar(comienzo, MpStructConfig(ajustes, config_adv));
	config = ajustes;
	info.init();
	*cuantos = 0;
	for( const Jugador &j : jugadores )
	{
		PlayerDesc *d = mp_obj.search_player(j.id);
		if( !d || !mp_obj.is_player_connecting(j.id) )
			continue;
		int n = ++*cuantos;
		char *nombre = j.id == yo() ? ajustes.player_name : d->name;
		reinos[n-1].init(n, j.id, j.color, j.raza, nombre);
		MpStructNation m;
		memset((void *) &m, 0, sizeof(m));
		m.init(n, j.id, j.color, j.raza, nombre);
		sumar(comienzo, m);
	}
	if( *cuantos < (abierta ? 1 : 2) )
		return _("Unable to connect");
	config.difficulty_rating = config.multi_player_difficulty(*cuantos-1);
	remote.set_process_frame_delay(FORCE_MAX_FRAME_DELAY);
	sumar(comienzo, MpStructProcessFrameDelay(remote.get_process_frame_delay()));
	sumar(comienzo, MpStructSyncLevel(remote.sync_test_level));
	sumar(comienzo, MpStructSpeedRange(remote.speed_min, remote.speed_max));
	sumar(comienzo, MpStructOpenGame(abierta));
	if( mp_obj.is_relayed() )
		mp_relay.start_game();
	mp_obj.send(BROADCAST_PID, &comienzo[0], comienzo.size());
	return NULL;
}

const char *red_arrancar(NewNationPara *reinos, int *cuantos)
{
	static std::string mal;
	if( etapa != EMPIEZA )
		return "ninguna sala está por empezar";
	mp_obj.disable_new_connections();
	nation_array.init();
	nation_array.zap();
	const char *falla = remote.is_host ? escribir_comienzo(reinos, cuantos) : leer_comienzo(reinos, cuantos);
	if( falla )
	{
		mal = falla;
		red_cerrar();
		return mal.c_str();
	}
	if( remote.sync_test_level == 0 )
		remote.set_alternating_send(*cuantos > 4 ? 4 : *cuantos < 2 ? 2 : *cuantos);		// uno solo también, que después pueden ser siete
	else if( config_adv.remote_compare_random_seed || config_adv.remote_compare_object_crc )		// grabar se decide en cada PC: no porque lo pida quien creó la partida
	{
		FilePath ruta(sys.dir_config);
		ruta += "NONAME.RPL";
		if( !ruta.error_flag )
			remote.replay.open_write(ruta, reinos, *cuantos);
	}

	// El aviso va recién cuando hay enlace: los invitados se conectan entre sí por su cuenta, y si se empieza sin eso, uno da al otro por ido y juegan partidas distintas
	std::vector<uint32_t> avisados, idos;
	auto esta = [](const std::vector<uint32_t> &v, uint32_t id) { return std::find(v.begin(), v.end(), id) != v.end(); };
	for( uint32_t empieza = misc.get_time(); !mp_obj.is_relayed() && misc.get_time() - empieza < ESPERA_A_TODOS; )		// por el servidor nada se pierde: el que llegue antes, espera
	{
		bool faltan_avisos = false;
		for( int i = 0; i < *cuantos; i++ )
		{
			uint32_t id = reinos[i].dp_player_id;
			if( id == yo() || esta(idos, id) )
				continue;
			if( !esta(avisados, id) && mp_obj.is_player_connecting(id) )
				mandar(id, MpStructBase(MPMSG_END_SETTING)), avisados.push_back(id);
			if( !esta(avisados, id) || !esta(avisaron, id) )
				faltan_avisos = true;
		}
		if( !faltan_avisos )
			break;
		uint32_t de = 0, largo = 0;
		int      sistema = 0;
		char    *dato = mp_obj.receive(&de, &largo, &sistema);
		if( dato && largo >= sizeof(MpStructBase) && ((MpStructBase *) dato)->msg_id == MPMSG_END_SETTING )
			avisaron.push_back(de);
		else if( sistema < 0 && de )
			idos.push_back(de);
		else if( !dato && !sistema )
			usleep(1000);
	}
	mp_obj.game_starting();

	int mio = 0;
	for( int i = 0; i < *cuantos; i++ )
		if( reinos[i].dp_player_id == yo() )
			mio = i+1;
	ec_remote.init(&mp_obj, char(mio));
	for( int i = 0; i < *cuantos; i++ )
		if( i+1 != mio )
			ec_remote.set_dp_id(char(i+1), reinos[i].dp_player_id);
	remote.init_start_mp();
	remote.init_newcomers(abierta);
	remote.is_arriving = entrada != SIM_ENTRA_NADA;
	for( int i = 0; i < *cuantos; i++ )
		if( reinos[i].dp_player_id < sizeof(remote.had_kingdom) )
			remote.had_kingdom[reinos[i].dp_player_id] = 1;
	if( mio )
		remote.init_send_queue(1, reinos[mio-1].nation_recno);
	remote.init_receive_queue(1);
	return NULL;
}

void red_empezo(const NewNationPara *, int)
{
	jugando = true;
	distinta = false;
	falta_desde = 0;
	config.frame_speed = std::min(std::max(config.frame_speed, remote.speed_min), remote.speed_max);
	semilla = misc.get_random_seed();
	if( mirando )		// quien mira ve todo el mapa. A la partida no le cambia nada: lo que se ve no es de las reglas
	{
		world.unveil(0, 0, MAX_WORLD_X_LOC-1, MAX_WORLD_Y_LOC-1);
		world.visit(0, 0, MAX_WORLD_X_LOC-1, MAX_WORLD_Y_LOC-1, 0, 0);
		config.fog_of_war = 0;
	}
}

// Cuántos pasos hay ya recibidos y sin dar, más o menos: con eso, quien muestra sabe si tiene que apurarse
int32_t red_faltan_pasos()
{
	int quienes = 0;
	for( int i = 1; jugando && i <= nation_array.size(); i++ )
		quienes += !nation_array.is_deleted(i) && nation_array[i]->is_remote();
	return mp_relay.waiting() / std::max(quienes, 1);
}

// Quien mira ya vio todo lo que había, y nadie va a mandar más
bool red_se_acabo() { return (mirando || entrada) && mp_relay.is_over(); }

// ------------------------------------------------------------------ cada paso

bool red_se_puede_ir_a(int velocidad) { return !velocidad || (velocidad >= remote.speed_min && velocidad <= remote.speed_max); }

// Aunque los demás estén en pausa, quien entra puede ir repasando lo que ya pasó
static bool repasa_en_pausa() { return entrada && config.frame_speed == 0 && mp_relay.waiting(); }

bool red_toca(bool *mandar)
{
	if( config.frame_speed == 0 && !repasa_en_pausa() )
		return false;
	misc.unlock_seed();
	misc.set_random_seed(semilla);		// que mirar un panel no pueda cambiar la partida de un solo lado
	*mandar = sys.can_queue_orders();
	return true;
}

bool red_todos()
{
	misc.unlock_seed();
	misc.set_random_seed(semilla);
	sys.next_frame_time = 0;		// el ritmo lo lleva quien pide los pasos
	int quienes = 0, era = config.frame_speed;
	if( repasa_en_pausa() )
		config.frame_speed = VELOCIDAD_MAXIMA;
	int estan = sys.is_mp_sync(&quienes);
	config.frame_speed = era;
	if( estan )
	{
		falta_desde = 0;
		return true;
	}
	if( !falta_desde )
		falta_desde = std::max<uint32_t>(misc.get_time(), 1);
	faltan = quienes;
	semilla = misc.get_random_seed();
	return false;
}

void red_comparar()
{
	semilla = misc.get_random_seed();
	static int malos;		// queda en el registro. Las órdenes que llegan tarde y no se aceptan son cosa de todos los días
	if( remote.bad_packet_count > malos )
		sim_aviso("alguien mandó algo que el juego no manda, y quedó afuera (cuadro %d)", int(sys.frame_count));
	malos = remote.bad_packet_count;
	if( (remote.sync_test_level & 2) && sys.frame_count % (remote.get_process_frame_delay()+3) == 0 )
	{
		crc_store.record_all();
		crc_store.send_frame();
	}
	if( (signed char) remote.sync_test_level < 0 && !distinta )
	{
		distinta = true;
		sim_aviso("las partidas dejaron de ser iguales antes del cuadro %d (%d)", int(sys.frame_count), int(remote.sync_test_level));
	}
}

#else

bool red_hay() { return false; }
bool red_viva() { return false; }
bool red_abierta() { return false; }
int32_t red_abrir(const char *) { sim_aviso("esta versión no tiene partidas en red"); return SIM_ERROR; }
int32_t red_crear_sala(const char *, const char *) { return SIM_ERROR; }
int32_t red_entrar(int32_t, const char *, const char *) { return SIM_ERROR; }
int32_t red_otra_clave(const char *) { return SIM_ERROR; }
void red_escuchar() {}
std::string red_lista() { return ""; }
std::string red_en_la_sala() { return "#\tnada\t0\t0\t0\t0\t\t\n"; }
std::string red_dichos() { return ""; }
std::string red_que_avisa() { return ""; }
int32_t red_pedir(const char *, int32_t) { return SIM_ERROR; }
void red_ver_ajustes(SimAjustes *) {}
int32_t red_cambiar_ajustes(const SimAjustes &) { return SIM_ERROR; }
int32_t red_hablar(const char *) { return SIM_ERROR; }
int32_t red_por_internet(int32_t, int32_t, const char *) { return SIM_ERROR; }
bool red_mirando() { return false; }
int32_t red_faltan_pasos() { return 0; }
bool red_se_acabo() { return false; }
int32_t red_entrada() { return 0; }
void red_surgir() {}
int32_t red_lugares() { return -1; }
const char *red_arrancar(NewNationPara *, int *) { return "esta versión no tiene partidas en red"; }
void red_empezo(const NewNationPara *, int) {}
bool red_se_puede_ir_a(int) { return true; }
bool red_toca(bool *) { return false; }
bool red_todos() { return false; }
void red_comparar() {}
void red_cerrar() {}
void red_soltar() {}

#endif
