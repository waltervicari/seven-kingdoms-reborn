// Empezar, avanzar y terminar una partida del juego original sin su bucle ni su interfaz. GPL-3.0-or-later.
//
// Hace lo mismo que main() (AM.cpp) y Sys::main_loop (OSYS.cpp), menos dibujar, sonar y leer el teclado.
// Si uno de esos dos cambia, "./sk probar puente" lo nota: las partidas dejan de dar igual.
#include "interno.h"

#include <ALL.h>
#include <AutoTest.h>
#include <CmdLine.h>
#include <ConfigAdv.h>
#include <FilePath.h>
#include <HandOver.h>
#include <LocaleRes.h>
#include <OBATTLE.h>
#include <OBULLET.h>
#include <OCONFIG.h>
#include <OEFFECT.h>
#include <OFIRM.h>
#include <OGAME.h>
#include <OGFILE.h>
#include <OGF_REC.h>
#include <OHELP.h>
#include <OINFO.h>
#include <OMISC.h>
#include <ONATION.h>
#include <OPLASMA.h>
#include <OREGION.h>
#include <OREMOTE.h>
#include <Relay.h>
#include <OSITE.h>
#include <OSNOWG.h>
#include <OSPATH.h>
#include <OSPY.h>
#include <OSYS.h>
#include <OTORNADO.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OWEATHER.h>
#include <OWORLD.h>
#include <SimEvent.h>
#include <SimFront.h>
#include <SDL.h>		// sólo por el tipo SDL_Color

#include <fenv.h>
#include <new>
#include <setjmp.h>
#include <stdarg.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static enum { LIBRE, JUGANDO, MUERTA } situacion = LIBRE;
static bool   sistema_listo, altura_exacta, hubo_final, con_vista;
static bool   a_medias;			// la partida terminó con una orden, antes del paso: si se sigue, falta darlo
static char   ultimo_error[600];

// ------------------------------------------------------------------ errores

#ifdef _WIN32		// sin el segundo dato, el longjmp() de Windows no recorre la pila llamando destructores: como en Linux
#define GUARDAR_LUGAR(lugar) _setjmp(lugar, NULL)
#else
#define GUARDAR_LUGAR(lugar) setjmp(lugar)
#endif
static jmp_buf salida;
static bool    adentro;

static void anotar(const char *formato, va_list args)
{
	vsnprintf(ultimo_error, sizeof(ultimo_error), formato, args);
	fprintf(stderr, "7ksim: %s\n", ultimo_error);
	fflush(stderr);
}

void sim_aviso(const char *formato, ...)
{
	va_list args;
	va_start(args, formato);
	anotar(formato, args);
	va_end(args);
}

// Con longjmp y no con una excepción porque el error puede venir de un destructor, donde C++ no deja pasar
// excepciones y termina el programa. Lo que quede sin destruir no importa: la simulación no se vuelve a usar.
void sim_falla(const char *formato, ...)
{
	va_list args;
	va_start(args, formato);
	anotar(formato, args);
	va_end(args);
	if( !adentro )		// al cargar la biblioteca, o desde otro hilo: no hay a dónde volver
		_exit(70);
	longjmp(salida, 1);
}

static bool fue_en_red;		// la partida es, o era, entre varios

// Todo lo que corre código del juego pasa por acá: atrapa sus errores, y le da el punto flotante como lo
// encuentra un programa recién abierto. Godot y sus bibliotecas pueden dejarlo de otra manera.
template <class Funcion> static int32_t proteger(Funcion f)
{
	fenv_t anterior;
	fegetenv(&anterior);
	fesetenv(FE_DFL_ENV);
#ifdef USE_WINDOWS		// ahí ése deja el 387 en 53 bits, o en 64, según con qué biblioteca se enlace. Éste es el de Linux
	unsigned redondeo = 0x1f80;
	__asm__ volatile ("fninit\n\tldmxcsr %0" : : "m" (redondeo));
#endif
	int32_t res;
	if( GUARDAR_LUGAR(salida) )
	{
		situacion = MUERTA;
		red_soltar();
		res = SIM_ERROR;
	}
	else
	{
		adentro = true;
		res = f();
	}
	adentro = false;
	fesetenv(&anterior);
	return res;
}

static int32_t rechazar(const char *formato, ...)
{
	va_list args;
	va_start(args, formato);
	anotar(formato, args);
	va_end(args);
	return SIM_ERROR;
}

// ------------------------------------------------------------------ lo que el juego le pide a quien lo muestra
//
// De SimFront.h acá sólo hacen falta cuatro cosas: las alturas, mientras se crea una partida, porque el juego las convierte en
// baldosas y las tira; a dónde se está mirando, cuando se guarda; desde dónde se escucha; y los colores del 2D.

uint8_t altura_generada[SIM_VERTICES * SIM_VERTICES];

static class : public SimFront
{
	void map_heights(const Plasma &mapa) override
	{
		if( mapa.max_x != SIM_MAPA || mapa.max_y != SIM_MAPA )
			return;
		for( int i = 0; i < SIM_VERTICES * SIM_VERTICES; i++ )
		{
			int altura = mapa.matrix[i];
			altura_generada[i] = altura < 0 ? 0 : altura > 255 ? 255 : altura;
		}
	}

	void view_center(int *x, int *y) override		// el volumen general es 100, como dice SimFront: lo pone Godot
	{
		*x = se_escucha_x;
		*y = se_escucha_y;
	}

	const SDL_Color *palette() override		// para la inicial que lleva algún ícono
	{
		static SDL_Color colores[256];
		for( int i = 0; i < 256; i++ )
		{
			const uint8_t *c = paleta_del_juego() + i*3;
			colores[i] = { c[0], c[1], c[2], 0 };
		}
		return colores;
	}

	void store_view() override
	{
		vista_dejar();
	}
} frente;

// ------------------------------------------------------------------ empezar

// Lo que hace Sys::run (OSYS.cpp) con la partida ya armada: deja todo como antes del primer paso. Los pasos los pide paso().
static void empezar_bucle(int cargada)
{
	sys.sys_flag = SYS_RUN;
	sys.view_mode = MODE_NORMAL;
	sys.user_pause_flag = 0;
	sys.begin_loop(cargada);
	auto_test.before_loop();
}

// El mismo del 3D. Las reglas no miran los textos: con otro idioma se juega igual. Lo único que queda escrito en la
// partida es el nombre de un reino en el idioma en que se lo mostró (nation_name_str), que entra en la suma "reinos"
static bool elegir_idioma(const char *codigo)
{
	bool esta = codigo && *codigo && locale_res.set_language(codigo);
	if( !esta )
		locale_res.set_language("en");
	return esta;
}

static int32_t arrancar_sistema(const SimOpciones &o)
{
	if( !sistema_listo )
	{
		if( !sys.set_game_dir() )
			return SIM_ERROR;
		locale_res.init();
	}
	elegir_idioma(o.idioma);
	if( !sys.set_config_dir() )
		return SIM_ERROR;

	// CONFIG.DAT no se lee: la partida depende sólo de las opciones que llegan
	config.init();
	config_adv.init();

	sim_front = &frente;
	if( !sistema_listo )
		sys.init_data();
	sistema_listo = true;
	return SIM_SIGUE;
}

// Game::init() se olvida de poner en cero algunas cuentas, así que en el juego 2D la segunda partida desde el menú
// arranca con restos de la anterior. Acá cada partida empieza como en un proceso nuevo.
static void olvidar_la_anterior()
{
	static bool   guardado;
	static short  inicio[4];
	short *donde[4] = { &unit_array.restart_recno, &bullet_array.restart_recno, &tornado_array.restart_recno,
							  &effect_array.restart_recno };
	for( int i = 0; i < 4; i++ )
	{
		if( !guardado )
			inicio[i] = *donde[i];
		*donde[i] = inicio[i];
	}
	guardado = true;
	site_array.scroll_count = site_array.gold_coin_count = 0;
	seek_path.reset_total_node_avail();
	unit_search_tries = unit_search_tries_flag = 0;
	info.random_seed = 0;		// Game::init() lo mira para los terremotos antes de que se fije el de esta partida
	weather = Weather();
	magic_weather = MagicWeather();
	// Lo que sobra de un escenario, que es de otra versión y se guardó con un pueblo elegido: ninguna regla lo mira, pero se guarda con la partida
	Town::if_town_recno = 0;
	memset(region_array.region_sorted_array, 0, sizeof(region_array.region_sorted_array));
	memset(&gf_rec, 0, sizeof(gf_rec));
}

static void configurar(const SimOpciones &o)
{
	if( o.raza )
		config.race_id = o.raza;
	if( o.color )
		config.player_nation_color = o.color;
	if( o.jugador && *o.jugador )
		Config::store_player_name(config.player_name, o.jugador);
	if( o.ajustes )
	{
		ajustes_poner(*o.ajustes, config);
		return;
	}
	if( o.dificultad )
		config.change_difficulty(o.dificultad-1);
	if( o.reinos )
		config.ai_nation_count = o.reinos-1;
	if( o.tierra )
		config.land_mass = o.tierra;
	if( o.terreno )
	{
		config.terrain_set = o.terreno;
		config.latitude = latitud_de(o.terreno);		// como el menú: sin esto, en el desierto nevaba igual que en el norte
	}
	config.difficulty_rating = config.single_player_difficulty();
}

// Una partida guardada no trae las alturas del mapa, pero sí la semilla con la que se generó. Se genera otra
// vez, aparte, y se comprueba que sea el mismo mapa. Después se vuelve a cargar la partida encima. Falta empezar_bucle(1).
static int32_t cargar(const std::string &carpeta, const std::string &archivo)
{
	int res = game_file.load_game(carpeta.c_str(), archivo.c_str());
	if( res != 1 )
	{
		if( res < 0 )		// quedó por la mitad: ni siquiera se puede vaciar
			situacion = MUERTA;
		return rechazar("no se pudo cargar %s%s: %s", carpeta.c_str(), archivo.c_str(), game_file.status_str());
	}

	std::string baldosas((const char *) world.loc_matrix, sizeof(Location)*SIM_MAPA*SIM_MAPA);
	int semilla = info.random_seed;
	game.deinit();
	game.init();
	misc.set_random_seed(semilla);
	world.generate_map();
	const Location *guardado = (const Location *) baldosas.data();
	altura_exacta = true;
	for( int i = 0; i < SIM_MAPA*SIM_MAPA && altura_exacta; i++ )
		altura_exacta = guardado[i].terrain_id == world.loc_matrix[i].terrain_id;

	if( game_file.load_game(carpeta.c_str(), archivo.c_str()) != 1 )
	{
		situacion = MUERTA;
		return rechazar("no se pudo cargar %s: %s", archivo.c_str(), game_file.status_str());
	}
	hand_over.read_state((carpeta + archivo).c_str());		// si la dejó el 2D al volver, o el 3D al ir
	return SIM_SIGUE;
}

// ------------------------------------------------------------------ la cola de eventos

// De lo que hace el 2D con ella (SimView), acá sólo queda lo que se guarda con la partida
static void vaciar_cola()
{
	for( int i = 0; i < sim_events.event_count; i++ )
		sim_events.store_result(sim_events[i]);
	sim_events.clear();
}

// Lo elegido es del 2D: puede venir en una partida guardada
static void no_elegir_nada()
{
	if( !unit_array.selected_count && !unit_array.selected_recno && !firm_array.selected_recno && !town_array.selected_recno && !site_array.selected_recno )
		return;
	for( int i = 1; i <= unit_array.size(); i++ )
		if( !unit_array.is_deleted(i) )
			unit_array[i]->selected_flag = 0;
	unit_array.selected_count = 0;
	unit_array.selected_recno = firm_array.selected_recno = town_array.selected_recno = site_array.selected_recno = 0;
}

// ------------------------------------------------------------------ grabaciones
//
// Texto: qué partida es, y un renglón por orden. Las carpetas y el idioma no van, porque no cambian lo que pasa. Las opciones
// de config.txt sí la cambian y no están: si son otras, lo nota el azar que lleva cada renglón.

static const struct { const char *nombre; int32_t SimOpciones::*campo; } de_la_partida[] =
{
	{ "modo", &SimOpciones::modo }, { "semilla", &SimOpciones::semilla }, { "dificultad", &SimOpciones::dificultad },
	{ "reinos", &SimOpciones::reinos }, { "raza", &SimOpciones::raza }, { "color", &SimOpciones::color },
	{ "tierra", &SimOpciones::tierra }, { "terreno", &SimOpciones::terreno },
};
static const char DEL_JUGADOR[] = "jugador";

static std::string encabezado(const SimOpciones &o, const std::string &partida)
{
	std::string s = "7ksim ordenes 1\n";
	for( const auto &c : de_la_partida )
	{
		int valor = c.campo == &SimOpciones::semilla && o.modo < SIM_CARGAR ? info.random_seed : o.*c.campo;		// 0 era según la hora
		s += std::string(c.nombre) + "=" + std::to_string(valor) + "\n";
	}
	if( o.jugador && *o.jugador )
		s += std::string(DEL_JUGADOR) + "=" + o.jugador + "\n";
	if( o.ajustes )
		s += ajustes_en_texto(*o.ajustes);
	return o.modo >= SIM_CARGAR ? s + "partida=" + partida + "\n" : s;
}

// Completa las opciones con las de la grabación y deja sus órdenes listas para repetir
static int32_t leer_grabacion(SimOpciones &o, std::string &partida)
{
	static std::string jugador;		// las opciones se quedan con los punteros
	static SimAjustes  ajustes;

	memset(&ajustes, 0, sizeof(ajustes));
	FILE *f = fopen(o.ordenes, "r");
	if( !f )
		return rechazar("no puedo leer las órdenes de \"%s\"", o.ordenes);

	char *renglon = NULL;
	size_t lugar = 0;
	int numero = 0;
	bool bien = true;
	while( bien && getline(&renglon, &lugar, f) > 0 )
	{
		renglon[strcspn(renglon, "\r\n")] = 0;
		char *igual = strchr(renglon, '=');
		if( ++numero == 1 )
			bien = !strcmp(renglon, "7ksim ordenes 1");
		else if( igual )
		{
			*igual++ = 0;
			bien = !strcmp(renglon, "partida");
			if( bien && partida.empty() )
				partida = igual;
			if( !strcmp(renglon, DEL_JUGADOR) )
			{
				o.jugador = (jugador = igual).c_str();
				bien = true;
			}
			if( ajustes_leer(renglon, igual, ajustes) )
			{
				o.ajustes = &ajustes;
				bien = true;
			}
			for( const auto &c : de_la_partida )
				if( !strcmp(renglon, c.nombre) )
				{
					o.*c.campo = atoi(igual);
					bien = true;
				}
		}
		else if( renglon[0] )
			bien = ordenes_leer(renglon);
	}
	free(renglon);
	fclose(f);
	if( bien && numero )
		return SIM_SIGUE;
	ordenes_olvidar();
	return rechazar("%s: no entiendo el renglón %d", o.ordenes, numero);
}

static int32_t armar_partida(const SimOpciones &o, const std::string &partida)
{
	static std::string informe, partes;		// cmd_line se queda con los punteros

	cmd_line = CmdLine();
	cmd_line.enable_if = 0;
	cmd_line.enable_audio = 0;
	cmd_line.rnd = o.semilla;
	cmd_line.test_frames = o.cuadros;
	if( o.informe && *o.informe )
		cmd_line.test_report = const_cast<char *>((informe = o.informe).c_str());
	if( o.partes && *o.partes )
		cmd_line.test_state = const_cast<char *>((partes = o.partes).c_str());
	if( o.cada > 0 )
		cmd_line.test_interval = o.cada;
	auto_test.~AutoTest();
	new (&auto_test) AutoTest;

	if( arrancar_sistema(o) != SIM_SIGUE )
		return SIM_ERROR;
	configurar(o);
	olvidar_la_anterior();

	sys.signal_exit_flag = 0;
	altura_exacta = hubo_final = a_medias = false;
	con_vista = o.modo >= SIM_CARGAR && o.modo != SIM_RED;
	sys.is_mp_game = fue_en_red = o.modo == SIM_RED;
	game.result.pending = game.result.player_won = game.result.player_destroyed = game.result.retire_flag = 0;

	switch( o.modo )		// como en main()
	{
	case SIM_DEMO:
		cmd_line.startup_mode = STARTUP_DEMO;
		config.help_mode = NO_HELP;
		game.init();
		game.game_mode = GAME_DEMO;
		info.init_random_seed(o.semilla);
		battle.create(0);
		vaciar_cola();		// lo que se contó al armarla no es del primer paso
		empezar_bucle(0);
		altura_exacta = true;
		break;
	case SIM_NUEVA:
		cmd_line.startup_mode = STARTUP_NEW_GAME;
		game.game_mode = GAME_SINGLE_PLAYER;
		// Desde el menú (Game::single_player_game), el número de mapa ya está puesto cuando Game::init() fija cada cuánto tiembla la
		// tierra; con -newgame, todavía no. Es otra partida
		if( o.ajustes )
			info.init_random_seed(o.semilla);
		game.init();
		if( !o.ajustes )
			info.init_random_seed(o.semilla);
		battle.create(0);
		vaciar_cola();
		empezar_bucle(0);
		altura_exacta = true;
		break;
	case SIM_CARGAR:
		cmd_line.startup_mode = STARTUP_TEST_LOAD;
		if( cargar(partida.substr(0, partida.rfind('/')+1), partida.substr(partida.rfind('/')+1)) != SIM_SIGUE )
			return SIM_ERROR;
		if( o.velocidad >= 0 )		// si no, como Sys::load_game: la que trae, y puede ser en pausa
			sys.set_speed(o.velocidad > 0 ? o.velocidad : config_adv.game_load_default_frame_speed, COMMAND_AUTO);
		empezar_bucle(1);
		break;
	case SIM_ESCENARIO:
	{
		if( !es_escenario(partida) )
			return rechazar("no hay un escenario \"%s\"", partida.c_str());
		std::string jugador = config.player_name;		// la partida trae el suyo
		if( cargar("", partida) != SIM_SIGUE )
			return SIM_ERROR;
		escenario_empezar(partida, jugador);
		no_elegir_nada();
		empezar_bucle(1);
		break;
	}
	case SIM_LECCION:
		if( leccion_partida(partida).empty() )
			return rechazar("no hay una lección \"%s\"", partida.c_str());
		if( cargar("", leccion_partida(partida)) != SIM_SIGUE )
			return SIM_ERROR;
		leccion_empezar(partida);
		no_elegir_nada();
		empezar_bucle(1);
		break;
	case SIM_RED:		// como Game::multi_player_game()
	{
		NewNationPara reinos[MAX_NATION];
		int cuantos = 0;
		if( const char *mal = red_arrancar(reinos, &cuantos) )
			return rechazar("%s", mal);
		cmd_line.startup_mode = STARTUP_NORMAL;
		game.game_mode = GAME_MULTI_PLAYER;
		game.init();
		battle.create(reinos, cuantos);
		vaciar_cola();
		empezar_bucle(0);
		red_empezo(reinos, cuantos);
		altura_exacta = true;
		break;
	}
	}
	situacion = JUGANDO;
	foto_empezar(altura_exacta);
	ordenes_empezar(encabezado(o, partida));
	secretos_olvidar();
	eventos_empezar();
	sonidos_empezar(o.voces);
	return SIM_SIGUE;
}

static bool es_carpeta(const std::string &ruta)
{
	struct stat dato;
	return !stat(ruta.c_str(), &dato) && S_ISDIR(dato.st_mode);
}

// La ruta sin ".." ni enlaces y terminada en "/". Vacía si no es una carpeta o si no entra en los FilePath del juego.
static std::string carpeta(const char *ruta)
{
	std::string res = es_absoluta(ruta) ? ruta_entera(ruta) : "";
	if( res.empty() || !es_carpeta(res) || res.size() > FilePath::MAX_FILE_PATH-60 )
		return "";
	return res + "/";
}

// Anota dónde están las cosas, si están
static int32_t ubicar(const SimOpciones &o)
{
	std::string datos = carpeta(o.datos), config = carpeta(o.config);
	if( datos.empty() || access((datos + "IMAGE/HALLFAME.ICN").c_str(), R_OK) )
		return rechazar("no encuentro los datos del juego en \"%s\" (va la ruta absoluta de juego/data)", o.datos ? o.datos : "");
	if( sistema_listo && datos != carpeta_datos )
		return rechazar("en este proceso ya se usaron los datos de %s", carpeta_datos.c_str());
	if( config.empty() || access(config.c_str(), W_OK) )
		return rechazar("\"%s\" no es una carpeta donde se pueda escribir (va la ruta absoluta)", o.config ? o.config : "");
	ultimo_error[0] = 0;
	carpeta_datos = datos;
	carpeta_config = config;
	carpeta_idiomas = o.idiomas ? o.idiomas : "";
	return SIM_SIGUE;
}

static int32_t preparar(const SimOpciones *opciones)
{
	if( situacion != LIBRE )
		return rechazar(situacion == MUERTA ? "la simulación ya falló en este proceso: hay que cerrarlo y volver a empezar"
			: "ya hay una partida en marcha en este proceso");
	if( ubicar(*opciones) != SIM_SIGUE )
		return SIM_ERROR;
	return proteger([=] {
		cmd_line = CmdLine();
		cmd_line.enable_if = 0;
		cmd_line.enable_audio = 0;
		return arrancar_sistema(*opciones);
	});
}

static int32_t iniciar(const SimOpciones *opciones)
{
	SimOpciones completas = *opciones, *o = &completas;
	static const struct { const char *nombre; int32_t SimOpciones::*campo; int32_t maximo; } limites[] =
	{
		{ "modo", &SimOpciones::modo, SIM_RED }, { "dificultad", &SimOpciones::dificultad, OPTION_VERY_HARD+1 },
		{ "reinos", &SimOpciones::reinos, MAX_NATION }, { "raza", &SimOpciones::raza, MAX_RACE },
		{ "color", &SimOpciones::color, MAX_COLOR_SCHEME }, { "tierra", &SimOpciones::tierra, OPTION_HIGH },
		{ "terreno", &SimOpciones::terreno, 3 },
	};

	if( situacion == MUERTA )
		return rechazar("la simulación ya falló en este proceso: hay que cerrarlo y volver a empezar");
	if( situacion == JUGANDO )
		return rechazar("ya hay una partida en marcha en este proceso");
	std::string partida = o->partida ? o->partida : "";
	ordenes_olvidar();
	if( o->ordenes && *o->ordenes && leer_grabacion(*o, partida) != SIM_SIGUE )
		return SIM_ERROR;
	for( const auto &l : limites )
		if( o->*l.campo < 0 || o->*l.campo > l.maximo )
			return rechazar("%s tiene que estar entre 0 y %d, y vale %d", l.nombre, l.maximo, o->*l.campo);

	if( o->ajustes )
	{
		if( o->modo != SIM_NUEVA || o->dificultad || o->reinos || o->tierra || o->terreno )
			return rechazar("los ajustes son de una partida nueva, y la dificultad, los reinos, la tierra y el terreno van ahí adentro");
		if( const char *mal = ajustes_revisar(*o->ajustes) )
			return rechazar("el ajuste %s está fuera de lugar", mal);
	}

	if( ubicar(*o) != SIM_SIGUE )
		return SIM_ERROR;
	if( o->modo != SIM_RED && red_abierta() )
		proteger([] { red_cerrar(); return 0; });
	if( o->modo == SIM_CARGAR )
	{
		if( !es_absoluta(partida.c_str()) || partida.size() >= FilePath::MAX_FILE_PATH || access(partida.c_str(), R_OK) )
			return rechazar("no puedo leer la partida \"%s\" (va la ruta absoluta)", partida.c_str());
	}
	return proteger([&] { return armar_partida(*o, partida); });
}

// ------------------------------------------------------------------ avanzar y terminar

// Pasa los eventos al frente 3D. Las reglas piden elegir a los que salen de un fuerte: eso también le toca a él
static void contar_eventos()
{
	eventos_juntar();
	sonidos_juntar();
	vaciar_cola();
	no_elegir_nada();
	if( game.result.pending )		// en lugar de Game::show_game_end(): las pantallas y «¿Quieres seguir?» son del frente 3D
	{
		game.result.pending = 0;
		hubo_final = true;
		sys.signal_exit_flag = 2;
	}
}

// Contestar que sí a «¿Quieres seguir?». Al que perdió ya le destapó el mapa game_end()
static int32_t seguir()
{
	if( situacion != JUGANDO || !sys.signal_exit_flag || !hubo_final || game.result.retire_flag || fue_en_red )
		return rechazar("no hay un final después del que se pueda seguir");
	ordenes_seguir();
	sys.signal_exit_flag = 0;
	hubo_final = false;
	return SIM_SIGUE;
}

// Si terminó. Al repetir una grabación, contesta lo mismo que la persona
static bool termino()
{
	return sys.signal_exit_flag && !(ordenes_toca_seguir() && seguir() == SIM_SIGUE);
}

// Falso si con eso terminó: se rindió o se retiró
static bool entran_las_ordenes()
{
	misc.unlock_seed();
	if( !a_medias )
	{
		ordenes_aplicar();
		contar_eventos();
		a_medias = termino();
		return !a_medias;
	}
	return true;
}

// Lo mismo, entre varios. Cuándo toca lo dice quien llama, como siempre: acá sólo se espera a los demás
static int32_t paso_en_red()
{
	bool mandar;
	red_escuchar();
	if( !red_toca(&mandar) )
		return SIM_ESPERA;
	if( (mandar || ordenes_se_va()) && !entran_las_ordenes() )		// retirarse se puede aunque se esté esperando a alguien
		return red_cerrar(), SIM_TERMINADA;
	a_medias = false;
	misc.unlock_seed();
	if( !red_todos() )
	{
		if( !red_se_acabo() )
			return SIM_ESPERA;
		red_cerrar();
		return SIM_TERMINADA;
	}
	sys.process();
	contar_eventos();
	sonidos_del_clima();
	auto_test.after_frame();
	red_comparar();
	secretos_revisar();
	if( !termino() )
		return SIM_SIGUE;
	red_cerrar();		// ya: si no, los demás se quedan esperando mientras acá se miran las hojas del final
	return SIM_TERMINADA;
}

// Lo que hace una vuelta de Sys::main_loop, con las órdenes del jugador donde el 2D atiende los clics
static int32_t paso()
{
	if( situacion != JUGANDO )
		return rechazar(situacion == MUERTA ? "la simulación falló: no se puede seguir" : "no hay ninguna partida");
	if( sys.signal_exit_flag )
		return SIM_TERMINADA;
	return proteger([] {
		if( red_viva() )
			return paso_en_red();
		if( !entran_las_ordenes() )
			return int32_t(SIM_TERMINADA);
		a_medias = false;
		sys.process();
		contar_eventos();
		sonidos_del_clima();
		auto_test.after_frame();
		secretos_revisar();
		return int32_t(termino() ? SIM_TERMINADA : SIM_SIGUE);
	});
}

static int32_t aplicar()
{
	if( situacion != JUGANDO )
		return rechazar("no hay ninguna partida");
	if( sys.signal_exit_flag )
		return SIM_TERMINADA;
	if( red_viva() )		// en pausa tampoco entran: van con el próximo paso, que es de todos
	{
		bool retirarse = false;
		return proteger([&] { retirarse = ordenes_se_va(); 
			if( !retirarse || entran_las_ordenes() )
				return int32_t(SIM_SIGUE);
			red_cerrar();
			return int32_t(SIM_TERMINADA);
		});
	}
	return proteger([] { return int32_t(entran_las_ordenes() ? SIM_SIGUE : SIM_TERMINADA); });
}

// En el 2D una orden entra en el momento; acá espera al próximo paso. En pausa puede haber varias esperando: entran antes de
// guardar, que es lo mismo que harían en ese paso, porque entre una cosa y la otra no pasa nada
static int32_t guardar(const char *ruta, int32_t x, int32_t y, int32_t pisar)
{
	std::string completa = ruta ? ruta : "";
	size_t corte = completa.rfind('/') + 1;
	std::string donde = carpeta(completa.substr(0, corte).c_str()), archivo = completa.substr(corte);

	if( situacion != JUGANDO || sys.signal_exit_flag )
		return rechazar("no hay ninguna partida en marcha para guardar");
	if( red_viva() )
		return rechazar("una partida en red no se guarda");
	if( donde.empty() || archivo.empty() || archivo.size() > 40 )
		return rechazar("no se puede guardar en \"%s\" (va la ruta absoluta, en una carpeta que exista)", completa.c_str());
	if( !pisar && !access(completa.c_str(), F_OK) )
		return rechazar("ya hay un archivo en \"%s\"", completa.c_str());
	return proteger([&] {
		if( !entran_las_ordenes() )
			return rechazar("la partida terminó antes de guardarla");
		const char *falla = partida_guardar(donde, archivo, x, y);
		con_vista = con_vista || !falla;
		return falla ? rechazar("no se guardó \"%s\": %s", completa.c_str(), falla) : int32_t(SIM_SIGUE);
	});
}

static int32_t traspasar(const char *ruta, int32_t x, int32_t y)
{
	int32_t res = guardar(ruta, x, y, 1);
	return res != SIM_SIGUE ? res : proteger([=] {
		return hand_over.write_state(ruta) ? int32_t(SIM_SIGUE) : rechazar("no se pudo escribir al lado de \"%s\"", ruta);
	});
}

static int32_t guardar_sola(const char *ruta, int32_t x, int32_t y)
{
	std::string donde = carpeta(ruta);

	if( situacion != JUGANDO || sys.signal_exit_flag || donde.empty() || red_viva() )
		return rechazar("no se puede guardar sola en \"%s\"", ruta ? ruta : "");
	return proteger([&] {
		const char *falla = partida_guardar_sola(donde, x, y);
		return falla ? rechazar("no se guardó sola en \"%s\": %s", donde.c_str(), falla) : int32_t(SIM_SIGUE);
	});
}

static const char *nombre_para_guardar(const char *ruta)
{
	static std::string texto;

	texto.clear();
	if( situacion == JUGANDO )
		proteger([=] { texto = partida_nombre(ruta && *ruta ? std::string(ruta) + "/" : ""); return int32_t(SIM_SIGUE); });
	return texto.c_str();
}

static const char *que_partida(const char *ruta)
{
	static std::string texto;

	texto.clear();
	if( sistema_listo && situacion != MUERTA )
		proteger([=] { texto = partida_dice(ruta); return int32_t(SIM_SIGUE); });
	return texto.c_str();
}

static int32_t vista(int32_t *x, int32_t *y)
{
	if( situacion != JUGANDO || !con_vista )
		return SIM_ERROR;
	vista_leer(x, y);
	return SIM_SIGUE;
}

static void terminar()
{
	if( situacion != JUGANDO )
		return;
	proteger([] {
		if( red_abierta() )
			red_cerrar();
		remote.disable_process_queue();
		remote.disable_poll_msg();
		sys.mp_clear_request_save();
		sys.sys_flag = SYS_PREGAME;
		sys.signal_exit_flag = 0;
		auto_test.~AutoTest();		// cierra los informes
		new (&auto_test) AutoTest;
		game.deinit();
		return 0;
	});
	if( situacion == JUGANDO )
		situacion = LIBRE;
}

static int32_t muerta()
{
	return situacion == MUERTA;
}

// ------------------------------------------------------------------ mirar

static int resultado()
{
	const GameResult &r = game.result;

	if( hubo_final )
		return r.retire_flag ? SIM_SE_RETIRO : r.player_won ? SIM_GANO : r.player_destroyed ? SIM_PERDIO : SIM_GANO_OTRO;
	if( !sys.signal_exit_flag )
		return SIM_EN_CURSO;
	return sys.signal_exit_flag == 1 ? SIM_CORTADA : SIM_SIN_JUGADOR;
}

void leer_estado(SimEstado *e)
{
	e->cuadro = sys.frame_count - 1;		// begin_loop() lo deja en 1
	e->anio = info.game_year;
	e->mes = info.game_month;
	e->dia = info.game_day;
	e->cuadro_dia = sys.day_frame_count;
	e->velocidad = config.frame_speed;
	e->jugador = nation_array.player_recno;
	e->terminada = sys.signal_exit_flag != 0;
	e->resultado = resultado();
	e->semilla = info.random_seed;
	e->azar = misc.get_random_seed();
	e->terreno = config.terrain_set;
	e->tierra = config.land_mass;
	e->dificultad = config.difficulty_level+1;
	e->niebla = config.fog_of_war != 0;
	e->altura_exacta = altura_exacta;
	e->lluvia = weather.rain_scale();
	e->nieve = weather.snow_scale();
	e->nubes = weather.cloud();
	e->temperatura = weather.temp_c();
	e->viento = weather.wind_speed();
	e->viento_dir = weather.wind_direct();
	e->nieve_suelo = snow_ground_array.snow_thick;
	e->rayo = world.lightning_signal;
	e->truena = weather.is_lightning() != 0;
	e->temblor = weather.is_quake() != 0;
	e->temblor_x = e->temblor ? weather.quake_x : 0;
	e->temblor_y = e->temblor ? weather.quake_y : 0;
	e->toca_guardar = nation_array.player_recno && !sys.signal_exit_flag && info.game_month%2 == 0 && info.game_day == 1 && sys.day_frame_count == 0;
	minimapa_leer(&e->minimapa, &e->minimapa_en_el_suelo);
}

static int32_t estado(SimEstado *e)
{
	memset(e, 0, sizeof(*e));
	if( situacion != JUGANDO )
		return SIM_ERROR;
	return proteger([=] { leer_estado(e); return int32_t(SIM_SIGUE); });
}

static const SimFoto *foto()
{
	static const SimFoto *res;		// static: no la pisa el longjmp de un error

	if( situacion != JUGANDO )
		return NULL;
	return proteger([] { res = foto_sacar(); return int32_t(SIM_SIGUE); }) == SIM_SIGUE ? res : NULL;
}

// Alguien del jugador que manda un edificio o va en un barco
static bool adentro_de_algo(int recno)
{
	return recno >= 1 && recno <= unit_array.size() && !unit_array.is_deleted(recno) && nation_array.player_recno && unit_array[recno]->nation_recno == nation_array.player_recno
		&& (unit_array[recno]->unit_mode == UNIT_MODE_OVERSEE || unit_array[recno]->unit_mode == UNIT_MODE_ON_SHIP);
}

static const char *nombre(int32_t clase, int32_t recno)
{
	static std::string texto;

	texto.clear();
	if( situacion != JUGANDO )
		return "";
	proteger([=] {
		if( clase == 's' )
			texto = nombre_de_sonido(recno);
		else if( clase == 'u' && (foto_a_la_vista(clase, recno) || de_paso_por(recno)) )
		{
			Unit *unidad = (Unit *) unit_array.get_ptr(recno);
			texto = texto_limpio(unidad->unit_name(unidad->is_own() || !unidad->nation_recno));	// el título, sólo cuando el 2D lo muestra
		}
		else if( clase == 'e' && foto_a_la_vista(clase, recno) )
			texto = texto_limpio(firm_array[recno]->firm_name());
		else if( clase == 'p' && foto_a_la_vista(clase, recno) )
			texto = texto_limpio(town_array[recno]->town_name());
		else if( clase == 'r' && foto_a_la_vista(clase, recno) )
			texto = texto_limpio(nation_array[recno]->king_name());		// no nation_name(), que escribe adentro del reino
		else if( clase == 'U' && (foto_a_la_vista('u', recno) || adentro_de_algo(recno)) )
			texto = texto_limpio(((Unit *) unit_array.get_ptr(recno))->unit_name(0));
		else if( clase == 'j' && foto_a_la_vista('e', recno) && firm_array[recno]->overseer_recno && firm_array[recno]->should_show_info() )
			texto = texto_limpio(unit_array[firm_array[recno]->overseer_recno]->unit_name(0));
		else if( clase == 'k' && foto_a_la_vista('u', recno) )
			texto = que_es_la_unidad((Unit *) unit_array.get_ptr(recno));
		else if( clase && strchr("tfxzhomnai", clase) )
			texto = texto_de(clase, recno);
		else if( clase && strchr("bvlcyqQdwWPEF", clase) )
			texto = frase(clase, recno);
		return 0;
	});
	return texto.c_str();
}

// ------------------------------------------------------------------ órdenes

static Orden copiar(const SimOrden *o)
{
	Orden res;
	res.tipo = o->tipo;
	memcpy(res.dato, o->dato, sizeof(res.dato));
	if( o->unidades )
		res.unidades.assign(o->unidades, o->unidades + o->cantidad);
	return res;
}

static int32_t puedo(const SimOrden *o)
{
	if( situacion != JUGANDO )
		return SIM_MOTIVO_SIN_JUGADOR;
	Orden orden = copiar(o);
	return proteger([&] { return orden_revisar(orden); });
}

static int32_t ordenar(const SimOrden *o)
{
	if( situacion != JUGANDO )
		return SIM_MOTIVO_SIN_JUGADOR;
	Orden orden = copiar(o);
	return proteger([&] { return orden_encolar(orden); });
}

static int32_t que_haria(const SimOrden *o)
{
	if( situacion != JUGANDO )
		return SIM_ORDEN_NINGUNA;
	Orden orden = copiar(o);
	return proteger([&] { return orden_que_haria(orden); });
}

// ------------------------------------------------------------------ consultas

template <class T, class Funcion> static const T *consultar(int32_t *cantidad, Funcion f)
{
	static const T *res;		// static: no la pisa el longjmp de un error
	res = NULL;
	*cantidad = 0;
	if( situacion == JUGANDO && proteger([&] { res = f(); return int32_t(SIM_SIGUE); }) == SIM_SIGUE )
		return res;
	*cantidad = 0;
	return NULL;
}

static const SimAccion *acciones(int32_t clase, const int32_t *recnos, int32_t cuantos, int32_t *cantidad)
{
	return consultar<SimAccion>(cantidad, [=] { return acciones_sacar(clase, recnos, cuantos, cantidad); });
}

static const void *detalle(int32_t cual, int32_t clase, int32_t recno, int32_t *cantidad)
{
	return consultar<void>(cantidad, [=] { return detalle_sacar(cual, clase, recno, cantidad); });
}

static const SimEvento *eventos(int32_t *cantidad)
{
	return consultar<SimEvento>(cantidad, [=] { return eventos_sacar(cantidad); });
}

static const int32_t *en_el_recuadro(int32_t x1, int32_t y1, int32_t x2, int32_t y2, int32_t *cantidad)
{
	return consultar<int32_t>(cantidad, [=] { return unidades_en(x1, y1, x2, y2, cantidad); });
}

static const int32_t *la_tropa(int32_t recno, int32_t *cantidad)
{
	return consultar<int32_t>(cantidad, [=] { return tropa_de(recno, cantidad); });
}

static const int32_t *guaridas(int32_t *cantidad)
{
	return consultar<int32_t>(cantidad, [=] { return las_guaridas(cantidad); });
}

static const uint8_t *donde_construir(int32_t unidad, int32_t tipo)
{
	int32_t nada;
	return consultar<uint8_t>(&nada, [=] { return lugares_para(unidad, tipo); });
}

static const char *dialogo(int32_t reino, int32_t tema, int32_t dato1)
{
	static std::string texto;
	texto.clear();
	if( situacion == JUGANDO )
		proteger([=] { texto = texto_dialogo(reino, tema, dato1); return 0; });
	return texto.c_str();
}

static int32_t mirar_secretos(int32_t espia, int32_t cual)
{
	return situacion == JUGANDO && proteger([=] { return int32_t(secretos_mirar(espia, cual)); }) == 1;
}

static int32_t mirando()
{
	return situacion == JUGANDO ? secretos_espia() : 0;
}

static int32_t de_paso(int32_t recno)
{
	return situacion == JUGANDO ? std::max(proteger([=] { return int32_t(de_paso_por(recno)); }), 0) : 0;
}

static int32_t agrupar(int32_t grupo, const int32_t *recnos, int32_t cuantos)
{
	return situacion == JUGANDO ? std::max(proteger([=] { return agrupar_a(grupo, recnos, cuantos); }), 0) : 0;
}

static const SimBuscado *buscar(int32_t que, int32_t clase, int32_t recno, int32_t desde)
{
	int32_t nada;
	return consultar<SimBuscado>(&nada, [=] { return buscado(que, clase, recno, desde); });
}

static void minimapa(int32_t modo, int32_t en_el_suelo)
{
	if( situacion == JUGANDO )
		minimapa_poner(modo, en_el_suelo != 0);
}

static const char *reporte(int32_t cual, int32_t modo, int32_t elegido)
{
	static std::string texto;
	texto.clear();
	if( situacion == JUGANDO && (cual != SIM_REPORTE_FINAL || hubo_final) )
		proteger([=] { texto = reporte_de(cual, modo, elegido); return 0; });
	return texto.c_str();
}

static const char *salon(const char *archivo)
{
	static std::string texto;
	texto.clear();
	if( archivo && *archivo )
	{
		if( sistema_listo && situacion != MUERTA )
			proteger([=] { texto = salon_del_2d(archivo); return 0; });
	}
	else if( situacion == JUGANDO && hubo_final )
		proteger([] { texto = salon_de_este_final(); return 0; });
	return texto.c_str();
}

static int32_t idioma(const char *codigo)
{
	return sistema_listo && situacion != MUERTA ? proteger([=] { return int32_t(elegir_idioma(codigo)); }) == 1 : 0;
}

static const char *texto(const char *cual)
{
	static const char *res;
	res = NULL;
	if( sistema_listo && situacion != MUERTA )
		proteger([=] { res = texto_de_interfaz(cual); return 0; });
	return res;
}

static const char *enciclopedia(int32_t clase, int32_t cual)
{
	static std::string s;
	s.clear();
	if( sistema_listo && situacion != MUERTA )
		proteger([=] { s = enciclopedia_de(clase, cual); return 0; });
	return s.c_str();
}

static const char *escenarios(const char *cual)
{
	static std::string s;
	s.clear();
	if( sistema_listo && situacion != MUERTA )
		proteger([=] { s = escenarios_de(cual ? cual : ""); return 0; });
	return s.c_str();
}

static const char *lecciones(const char *cual)
{
	static std::string s;
	s.clear();
	if( sistema_listo && situacion != MUERTA )
		proteger([=] { s = lecciones_de(cual ? cual : ""); return 0; });
	return s.c_str();
}

static const char *paginas(const char *cual)
{
	static std::string s;
	s.clear();
	if( sistema_listo && situacion != MUERTA )
		proteger([=] { s = paginas_en_texto(cual ? cual : ""); return 0; });
	return s.c_str();
}

static int32_t leccion(int32_t *pagina)
{
	*pagina = 0;
	return situacion == JUGANDO ? std::max(proteger([=] { return int32_t(leccion_en_marcha(pagina)); }), 0) : 0;
}

static void pasar_pagina(int32_t cual)
{
	if( situacion == JUGANDO )
		proteger([=] { leccion_pagina(cual); return 0; });
}

static int32_t dejar_leccion()
{
	return situacion == JUGANDO && orden_dejar_leccion() ? int32_t(SIM_SIGUE) : rechazar("no hay ninguna lección en marcha");
}

static const char *rotulo(int32_t cual, int32_t de)
{
	static std::string s;
	s.clear();
	if( situacion == JUGANDO )
		proteger([=] { s = texto_de_rotulo(cual, de); return 0; });
	return s.c_str();
}

static const uint8_t *dibujo(int32_t clase, int32_t cual, int32_t rango, int32_t *ancho, int32_t *alto)
{
	int32_t nada;
	if( clase && strchr("ESTB", clase) )
	{
		static const uint8_t *res;		// static: no la pisa el longjmp de un error
		res = NULL;
		if( sistema_listo && situacion != MUERTA )
			proteger([=] { res = dibujo_de(clase, cual, rango, ancho, alto); return 0; });
		return res;
	}
	if( clase == 'L' && !hubo_final )
		return NULL;
	return consultar<uint8_t>(&nada, [=] { return dibujo_de(clase, cual, rango, ancho, alto); });
}

static const char *error()
{
	return ultimo_error;
}

static int32_t manda(const int32_t *recnos, int32_t cuantos)
{
	if( situacion != JUGANDO )
		return 0;
	int32_t res = proteger([=] { return la_que_manda(recnos, cuantos); });
	return res == SIM_ERROR ? 0 : res;
}

// ------------------------------------------------------------------ sonidos

static const SimSonido *sonidos(int32_t x, int32_t y, int32_t giro, int32_t libres, int32_t *cantidad)
{
	return consultar<SimSonido>(cantidad, [=] { return sonidos_sacar(x, y, giro, libres, cantidad); });
}

static void hablar(int32_t que, int32_t clase, int32_t recno, int32_t cual)
{
	if( situacion == JUGANDO )
		proteger([=] { sonidos_hablar(que, clase, recno, cual); return 0; });
}

static const uint8_t *onda(const char *nombre, int32_t *largo)
{
	static const uint8_t *res;		// static: no la pisa el longjmp de un error
	res = NULL;
	*largo = 0;
	if( sistema_listo && situacion != MUERTA )
		proteger([=] { res = onda_de(nombre, largo); return 0; });
	return res;
}

// ------------------------------------------------------------------ en red

static bool se_puede_la_sala()
{
	return sistema_listo && situacion == LIBRE;
}

static int32_t red_empezar_con(const SimOpciones *o)
{
	if( red_abierta() )
		proteger([] { red_cerrar(); return 0; });
	if( situacion == LIBRE && preparar(o) != SIM_SIGUE )
		return SIM_ERROR;
	if( !se_puede_la_sala() )
		return rechazar("hay una partida en marcha en este proceso");
	return proteger([=] { return red_abrir(o->jugador); });
}

static int32_t red_buscar(const SimOpciones *o) { return red_empezar_con(o); }

static int32_t red_crear(const SimOpciones *o, const char *nombre, const char *clave)
{
	int32_t res = red_empezar_con(o);
	return res != SIM_SIGUE ? res : proteger([=] { return red_crear_sala(nombre, clave); });
}

static int32_t red_unirse(int32_t cual, const char *direccion, const char *clave)
{
	return se_puede_la_sala() && red_abierta() ? proteger([=] { return red_entrar(cual, direccion, clave); }) : rechazar("falta red_buscar()");
}

static int32_t red_clave(const char *clave) { return se_puede_la_sala() && red_abierta() ? proteger([=] { return red_otra_clave(clave); }) : int32_t(SIM_ERROR); }

static int32_t red_atender()
{
	return situacion == MUERTA ? int32_t(SIM_ERROR) : red_abierta() ? proteger([] { red_escuchar(); return int32_t(SIM_SIGUE); }) : int32_t(SIM_SIGUE);
}

template <std::string (*cual)()> static const char *red_texto()
{
	static std::string texto;
	texto.clear();
	if( situacion != MUERTA )
		proteger([] { texto = cual(); return 0; });
	return texto.c_str();
}

static int32_t red_elegir(const char *que, int32_t valor) { return se_puede_la_sala() && red_abierta() ? proteger([=] { return red_pedir(que, valor); }) : int32_t(SIM_ERROR); }

static void red_ajustes(SimAjustes *a)
{
	if( se_puede_la_sala() && red_abierta() )
		proteger([=] { red_ver_ajustes(a); return 0; });
}

static int32_t red_poner_ajustes(const SimAjustes *a)
{
	if( const char *mal = ajustes_revisar(*a) )
		return rechazar("el ajuste %s está fuera de lugar", mal);
	return se_puede_la_sala() && red_abierta() ? proteger([=] { return red_cambiar_ajustes(*a); }) : int32_t(SIM_ERROR);
}

static int32_t red_decir(const char *texto) { return se_puede_la_sala() && red_abierta() ? proteger([=] { return red_hablar(texto); }) : int32_t(SIM_ERROR); }

static void red_salir()
{
	if( red_abierta() && situacion == LIBRE )		// jugando, terminar()
		proteger([] { red_cerrar(); return 0; });
}

static int32_t red_velocidad(int32_t velocidad)
{
	if( situacion != JUGANDO || velocidad < 0 || velocidad > 99 || red_mirando() )		// la de quienes juegan
		return SIM_ERROR;
	if( !red_viva() )		// sin mensajes, y sin la vuelta que da set_speed(0)
	{
		config.frame_speed = velocidad;
		return SIM_SIGUE;
	}
	if( !red_se_puede_ir_a(velocidad) )
		return SIM_ERROR;
	return proteger([=] {
		if( velocidad != config.frame_speed )
			sys.set_speed(velocidad, COMMAND_PLAYER);
		return int32_t(SIM_SIGUE);
	});
}

// Por Internet. Las de otro hilo van sin proteger(): no tocan nada del juego
static int32_t red_internet(const SimOpciones *o, int32_t papel, int32_t cual_soy, const char *nombre)
{
	int32_t res = red_empezar_con(o);
	return res != SIM_SIGUE ? res : proteger([=] { return red_por_internet(papel, cual_soy, nombre); });
}

static const uint8_t *red_sale(int32_t *largo)
{
	static std::string sale;
	sale = mp_relay.take();
	*largo = sale.size();
	return (const uint8_t *) sale.data();
}

static void red_entra(const uint8_t *datos, int32_t largo) { mp_relay.put((const char *) datos, largo); }
static void red_enlace(int32_t volvio) { volvio ? mp_relay.reconnected() : mp_relay.give_up(); }
static int32_t red_tanda() { return mp_relay.next_batch(); }
static int32_t red_faltan() { return situacion == JUGANDO ? red_faltan_pasos() : 0; }

#ifdef _WIN32
extern "C" __declspec(dllexport) const SimApi *sim_api(void)
#else
extern "C" __attribute__((visibility("default"))) const SimApi *sim_api(void)
#endif
{
	static const SimApi api = { SIM_VERSION, iniciar, paso, terminar, estado, foto, nombre, error,
		puedo, ordenar, que_haria, ordenes_grabacion,
		acciones, detalle, eventos, en_el_recuadro, donde_construir, dialogo, idioma, seguir, preparar, texto, rotulo, dibujo, manda, sonidos, hablar, onda,
		aplicar, guardar, traspasar, guardar_sola, nombre_para_guardar, que_partida, reporte, mirar_secretos, mirando, de_paso, vista, agrupar, buscar, minimapa, salon,
		ajustes_con_nivel, ajustes_dificultad, enciclopedia, escenarios, lecciones, paginas, leccion, pasar_pagina, dejar_leccion, la_tropa, guaridas, muerta,
		red_buscar, red_texto<red_lista>, red_crear, red_unirse, red_clave, red_atender, red_texto<red_en_la_sala>, red_elegir, red_ajustes, red_poner_ajustes, red_texto<red_dichos>,
		red_decir, red_salir, red_texto<red_que_avisa>, [] { return int32_t(red_hay()); }, red_velocidad,
		red_internet, red_sale, red_entra, red_enlace, red_tanda, red_faltan, red_entrada, red_surgir, red_lugares };
	return &api;
}
