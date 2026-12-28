// Juega con las manos: elige cosas, toca botones y da órdenes en vueltas fijas del bucle, y anota en cada una qué
// quedó elegido, los píxeles de la pantalla y cada sonido que se pidió (7k-moderno, GPL-2.0-or-later).
// Se enlaza con los .o ya compilados usando --wrap: no toca juego/. La corre "./sk probar eventos".
//
// Con la misma semilla hace siempre lo mismo, así que dos versiones del juego se comparan renglón por renglón.
// Variables:
//   MANO      semilla de lo que hace la mano
//   VUELTAS   cuántas vueltas del bucle
//   SALIDA    archivo con un renglón por vuelta (V) y uno por sonido (S)
//   GUION     "azar" (por defecto) o el nombre de uno de los guiones de abajo
//   SIN_MUERTES  la mano sólo hace lo que puede una persona: nada muere ni cae porque sí. Para ordenes.cpp
//   FOTOS     "120,300": guarda la pantalla de esas vueltas, en la carpeta de SALIDA
#include <ALL.h>
#include <stdlib.h>
#include <string.h>
#include <string>
#include <vector>
#define private public
#define protected public
#include <OSYS.h>
#include <OSERES.h>
#undef private
#undef protected
#include <OCONFIG.h>
#include <OFIRMALL.h>
#include <OGAME.h>
#include <OGODRES.h>
#include <OHELP.h>
#include <OINFO.h>
#include <OINGMENU.h>
#include <OMISC.h>
#include <OMOUSE.h>
#include <ONATION.h>
#include <ORACERES.h>
#include <OOPTMENU.h>
#include <OPOWER.h>
#include <OSE.h>
#include <OSITE.h>
#include <OSPY.h>
#include <OTALKRES.h>
#include <OTECHRES.h>
#include <OTOWN.h>
#include <OUNITALL.h>
#include <OVGA.h>
#include <OVGABUF.h>
#include <OWORLD.h>
#include <SDL.h>
#if __has_include(<SimEvent.h>)		// para compararlo con el juego de antes, que no la tenía
#include <SimEvent.h>
#define COLA
#endif

// En ordenes.cpp, si está enlazado: lo que hizo la mano, para repetirlo en el puente de Godot
extern "C" __attribute__((weak)) void mano_empieza();
extern "C" __attribute__((weak)) void mano_termina();
extern "C" __attribute__((weak)) void paso_termina();
// En todas.cpp: una partida donde se pueda dar cualquier orden, y darlas
extern "C" __attribute__((weak)) void preparar(int vuelta);
extern "C" __attribute__((weak)) void prohibidas(int vuelta);
extern "C" __attribute__((weak)) void todas(int vuelta);
extern "C" __attribute__((weak)) void rutas(int vuelta);

static FILE *out;
static int   vuelta;			// vueltas del bucle desde el principio
bool en_paso;					// adentro de Sys::process()
static bool  en_manos;		// adentro de Sys::detect()
static int   esperas;		// sondeos adentro de este detect(): el juego espera algo de la persona
static int   afuera;			// sondeos entre dos detect(): la pantalla del final de la partida
static int   sondeos;		// cuántas veces se sondeó adentro de un paso
static int   dibujos;		// cuántas veces se dibujó el panel adentro de un paso
static int   mas_eventos;	// los que hubo en el paso que más tuvo
static int   perdidos;		// eventos que no entraron en la cola

// ------------------------------------------------------------------ una mano que siempre hace lo mismo

static uint32_t azar_mano;
static int azar(int n)		// nunca misc.random: gastaría el azar de la partida
{
	azar_mano = azar_mano * 1103515245u + 12345u;
	return int((azar_mano >> 8) % n);
}

static void apretar(int x, int y, int boton)
{
	mouse.cur_x = x;
	mouse.cur_y = y;
	mouse.add_event(boton ? RIGHT_BUTTON : LEFT_BUTTON);
}

static void soltar(int x, int y, int boton)
{
	mouse.cur_x = x;
	mouse.cur_y = y;
	mouse.add_event(boton ? RIGHT_BUTTON_RELEASE : LEFT_BUTTON_RELEASE);
}

static void tecla(unsigned codigo)
{
	mouse.add_key_event(codigo, misc.get_time());
}

// ------------------------------------------------------------------ elegir algo, como con un clic

static bool sirve(int reino) { return reino == nation_array.player_recno || azar(6) == 0; }

static bool elegir_edificio(int tipo = 0)
{
	std::vector<int> v;
	for( int i=1 ; i<=firm_array.size() ; i++ )
	{
		if( firm_array.is_deleted(i) || (tipo && firm_array[i]->firm_id != tipo) )
			continue;
		if( tipo ? firm_array[i]->nation_recno == nation_array.player_recno : sirve(firm_array[i]->nation_recno) || firm_array[i]->player_spy_count )
			v.push_back(i);
	}
	if( v.empty() )
		return false;
	Firm *f = firm_array[v[azar(v.size())]];
	world.go_loc(f->center_x, f->center_y, 1);
	return true;
}

static bool elegir_pueblo(bool propio = false)
{
	std::vector<int> v;
	for( int i=1 ; i<=town_array.size() ; i++ )
		if( !town_array.is_deleted(i) && (propio ? town_array[i]->nation_recno == nation_array.player_recno : sirve(town_array[i]->nation_recno)) )
			v.push_back(i);
	if( v.empty() )
		return false;
	Town *t = town_array[v[azar(v.size())]];
	world.go_loc(t->loc_x1, t->loc_y1, 1);
	return true;
}

static bool elegir_unidad(int clase = 0)
{
	std::vector<int> v;
	for( int i=1 ; i<=unit_array.size() ; i++ )
		if( !unit_array.is_deleted(i) && unit_array[i]->is_visible() && sirve(unit_array[i]->nation_recno)
			 && (!clase || unit_res[unit_array[i]->unit_id]->unit_class == clase) )
			v.push_back(i);
	if( v.empty() )
		return false;
	Unit *u = unit_array[v[azar(v.size())]];
	world.go_loc(u->next_x_loc(), u->next_y_loc(), 1);
	return true;
}

// ------------------------------------------------------------------ lo que pasa solo: algo elegido se muere

static void matar_lo_elegido()
{
	if( firm_array.selected_recno )
		firm_array[firm_array.selected_recno]->hit_points = 0;
	else if( town_array.selected_recno && town_array[town_array.selected_recno]->nation_recno )
		for( int i=0 ; i<100 && town_array.selected_recno && !town_array.is_deleted(town_array.selected_recno) ; i++ )
			town_array[town_array.selected_recno]->kill_town_people(0, 0);
	else if( unit_array.selected_recno )
	{
		Unit *u = unit_array[unit_array.selected_recno];
		if( u->rank_id != RANK_KING || u->nation_recno != nation_array.player_recno )
			u->hit_points = 0;
	}
}

static int muerte_en;		// en qué vuelta, adentro del paso
static int reino_en;			// cuándo desaparece un reino, y cuál
static int reino_cual;

// ------------------------------------------------------------------ la mano

static int espia_en(int reino)		// un espía propio en un pueblo de ese reino
{
	for( int i=1 ; i<=town_array.size() ; i++ )
	{
		if( town_array.is_deleted(i) || town_array[i]->nation_recno != reino )
			continue;
		Town *t = town_array[i];
		int raza = t->majority_race();
		if( t->jobless_race_pop_array[raza-1] <= t->race_spy_count_array[raza-1] )
			continue;
		int n = spy_array.add_spy();
		Spy *e = spy_array[n];
		e->spy_skill = 20 + azar(80);
		e->spy_loyalty = 100;
		e->race_id = raza;
		e->name_id = race_res[raza]->get_new_name_id();
		e->true_nation_recno = nation_array.player_recno;
		e->cloaked_nation_recno = reino;
		e->set_place(SPY_TOWN, i);
		return n;
	}
	return 0;
}

static struct { int vuelta, x, y, boton; } pendiente;		// soltar el botón

static void tocar(int x, int y, int boton, int dura = 2)
{
	apretar(x, y, boton);
	pendiente = { vuelta + dura, x, y, boton };
}

static void mano_al_azar()
{
	static const unsigned teclas[] = { SDLK_F1, SDLK_F2, SDLK_F3, SDLK_F4, SDLK_F5, SDLK_F6, SDLK_F7, SDLK_F8, SDLK_F9, SDLK_DELETE, 'r', 't', 'b', 'p', 'l', 'm', ',', '.', 'h', 'c', 'x', 'z' };

	if( vuelta % 7 )
		return;
	switch( azar(24) )
	{
	case 0: case 1: elegir_edificio(); break;
	case 2: elegir_pueblo(); break;
	case 3: elegir_unidad(); break;
	case 4: if( azar(3) == 0 ) muerte_en = vuelta; break;
	case 5: if( azar(2) ) tecla(teclas[azar(sizeof(teclas)/sizeof(teclas[0]))]); break;
	case 6: tocar(ZOOM_X1+20+azar(ZOOM_WIDTH-40), ZOOM_Y1+20+azar(ZOOM_HEIGHT-40), 1); break;		// mandar
	case 7: tocar(ZOOM_X1+20+azar(ZOOM_WIDTH-40), ZOOM_Y1+20+azar(ZOOM_HEIGHT-40), 0, 1+azar(3)); break;
	case 8:		// arrastrar un cuadro
	{
		int x = ZOOM_X1+20+azar(ZOOM_WIDTH-40), y = ZOOM_Y1+20+azar(ZOOM_HEIGHT-40);
		apretar(x, y, 0);
		pendiente = { vuelta + 3, ZOOM_X1+20+azar(ZOOM_WIDTH-40), ZOOM_Y1+20+azar(ZOOM_HEIGHT-40), 0 };
		break;
	}
	default:		// casi siempre, el panel
		mouse.skey_state = azar(8) ? 0 : LEFT_SHIFT_KEY_MASK;
		tocar(INFO_X1+azar(INFO_X2-INFO_X1), INFO_Y1+azar(INFO_Y2-INFO_Y1), azar(4) == 0, 1+azar(4));
	}
}

// ------------------------------------------------------------------ una campaña corta, siempre la misma

void en_casillero(int x, int y, int boton)
{
	world.go_loc(x, y, 0);
	tocar(ZOOM_X1 + (x-world.zoom_matrix->top_x_loc)*ZOOM_LOC_WIDTH + 16, ZOOM_Y1 + (y-world.zoom_matrix->top_y_loc)*ZOOM_LOC_HEIGHT + 16, boton);
}

bool buscar_lugar(int tipo, Town *cerca, int desde, int *x, int *y)		// tipo 0: para un pueblo
{
	int region = world.get_loc(cerca->loc_x2+1, cerca->loc_y2+1)->region_id;
	for( int r = desde; r < 60; r++ )
		for( *y = cerca->center_y-r; *y <= cerca->center_y+r; ++*y )
			for( *x = cerca->center_x-r; *x <= cerca->center_x+r; ++*x )
				if( *x >= 2 && *y >= 2 && *x < MAX_WORLD_X_LOC-8 && *y < MAX_WORLD_Y_LOC-8 && MAX(abs(*x-cerca->center_x), abs(*y-cerca->center_y)) == r
					 && world.get_loc(*x, *y)->region_id == region && (tipo ? world.can_build_firm(*x, *y, tipo) : world.can_build_town(*x, *y)) )
					return true;
	return false;
}

static Town *pueblo_ajeno(Town *cerca)
{
	Town *mejor = NULL;
	for( int i=1 ; i<=town_array.size() ; i++ )
		if( !town_array.is_deleted(i) && !town_array[i]->nation_recno && town_array[i]->region_id == cerca->region_id
			 && (!mejor || misc.points_distance(town_array[i]->center_x, town_array[i]->center_y, cerca->center_x, cerca->center_y)
				 < misc.points_distance(mejor->center_x, mejor->center_y, cerca->center_x, cerca->center_y)) )
			mejor = town_array[i];
	return mejor;
}

static void elegir_oficio(int oficio)
{
	for( int i=1 ; i<=unit_array.size() ; i++ )
		if( !unit_array.is_deleted(i) && unit_array[i]->is_visible() && unit_array[i]->nation_recno == nation_array.player_recno
			 && unit_array[i]->skill.skill_id == oficio )
			world.go_loc(unit_array[i]->next_x_loc(), unit_array[i]->next_y_loc(), 1);
}

// Recluta y entrena, lleva a la gente, funda un pueblo, construye un fuerte y ataca. Todo con teclas y clics
static void campana()
{
	static int casa, x, y;
	Town *t = casa ? town_array[casa] : NULL;

	if( vuelta == 10 )
	{
		elegir_pueblo(true);
		casa = town_array.selected_recno;
	}
	if( vuelta >= 14 && vuelta < 50 && vuelta % 6 == 2 )
		tecla('r');
	if( vuelta == 52 )
		tecla('b');
	if( vuelta == 56 )
		tocar(INFO_X1+100, INFO_Y1+47, 0);			// un constructor
	if( vuelta == 90 )										// un cuadro con todos los reclutas adentro
	{
		world.go_loc(t->center_x, t->center_y, 0);
		apretar(ZOOM_X1+3, ZOOM_Y1+3, 0);
		pendiente = { vuelta + 3, ZOOM_X2-3, ZOOM_Y2-3, 0 };
	}
	if( vuelta == 100 && buscar_lugar(0, t, 9, &x, &y) )
		en_casillero(x+2, y+7, 1);						// primero se acercan
	if( vuelta == 160 )
		tecla('t');
	if( vuelta == 164 )
		en_casillero(x, y, 0);							// y ahí fundan
	if( vuelta == 420 )
		elegir_oficio(SKILL_CONSTRUCTION);
	if( vuelta == 424 )
		tecla('b');
	if( vuelta == 428 )
		tocar(INFO_X1+50, INFO_Y1+30, 0);			// un fuerte
	if( vuelta == 434 && buscar_lugar(FIRM_CAMP, t, 7, &x, &y) )
		en_casillero(x, y, 0);
	if( vuelta == 640 )										// uno más, y se arrepiente: que vuelva a entrar al pueblo
		world.go_loc(t->loc_x1, t->loc_y1, 1);
	if( vuelta == 644 )
		tecla('r');
	if( vuelta == 650 )
		elegir_oficio(0);
	if( vuelta == 654 )
		en_casillero(t->center_x, t->center_y, 1);
	if( vuelta == 700 )
		elegir_edificio(FIRM_CAMP);
	if( vuelta == 704 )
		tecla('r');											// sale el rey con sus soldados
	if( vuelta == 712 )
		en_casillero(pueblo_ajeno(t)->center_x, pueblo_ajeno(t)->center_y, 1);
}

// Con el panel de una caravana abierto, se vende el edificio de una parada a la que no está yendo, y se tocan los botones de
// esa parada, que siguen ahí hasta que la caravana revise su ruta: cada carga dos veces, y "Ver parada" (T-46)
static void parada_vendida()
{
	static int cual, tocados;
	if( vuelta == 10 )
		for( int i=1 ; i<=unit_array.size() ; i++ )
			if( !unit_array.is_deleted(i) && unit_array[i]->nation_recno == nation_array.player_recno && unit_array[i]->unit_id == UNIT_CARAVAN
				 && unit_array[i]->is_visible() && ((UnitCaravan *) unit_array[i])->stop_defined_num > 1 )
				world.go_loc(unit_array[i]->next_x_loc(), unit_array[i]->next_y_loc(), 1);
	if( vuelta < 20 || vuelta > 200 || vuelta % 4 )
		return;
	Unit *u = unit_array.selected_recno ? unit_array[unit_array.selected_recno] : NULL;
	UnitCaravan *c = u && u->unit_id == UNIT_CARAVAN ? (UnitCaravan *) u : NULL;
	if( vuelta == 20 && c )
	{
		cual = c->dest_stop_id == 1 ? 1 : 0;
		firm_array[c->stop_array[cual].firm_recno]->sell_firm(COMMAND_PLAYER);
	}
	else if( c && c->stop_array[cual].firm_recno && firm_array.is_deleted(c->stop_array[cual].firm_recno) && tocados < 17 )
	{
		if( tocados < 16 )
			tocar(INFO_X1+81 + tocados/2*17, INFO_Y1+80 + cual*60, 0);
		else
			tocar(INFO_X1+130, INFO_Y1+100 + cual*60, 0);
		tocados++;
	}
	if( vuelta == 200 && tocados < 17 )
		fprintf(out, "MAL vuelta 200: sólo se tocaron %d botones de la parada vendida\n", tocados);
}

// ------------------------------------------------------------------ lo que la mano no encuentra tocando al azar

void hablar(int reino, int tema, int dato1, int dato2)
{
	TalkMsg m;
	memset((void *) &m, 0, sizeof(m));
	m.from_nation_recno = nation_array.player_recno;
	m.to_nation_recno = reino;
	m.talk_id = tema;
	m.talk_para1 = dato1;
	m.talk_para2 = dato2;
	talk_res.send_talk_msg(&m, COMMAND_PLAYER);
}

// Entregarle el reino a otro, y contestar que sí a "¿quiere quedarse?"
static void rendirse()
{
	if( vuelta == 60 )
		hablar(nation_array.player_recno == 1 ? 2 : 1, TALK_SURRENDER, 1, 0);
}

// Los guiones: cada uno repite una situación. "cada" vueltas vuelve a elegir.
static void guion(const std::string &g)
{
	static const struct { const char *nombre; int tipo; } edificios[] = {
		{ "fuerte", FIRM_CAMP }, { "puerto", FIRM_HARBOR }, { "guerra", FIRM_WAR_FACTORY }, { "posada", FIRM_INN }, { "torre", FIRM_RESEARCH },
		{ "mercado", FIRM_MARKET }, { "fabrica", FIRM_FACTORY }, { "mina", FIRM_MINE }, { "sede", FIRM_BASE } };
	static const struct { const char *nombre; int clase; } unidades[] = {
		{ "persona", UNIT_CLASS_HUMAN }, { "caravana", UNIT_CLASS_CARAVAN }, { "barco", UNIT_CLASS_SHIP }, { "dios", UNIT_CLASS_GOD } };

	if( vuelta % 7 )
		return;
	int n = vuelta / 7;
	bool elegido = false;
	if( n % 30 == 0 )
	{
		for( const auto &e : edificios )
			elegido = elegido || (g == e.nombre && elegir_edificio(e.tipo));
		for( const auto &u : unidades )
			elegido = elegido || (g == u.nombre && elegir_unidad(u.clase));
		if( g == "pueblo" )
			elegido = elegir_pueblo(true);
		if( g == "espia" )			// un edificio ajeno con un espía propio
		{
			std::vector<int> v;
			for( int i=1 ; i<=firm_array.size() ; i++ )
				if( !firm_array.is_deleted(i) && firm_array[i]->player_spy_count && firm_array[i]->nation_recno != nation_array.player_recno )
					v.push_back(i);
			if( !v.empty() )
			{
				Firm *f = firm_array[v[azar(v.size())]];
				world.go_loc(f->center_x, f->center_y, 1);
				elegido = true;
			}
		}
		if( g == "reino" && nation_array.player_recno )			// mirar los reportes de otro reino, y que en medio del paso ese reino o el espía caigan
		{
			reino_cual = nation_array.player_recno;
			for( int i=nation_array.size() ; i>0 && n < 150 ; i-- )		// a la quinta, el de la persona
				if( !nation_array.is_deleted(i) && nation_array[i]->is_ai() )
					reino_cual = i;
			static const int vistas[] = { MODE_TOWN, MODE_MILITARY, MODE_ECONOMY, MODE_NATION };
			int espia = n % 60 && reino_cual != nation_array.player_recno ? espia_en(reino_cual) : 0;
			sys.set_view_mode(MODE_NORMAL);
			sys.set_view_mode(vistas[n/30%4], reino_cual, espia);
			reino_en = vuelta + 25;
			if( espia && n % 120 == 30 )
				reino_cual = -espia;
			elegido = true;
		}
		if( elegido )
			return;
	}
	if( n % 30 == 29 && azar(3) == 0 )
		muerte_en = vuelta;
	else if( azar(12) == 0 )
		tocar(ZOOM_X1+20+azar(ZOOM_WIDTH-40), ZOOM_Y1+20+azar(ZOOM_HEIGHT-40), 1);
	else
	{
		mouse.skey_state = azar(8) ? 0 : LEFT_SHIFT_KEY_MASK;
		tocar(INFO_X1+azar(INFO_X2-INFO_X1), INFO_Y1+azar(INFO_Y2-INFO_Y1), azar(4) == 0, 1+azar(4));
	}
}

// ------------------------------------------------------------------ anotar

static uint32_t suma(int x1, int y1, int x2, int y2)
{
	uint32_t h = 2166136261u;
	for( int y=y1 ; y<=y2 ; y++ )
	{
		const unsigned char *p = (const unsigned char *) vga_front.buf_ptr(0, y);
		for( int x=x1 ; x<=x2 ; x++ )
			h = (h ^ p[x]) * 16777619u;
	}
	return h;
}

static void anotar()
{
	int elegidas = 0;
	uint32_t cuales = 0;
	for( int i=1 ; i<=unit_array.size() ; i++ )
		if( !unit_array.is_truly_deleted(i) && unit_array[i]->selected_flag )
		{
			elegidas++;
			cuales = cuales * 31 + i;
		}
	fprintf(out, "V %d cuadro=%u azar=%08x edificio=%d pueblo=%d unidad=%d sitio=%d cuenta=%d marcadas=%d:%x orden=%d vista=%d reino=%d espia=%d "
		"soborno=%d panel=%08x mapa=%08x arriba=%08x zoom=%08x\n",
		vuelta, sys.frame_count, (unsigned) misc.get_random_seed(), firm_array.selected_recno, town_array.selected_recno, unit_array.selected_recno,
		site_array.selected_recno, unit_array.selected_count, elegidas, cuales, power.command_id, sys.view_mode, info.viewing_nation_recno,
		info.viewing_spy_recno, Firm::bribe_result*10+Firm::assassinate_result,
		suma(ZOOM_X2+1, INFO_Y1-6, VGA_WIDTH-1, VGA_HEIGHT-1), suma(MAP_X1, MAP_Y1, MAP_X2, MAP_Y2), suma(0, 0, VGA_WIDTH-1, ZOOM_Y1-1),
		suma(ZOOM_X1, ZOOM_Y1, ZOOM_X2, ZOOM_Y2));

	// nada elegido puede ser algo que ya no está
	if( (firm_array.selected_recno && firm_array.is_deleted(firm_array.selected_recno))
		 || (town_array.selected_recno && town_array.is_deleted(town_array.selected_recno))
		 || (site_array.selected_recno && site_array.is_deleted(site_array.selected_recno))
		 || (unit_array.selected_recno && unit_array.is_truly_deleted(unit_array.selected_recno)) )
	{
		fprintf(out, "MAL vuelta %d: quedó elegido algo que ya no existe\n", vuelta);
	}
}

static void sacar_foto()
{
	static const char *fotos = getenv("FOTOS");
	for( const char *p = fotos ; p && *p ; p = strchr(p, ',') ? strchr(p, ',')+1 : NULL )
		if( atoi(p) == vuelta )
		{
			std::string f = getenv("SALIDA");
			f = f.substr(0, f.rfind('/')) + "/vuelta-" + std::to_string(vuelta) + ".bmp";
			vga_front.write_bmp_file(const_cast<char *>(f.c_str()));
		}
}

extern "C" {

// ------------------------------------------------------------------ el tiempo, que también es fijo

unsigned long __wrap__ZN4Misc8get_timeEv(Misc *) { return 100000 + vuelta * 40 + esperas * 5; }
void __real__ZN3Vga15handle_messagesEv(Vga *);
void __wrap__ZN3Vga15handle_messagesEv(Vga *self) { if( vuelta < 3 ) __real__ZN3Vga15handle_messagesEv(self); }

// ------------------------------------------------------------------ una vuelta

void __real__ZN3Sys6detectEv(Sys *);
void __wrap__ZN3Sys6detectEv(Sys *self)
{
	if( !out )
	{
		out = fopen(getenv("SALIDA"), "w");
		azar_mano = getenv("MANO") ? atoi(getenv("MANO")) : 1;
		config.help_mode = NO_HELP;
		// la partida de ejemplo era de la máquina, y le quedó la lista de sus edificios, que ya nadie actualiza
		if( Nation *yo = ~nation_array )		// en una demo no hay
		{
			yo->ai_town_count = yo->ai_base_count = yo->ai_mine_count = yo->ai_factory_count = yo->ai_camp_count = yo->ai_research_count = 0;
			yo->ai_war_count = yo->ai_harbor_count = yo->ai_market_count = yo->ai_inn_count = yo->ai_general_count = yo->ai_caravan_count = yo->ai_ship_count = 0;
		}
	}
	else
		anotar();
	sacar_foto();
	vuelta++;
	afuera = 0;
	mouse.left_press = mouse.left_press && pendiente.vuelta;

	if( vuelta >= atoi(getenv("VUELTAS")) )
	{
		fprintf(out, "FIN sondeos=%d dibujos=%d eventos=%d perdidos=%d\n", sondeos, dibujos, mas_eventos, perdidos);
		fclose(out);
		_Exit(0);
	}

	static const std::string cual = getenv("GUION") ? getenv("GUION") : "azar";
	if( pendiente.vuelta && vuelta >= pendiente.vuelta )
	{
		soltar(pendiente.x, pendiente.y, pendiente.boton);
		pendiente.vuelta = 0;
	}
	else if( !pendiente.vuelta && !in_game_menu.is_active() && !option_menu.is_active() )
	{
		if( cual == "campana" )
			campana();
		else if( cual == "vendida" )
			parada_vendida();
		else if( cual == "azar" )
			mano_al_azar();
		else if( cual != "todas" && cual != "preparar" && cual != "prohibidas" && cual != "rutas" )
			guion(cual);
	}
	if( mano_empieza )
		mano_empieza();
	en_manos = true;
	if( cual == "rendirse" )
		rendirse();
	if( cual == "retirarse" && vuelta == 60 )
		game.game_end(0, 0, 0, 1);		// el botón del menú de partida
	if( cual == "preparar" )
		preparar(vuelta);
	if( cual == "prohibidas" )
		prohibidas(vuelta);
	if( cual == "todas" )
		todas(vuelta);
	if( cual == "rutas" )
		rutas(vuelta);
	__real__ZN3Sys6detectEv(self);
	en_manos = false;
	if( mano_termina )
		mano_termina();
	esperas = 0;
}

void __real__ZN3Sys7processEv(Sys *);
void __wrap__ZN3Sys7processEv(Sys *self)
{
	en_paso = true;
	if( getenv("SIN_MUERTES") )
		muerte_en = reino_en = 0;
	if( muerte_en == vuelta )
		matar_lo_elegido();
	if( reino_en && reino_en == vuelta && reino_cual < 0 )
	{
		if( !spy_array.is_deleted(-reino_cual) )
			spy_array[-reino_cual]->get_killed();
	}
	else if( reino_en && reino_en == vuelta && reino_cual && !nation_array.is_deleted(reino_cual) )
	{
		int otro = nation_array.player_recno;		// se le rinde a otro de la máquina, si queda alguno
		for( int i=1 ; i<=nation_array.size() ; i++ )
			if( !nation_array.is_deleted(i) && i != reino_cual && nation_array[i]->is_ai() )
				otro = i;
		nation_array[reino_cual]->surrender(otro);
	}
	__real__ZN3Sys7processEv(self);
	en_paso = false;
	if( paso_termina )
		paso_termina();
#ifdef COLA
	mas_eventos = MAX(mas_eventos, sim_events.event_count);
	perdidos += sim_events.lost_count;
#endif
}

void __real__ZN3Sys5yieldEv(Sys *);
void __wrap__ZN3Sys5yieldEv(Sys *self)
{
	sondeos += en_paso;
	if( en_manos )		// algo espera a que se suelte el botón, o es un cuadro que pregunta
	{
		esperas++;
		if( pendiente.vuelta && esperas == 2 )
		{
			soltar(pendiente.x, pendiente.y, pendiente.boton);
			pendiente.vuelta = 0;
		}
		else if( esperas % 40 == 39 )
			tecla(SDLK_ESCAPE);
		else if( esperas % 40 == 20 )
			tecla(SDLK_RETURN);
		if( esperas > 4000 )
		{
			fprintf(out, "MAL vuelta %d: el juego se quedó esperando\n", vuelta);
			fclose(out);
			_Exit(3);
		}
	}
	else if( !en_paso && ++afuera > 20 )		// "toque para seguir" y "¿quiere quedarse?"
	{
		mouse.left_press = afuera/3 & 1;
		if( afuera % 50 == 25 )
			tecla(SDLK_RETURN);
		if( afuera > 4000 )
			_Exit(4);
	}
	__real__ZN3Sys5yieldEv(self);
}

void __real__ZN4Info4dispEi(Info *, int);
void __wrap__ZN4Info4dispEi(Info *self, int k)
{
	dibujos += en_paso;
	__real__ZN4Info4dispEi(self, k);
}

// ------------------------------------------------------------------ los sonidos

void __real__ZN5SERes5init1Ev(SERes *);
void __wrap__ZN5SERes5init1Ev(SERes *self)
{
	__real__ZN5SERes5init1Ev(self);
	self->seed = 1;		// la original sale de la hora
}

void __real__ZN5SERes5soundEssscsPKccs(SERes *, short, short, short, char, short, const char *, char, short);
void __wrap__ZN5SERes5soundEssscsPKccs(SERes *self, short x, short y, short c, char t, short id, const char *que, char ot, short oid)
{
	if( out )
		fprintf(out, "S %d cerca %d,%d %d %c%d %s %d:%d\n", vuelta, x, y, c, t, id, que, ot, oid);
	__real__ZN5SERes5soundEssscsPKccs(self, x, y, c, t, id, que, ot, oid);
}

void __real__ZN5SERes9far_soundEssscsPKccs(SERes *, short, short, short, char, short, const char *, char, short);
void __wrap__ZN5SERes9far_soundEssscsPKccs(SERes *self, short x, short y, short c, char t, short id, const char *que, char ot, short oid)
{
	if( out )
		fprintf(out, "S %d lejos %d,%d %d %c%d %s %d:%d\n", vuelta, x, y, c, t, id, que, ot, oid);
	__real__ZN5SERes9far_soundEssscsPKccs(self, x, y, c, t, id, que, ot, oid);
}

int __real__ZN6SECtrl15immediate_soundEPKc9RelVolume(SECtrl *, const char *, RelVolume);
int __wrap__ZN6SECtrl15immediate_soundEPKc9RelVolume(SECtrl *self, const char *que, RelVolume v)
{
	if( out )
		fprintf(out, "S %d ya %s\n", vuelta, que);
	return __real__ZN6SECtrl15immediate_soundEPKc9RelVolume(self, que, v);
}

void __real__ZN6SECtrl7requestEi9RelVolume(SECtrl *, int, RelVolume);
void __wrap__ZN6SECtrl7requestEi9RelVolume(SECtrl *self, int cual, RelVolume v)
{
	if( out )
		fprintf(out, "S %d suena %d vol=%ld pan=%ld\n", vuelta, cual, v.rel_vol, v.ds_pan);
	__real__ZN6SECtrl7requestEi9RelVolume(self, cual, v);
}

void __real__ZN6SECtrl7requestEPc9RelVolume(SECtrl *, char *, RelVolume);
void __wrap__ZN6SECtrl7requestEPc9RelVolume(SECtrl *self, char *cual, RelVolume v)
{
	if( out )
		fprintf(out, "S %d ambiente %s vol=%ld pan=%ld\n", vuelta, cual, v.rel_vol, v.ds_pan);
	__real__ZN6SECtrl7requestEPc9RelVolume(self, cual, v);
}

}	// extern "C"
