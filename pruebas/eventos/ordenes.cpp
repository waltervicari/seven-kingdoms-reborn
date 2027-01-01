// Lo que manda la mano de sonda.cpp en el juego 2D, anotado como una grabación del puente de Godot (7k-moderno,
// GPL-2.0-or-later). "./sk probar puente" la repite por el puente: las dos partidas tienen que ser la misma.
//
// Se enlaza junto con sonda.cpp, envolviendo cada función de reglas a la que llaman los paneles. Escribe en ORDENES un
// renglón por orden, con el cuadro y el azar de justo antes, como ordenes_grabacion() (frente3d/puente/sim/ordenes.cpp).
// Lo que el 2D cambia sin llamar a ninguna función (el modo agresivo, la defensa del fuerte...) sale de comparar antes y
// después de cada vuelta.
//
// Con CLICS=1, el clic derecho se anota como tal, sin decir en qué orden se convirtió.
//
// Además tapa, mientras se saca la suma del estado, lo que es del 2D y se guarda con la partida: qué está elegido y
// el diálogo abierto. Y no deja hacer lo que el puente no acepta y en el 2D casi no hace nada: mandar a construir donde no
// se puede, o sacar al jefe de un fuerte que no tiene.
#include <ALL.h>
#include <AutoTest.h>
#include <OB_PROJ.h>
#include <OCONFIG.h>
#include <OF_BASE.h>
#include <OF_CAMP.h>
#include <OF_FACT.h>
#include <OF_HARB.h>
#include <OF_INN.h>
#include <OF_MARK.h>
#include <OF_RESE.h>
#include <OF_WAR.h>
#include <OFIRM.h>
#include <OFIRMRES.h>
#include <OGAME.h>
#include <OMISC.h>
#include <OMOUSE.h>
#include <ONATION.h>
#include <OPOWER.h>
#include <OSITE.h>
#include <OSPY.h>
#include <OSYS.h>
#include <OTALKRES.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OUNITRES.h>
#include <OU_CARA.h>
#include <OU_GOD.h>
#include <OU_MARI.h>
#include <OWORLD.h>
#include <SDL.h>
#include <map>
#include <set>
#include <stdarg.h>
#include <string>
#include <sys/mman.h>
#include <unistd.h>
#include <vector>

static FILE    *salida;
static bool     en_manos;			// adentro de Sys::detect()
extern bool     en_paso;			// adentro de Sys::process(), en sonda.cpp
static int      hondura;			// cuántas de las envueltas hay abiertas: sólo cuenta la de afuera
static int      anotadas;			// en esta vuelta
static bool     para_todos;		// el botón derecho del impuesto automático: ya se anotó para todos los pueblos
static uint32_t azar_antes;

static bool     en_clic;			// adentro de Power::detect_action, con CLICS: se anota el clic y no lo que salió de él

static void anotar(uint32_t azar, const char *formato, ...)
{
	anotadas++;
	if( en_clic )
		return;
	va_list args;
	va_start(args, formato);
	fprintf(salida, "%u %08x ", sys.frame_count-1, azar);
	vfprintf(salida, formato, args);
	va_end(args);
	fputc('\n', salida);
	fflush(salida);
}

#define ANOTAR(...) anotar(misc.get_random_seed(), __VA_ARGS__)

static std::string lista(const short *unidades, int cuantas)
{
	std::string s = " :";
	std::vector<short> v;
	if( !unidades )		// las marcadas en pantalla, como UnitArray::assign
	{
		for( int i = unit_array.size(); i > 0; i-- )
			if( !unit_array.is_deleted(i) && unit_array[i]->is_visible() && unit_array[i]->selected_flag && unit_array[i]->is_own() )
				v.push_back(i);
	}
	else
		v.assign(unidades, unidades+cuantas);
	for( short u : v )
		s += " " + std::to_string(u);
	return s;
}

struct Nivel
{
	bool primera;
	Nivel() { primera = en_manos && !hondura++; if( !en_manos ) hondura++; }
	~Nivel() { hondura--; }
};

// ORDEN(devuelve, símbolo, (parámetros), (argumentos), qué anotar)
#define ORDEN(Ret, simbolo, params, args, ...) \
	extern "C" Ret __real_##simbolo params; \
	extern "C" Ret __wrap_##simbolo params { Nivel nivel; if( nivel.primera && salida ) { __VA_ARGS__; } return __real_##simbolo args; }

// ------------------------------------------------------------------ unidades

static std::map<int, int> forzadas;		// force_move_flag antes de la vuelta

static const char *mover_o_marchar(short *u, int n)
{
	for( int i = 0; i < n; i++ )
		if( unit_array[u[i]]->force_move_flag && !forzadas[u[i]] )
			return "marchar";
	return "mover";
}

ORDEN(void, _ZN9UnitArray7move_toEiiiPsic, (UnitArray *yo, int x, int y, int d, short *u, int n, char r), (yo, x, y, d, u, n, r),
	ANOTAR("%s %d %d%s", mover_o_marchar(u, n), x, y, lista(u, n).c_str()))
ORDEN(void, _ZN9UnitArray13add_way_pointEiiPsic, (UnitArray *yo, int x, int y, short *u, int n, char r), (yo, x, y, u, n, r),
	if( n ) ANOTAR("punto_de_paso %d %d%s", x, y, lista(u, n).c_str()))
ORDEN(void, _ZN9UnitArray4stopEPsic, (UnitArray *yo, short *u, int n, char r), (yo, u, n, r), ANOTAR("parar%s", lista(u, n).c_str()))
ORDEN(void, _ZN9UnitArray11return_campEiPsi, (UnitArray *yo, int r, short *u, int n), (yo, r, u, n),
	ANOTAR("volver_al_fuerte%s", lista(u, n).c_str()))
ORDEN(void, _ZN9UnitArray14assign_to_campEiicPsi, (UnitArray *yo, int x, int y, char r, short *u, int n), (yo, x, y, r, u, n),
	ANOTAR("entrar_a_edificio %d%s", world.get_loc(x, y)->firm_recno(), lista(u, n).c_str()))
ORDEN(void, _ZN9UnitArray14assign_to_shipEiiiPsici, (UnitArray *yo, int x, int y, int d, short *u, int n, char r, int b), (yo, x, y, d, u, n, r, b),
	ANOTAR("subir_a_barco %d%s", b, lista(u, n).c_str()))
ORDEN(void, _ZN9UnitArray6assignEiiicPsi, (UnitArray *yo, int x, int y, int d, char r, short *u, int n), (yo, x, y, d, r, u, n),
	Location *l = world.get_loc(x, y);
	if( l->is_firm() )
		ANOTAR("entrar_a_edificio %d%s", l->firm_recno(), lista(u, n).c_str());
	else
		ANOTAR("entrar_a_pueblo %d%s", l->town_recno(), lista(u, n).c_str()))
ORDEN(void, _ZN9UnitArray6attackEiiiPsici, (UnitArray *yo, int x, int y, int d, short *u, int n, char r, int b), (yo, x, y, d, u, n, r, b),
	Location *l = world.get_loc(x, y);
	if( b )
		ANOTAR("atacar_unidad %d%s", b, lista(u, n).c_str());
	else if( l->is_firm() )
		ANOTAR("atacar_edificio %d%s", l->firm_recno(), lista(u, n).c_str());
	else
		ANOTAR("atacar_pueblo %d%s", l->town_recno(), lista(u, n).c_str()))
static bool explorado(int x, int y, int ancho, int alto)		// el puente no dice qué hay en lo que falta explorar
{
	for( int i = 0; i < ancho*alto; i++ )
		if( !world.get_loc(x+i%ancho, y+i/ancho)->explored() )
			return false;
	return true;
}

ORDEN(void, _ZN9UnitArray6settleEiiicPsi, (UnitArray *yo, int x, int y, int d, char r, short *u, int n), (yo, x, y, d, r, u, n),
	Unit *jefe = unit_array[u ? u[0] : unit_array.selected_recno];
	if( !world.can_build_town(x, y, jefe->sprite_recno) || !explorado(x, y, STD_TOWN_LOC_WIDTH, STD_TOWN_LOC_HEIGHT) || jefe->region_id() != world.get_loc(x, y)->region_id ) return;
	ANOTAR("asentar %d %d%s", x, y, lista(u, n).c_str()))
ORDEN(void, _ZN4Unit10build_firmEiiic, (Unit *yo, int x, int y, int t, char r), (yo, x, y, t, r),
	if( x+firm_res[t]->loc_width > MAX_WORLD_X_LOC || y+firm_res[t]->loc_height > MAX_WORLD_Y_LOC || !world.can_build_firm(x, y, t, yo->sprite_recno)
		|| !explorado(x, y, firm_res[t]->loc_width, firm_res[t]->loc_height)
		|| yo->region_id() != world.get_loc(x+1, y+1)->region_id || nation_array[yo->nation_recno]->cash < firm_res[t]->setup_cost ) return;
	ANOTAR("construir %d %d %d %d", yo->sprite_recno, t, x, y))
ORDEN(void, _ZN4Unit6rewardEi, (Unit *yo, int r), (yo, r), ANOTAR("premiar : %d", yo->sprite_recno))
ORDEN(void, _ZN4Unit6resignEi, (Unit *yo, int r), (yo, r), ANOTAR("desbandar : %d", yo->sprite_recno))
ORDEN(void, _ZN4Unit8set_rankEi, (Unit *yo, int k), (yo, k), ANOTAR("%s %d", k == RANK_GENERAL ? "ascender" : "degradar", yo->sprite_recno))
ORDEN(void, _ZN4Unit17spy_change_nationEici, (Unit *yo, int k, char r, int g), (yo, k, r, g), ANOTAR("disfrazar %d : %d", k, yo->sprite_recno))
ORDEN(void, _ZN4Unit13go_cast_powerEiicc, (Unit *yo, int x, int y, char c, char r), (yo, x, y, c, r), ANOTAR("poder_divino %d %d %d %d", yo->sprite_recno, c, x, y))
ORDEN(void, _ZN10NationBase12succeed_kingEi, (NationBase *yo, int u), (yo, u), ANOTAR("coronar %d", u))

// ------------------------------------------------------------------ el clic derecho

// Con CLICS se anota entero, como "mandar": quiénes, dónde y qué había debajo. Qué orden es, lo decide cada lado
extern "C" int __real__ZN5Power13detect_actionEv(Power *);
extern "C" int __wrap__ZN5Power13detect_actionEv(Power *yo)
{
	if( !getenv("CLICS") || !mouse.has_mouse_event || mouse.mouse_event_type != RIGHT_BUTTON || (mouse.event_skey_state & (ALT_KEY_MASK | SHIFT_KEY_MASK))
		 || mouse.click_count(RIGHT_BUTTON) > 1 )
		return __real__ZN5Power13detect_actionEv(yo);

	uint32_t azar = misc.get_random_seed();
	std::string quienes = lista(NULL, 0);
	int mx = mouse.click_x(RIGHT_BUTTON), my = mouse.click_y(RIGHT_BUTTON);
	int x = world.zoom_matrix->top_x_loc + (mx-ZOOM_X1)/ZOOM_LOC_WIDTH, y = world.zoom_matrix->top_y_loc + (my-ZOOM_Y1)/ZOOM_LOC_HEIGHT;
	Location *l = yo->test_detect(mouse.cur_x, mouse.cur_y);
	int clase = 0, recno = 0;
	if( l && l->has_any_unit() )
	{
		clase = 'u';
		recno = l->unit_recno(l->has_any_unit());
		if( unit_array[recno]->hit_points <= 0 )		// se está muriendo: el 2D no hace nada
			return 0;
	}
	else if( l && l->is_firm() )
		clase = 'e', recno = l->firm_recno();
	else if( l && l->is_town() )
		clase = 'p', recno = l->town_recno();
	int antes = anotadas;
	en_clic = true;
	int res = __real__ZN5Power13detect_actionEv(yo);
	en_clic = false;
	if( anotadas > antes )
		anotar(azar, "mandar %d %d %d %d%s", x, y, clase, recno, quienes.c_str());
	return res;
}

// ------------------------------------------------------------------ espías

ORDEN(void, _ZN3Spy17drop_spy_identityEv, (Spy *yo), (yo), ANOTAR("dejar_de_espiar : %d", yo->spy_place_para))
ORDEN(int, _ZN3Spy17mobilize_town_spyEi, (Spy *yo, int d), (yo, d), ANOTAR("sacar_espia %d", yo->spy_recno))
ORDEN(int, _ZN3Spy17mobilize_firm_spyEv, (Spy *yo), (yo), ANOTAR("sacar_espia %d", yo->spy_recno))
ORDEN(void, _ZN3Spy20set_next_action_modeEv, (Spy *yo), (yo), ANOTAR("cambiar_mision %d", yo->spy_recno))
ORDEN(int, _ZN3Spy12capture_firmEv, (Spy *yo), (yo), ANOTAR("tomar_con_espia %d", yo->spy_recno))
ORDEN(void, _ZN3Spy6rewardEi, (Spy *yo, int r), (yo, r), ANOTAR("premiar_espia %d", yo->spy_recno))
ORDEN(int, _ZN3Spy11assassinateEii, (Spy *yo, int u, int r), (yo, u, r), ANOTAR("asesinar %d", yo->spy_recno))
ORDEN(void, _ZN3Spy11set_exposedEi, (Spy *yo, int r), (yo, r), ANOTAR("delatar %d", yo->spy_recno))
ORDEN(int, _ZN4Firm9spy_bribeEiss, (Firm *yo, int m, short e, short t), (yo, m, e, t), ANOTAR("sobornar %d %d %d %d", yo->firm_recno, e, t, m))

// ------------------------------------------------------------------ edificios

#define DE_EDIFICIO(Ret, simbolo, nombre) ORDEN(Ret, simbolo, (Firm *yo, char r), (yo, r), ANOTAR(nombre " %d", yo->firm_recno))
DE_EDIFICIO(void, _ZN4Firm9sell_firmEc, "vender")
DE_EDIFICIO(void, _ZN4Firm13destruct_firmEc, "demoler")
DE_EDIFICIO(void, _ZN4Firm19cancel_constructionEc, "cancelar_obra")
DE_EDIFICIO(void, _ZN4Firm22send_idle_builder_hereEc, "pedir_reparacion")
DE_EDIFICIO(void, _ZN4Firm20mobilize_all_workersEc, "sacar_trabajadores")
DE_EDIFICIO(short, _ZN10FirmMarket12hire_caravanEc, "contratar_caravana")
ORDEN(int, _ZN4Firm11set_builderEs, (Firm *yo, short u), (yo, u), ANOTAR("sacar_constructor %d", yo->firm_recno))
ORDEN(void, _ZN4Firm6rewardEii, (Firm *yo, int t, int r), (yo, t, r), ANOTAR("premiar_en_edificio %d %d", yo->firm_recno, t))
ORDEN(void, _ZN4Firm20set_worker_home_townEici, (Firm *yo, int p, char r, int t), (yo, p, r, t), ANOTAR("mudar_trabajador %d %d %d", yo->firm_recno, t, p))
ORDEN(int, _ZN4Firm16pull_town_peopleEicii, (Firm *yo, int p, char r, int raza, int f), (yo, p, r, raza, f), ANOTAR("traer_gente %d %d %d", yo->firm_recno, p, raza))
ORDEN(void, _ZN4Firm16toggle_firm_linkEiici, (Firm *yo, int l, int v, char r, int b), (yo, l, v, r, b), ANOTAR("enlazar_edificios %d %d %d", yo->firm_recno, yo->linked_firm_array[l-1], v))
ORDEN(void, _ZN4Firm16toggle_town_linkEiici, (Firm *yo, int l, int v, char r, int b), (yo, l, v, r, b), ANOTAR("enlazar_edificio %d %d %d", yo->firm_recno, yo->linked_town_array[l-1], v))
ORDEN(void, _ZN4Firm12capture_firmEi, (Firm *yo, int k), (yo, k), ANOTAR("tomar_edificio %d", yo->firm_recno))
ORDEN(void, _ZN8FirmCamp6patrolEv, (FirmCamp *yo), (yo), ANOTAR("patrullar %d", yo->firm_recno))
ORDEN(void, _ZN8FirmBase10invoke_godEv, (FirmBase *yo), (yo), ANOTAR("invocar_dios %d", yo->firm_recno))
ORDEN(int, _ZN7FirmInn4hireEs, (FirmInn *yo, short c), (yo, c), ANOTAR("contratar %d %d", yo->firm_recno, c))
ORDEN(void, _ZN10FirmMarket18clear_market_goodsEi, (FirmMarket *yo, int c), (yo, c), ANOTAR("tirar_mercaderia %d %d", yo->firm_recno, c))
ORDEN(void, _ZN10FirmMarket14switch_restockEv, (FirmMarket *yo), (yo), ANOTAR("cambiar_reposicion %d", yo->firm_recno))
static std::vector<int> investigan;		// en esta vuelta: set_all_research() llama a todas, también a las que están en obra
static int              tecnica;
ORDEN(void, _ZN12FirmResearch14start_researchEic, (FirmResearch *yo, int t, char r), (yo, t, r), investigan.push_back(yo->firm_recno); tecnica = t; anotadas++)
#define DE_FABRICA(Clase, largo) \
	ORDEN(void, _ZN##largo##Clase##9add_queueEii, (Clase *yo, int t, int n), (yo, t, n), ANOTAR("fabricar %d %d %d", yo->firm_recno, t, n)) \
	ORDEN(void, _ZN##largo##Clase##12remove_queueEii, (Clase *yo, int t, int n), (yo, t, n), ANOTAR("quitar_de_la_cola %d %d %d", yo->firm_recno, t, n)) \
	ORDEN(void, _ZN##largo##Clase##17cancel_build_unitEv, (Clase *yo), (yo), ANOTAR("cancelar_fabricacion %d", yo->firm_recno))
DE_FABRICA(FirmWar, 7)
DE_FABRICA(FirmHarbor, 10)
ORDEN(void, _ZN10FirmHarbor9sail_shipEic, (FirmHarbor *yo, int u, char r), (yo, u, r), ANOTAR("zarpar %d %d", yo->firm_recno, u))

extern "C" void __real__ZN11FirmFactory17change_productionEv(FirmFactory *);
extern "C" void __wrap__ZN11FirmFactory17change_productionEv(FirmFactory *yo)
{
	__real__ZN11FirmFactory17change_productionEv(yo);
	ANOTAR("producir %d %d", yo->firm_recno, yo->product_raw_id);
}
ORDEN(void, _ZN11FirmFactory16set_auto_productEi, (FirmFactory *yo, int si), (yo, si), ANOTAR("producir_sola %d %d", yo->firm_recno, si))

// Sacar al jefe o a un trabajador son virtuales: el panel los llama por la tabla de la clase, y el enlazador no los ve.
// Se cambian ahí, la primera vez que se ve un edificio de cada clase.
extern "C" void _ZN8FirmCamp15assign_overseerEi(Firm *, int);
extern "C" void _ZN8FirmBase15assign_overseerEi(Firm *, int);
extern "C" int  _ZN8FirmCamp15mobilize_workerEic(Firm *, int, char);
extern "C" int  _ZN4Firm15mobilize_workerEic(Firm *, int, char);

template <void (*Original)(Firm *, int)> static void sacar_jefe(Firm *yo, int nuevo)
{
	Nivel nivel;
	if( nivel.primera && !nuevo && !yo->overseer_recno )
		return;		// el clic en el retrato vacío: el 2D recalcula la influencia del fuerte y nada más. En red, ni eso
	if( nivel.primera && !nuevo )
		ANOTAR("sacar_jefe %d", yo->firm_recno);
	Original(yo, nuevo);
}

template <int (*Original)(Firm *, int, char)> static int sacar_trabajador(Firm *yo, int cual, char r)
{
	Nivel nivel;
	if( nivel.primera )
		ANOTAR("sacar_trabajador %d %d", yo->firm_recno, cual);
	return Original(yo, cual, r);
}

static void cambiar_tabla(Firm *f)
{
	const struct { void *antes, *ahora; } cambios[] = {		// en la pila: una constante podría caer al lado de las tablas
		{ (void *) _ZN8FirmCamp15assign_overseerEi, (void *) sacar_jefe<_ZN8FirmCamp15assign_overseerEi> },
		{ (void *) _ZN8FirmBase15assign_overseerEi, (void *) sacar_jefe<_ZN8FirmBase15assign_overseerEi> },
		{ (void *) _ZN8FirmCamp15mobilize_workerEic, (void *) sacar_trabajador<_ZN8FirmCamp15mobilize_workerEic> },
		{ (void *) _ZN4Firm15mobilize_workerEic, (void *) sacar_trabajador<_ZN4Firm15mobilize_workerEic> },
	};
	static std::set<void **> hechas;
	void **tabla = *(void ***) f;
	if( !hechas.insert(tabla).second )
		return;
	long pagina = sysconf(_SC_PAGESIZE);
	char *desde = (char *) ((long) tabla / pagina * pagina);
	mprotect(desde, 2*pagina, PROT_READ | PROT_WRITE);
	for( int i = 0; i < 45; i++ )
		for( const auto &c : cambios )
			if( tabla[i] == c.antes )
				tabla[i] = c.ahora;
}

// ------------------------------------------------------------------ pueblos

ORDEN(int, _ZN4Town7recruitEiic, (Town *yo, int o, int raza, char r), (yo, o, raza, r), ANOTAR("reclutar %d %d", yo->town_recno, raza))
ORDEN(void, _ZN4Town9add_queueEcci, (Town *yo, char o, char raza, int n), (yo, o, raza, n), ANOTAR("entrenar %d %d %d %d", yo->town_recno, o, raza, n))
ORDEN(void, _ZN4Town12remove_queueEci, (Town *yo, char o, int n), (yo, o, n), ANOTAR("quitar_entrenamiento %d %d %d", yo->town_recno, o, n))
ORDEN(void, _ZN4Town17cancel_train_unitEv, (Town *yo), (yo), ANOTAR("cancelar_entrenamiento %d", yo->town_recno))
ORDEN(int, _ZN4Town10migrate_toEicii, (Town *yo, int a, char r, int raza, int n), (yo, a, r, raza, n), ANOTAR("migrar %d %d %d %d", yo->town_recno, a, raza, n))
ORDEN(void, _ZN4Town11collect_taxEc, (Town *yo, char r), (yo, r), ANOTAR("cobrar_impuesto %d", yo->town_recno))
ORDEN(void, _ZN4Town6rewardEc, (Town *yo, char r), (yo, r), ANOTAR("subvencionar %d", yo->town_recno))
ORDEN(int, _ZN4Town21grant_to_non_own_townEii, (Town *yo, int k, int r), (yo, k, r), ANOTAR("subvencionar %d", yo->town_recno))
ORDEN(void, _ZN4Town16toggle_firm_linkEiici, (Town *yo, int l, int v, char r, int b), (yo, l, v, r, b), ANOTAR("enlazar_pueblo %d %d %d", yo->town_recno, yo->linked_firm_array[l-1], v))
ORDEN(void, _ZN4Town28set_auto_collect_tax_loyaltyEi, (Town *yo, int l), (yo, l), if( !para_todos ) ANOTAR("impuesto_automatico %d %d", yo->town_recno, l))
ORDEN(void, _ZN4Town22set_auto_grant_loyaltyEi, (Town *yo, int l), (yo, l), if( !para_todos ) ANOTAR("subvencion_automatica %d %d", yo->town_recno, l))
ORDEN(void, _ZN10NationBase28set_auto_collect_tax_loyaltyEi, (NationBase *yo, int l), (yo, l), ANOTAR("impuesto_automatico 0 %d", l); para_todos = true)
ORDEN(void, _ZN10NationBase22set_auto_grant_loyaltyEi, (NationBase *yo, int l), (yo, l), ANOTAR("subvencion_automatica 0 %d", l); para_todos = true)

// ------------------------------------------------------------------ caravanas, barcos y reinos

#define DE_COMERCIO(Clase, largo) \
	ORDEN(void, _ZN##largo##Clase##8set_stopEiiic, (Clase *yo, int c, int x, int y, char r), (yo, c, x, y, r), ANOTAR("parada %d %d %d", yo->sprite_recno, c, world.get_loc(x, y)->firm_recno())) \
	ORDEN(void, _ZN##largo##Clase##8del_stopEic, (Clase *yo, int c, char r), (yo, c, r), ANOTAR("quitar_parada %d %d", yo->sprite_recno, c)) \
	ORDEN(void, _ZN##largo##Clase##16set_stop_pick_upEiii, (Clase *yo, int c, int b, int r), (yo, c, b, r), \
		if( !firm_array.is_deleted(yo->stop_array[c-1].firm_recno) ) ANOTAR("cargar_en_parada %d %d %d", yo->sprite_recno, c, b)) \
	ORDEN(void, _ZN##largo##Clase##10copy_routeEsi, (Clase *yo, short u, int r), (yo, u, r), ANOTAR("copiar_ruta %d %d", yo->sprite_recno, u))
DE_COMERCIO(UnitCaravan, 11)
DE_COMERCIO(UnitMarine, 10)
ORDEN(void, _ZN10UnitMarine11unload_unitEic, (UnitMarine *yo, int c, char r), (yo, c, r), ANOTAR("desembarcar_a_uno %d %d", yo->sprite_recno, c))
ORDEN(void, _ZN10UnitMarine16unload_all_unitsEc, (UnitMarine *yo, char r), (yo, r), ANOTAR("desembarcar %d", yo->sprite_recno))

ORDEN(void, _ZN7TalkRes13send_talk_msgEP7TalkMsgc, (TalkRes *yo, TalkMsg *m, char r), (yo, m, r),
	if( m->talk_id == TALK_SURRENDER )
		ANOTAR("rendirse %d", m->to_nation_recno);
	else
		ANOTAR("proponer %d %d %d %d", m->to_nation_recno, m->talk_id, m->talk_para1, m->talk_para2))
ORDEN(void, _ZN7TalkRes14reply_talk_msgEicc, (TalkRes *yo, int m, char c, char r), (yo, m, c, r), ANOTAR("contestar %d %d", m, c == REPLY_ACCEPT))
ORDEN(void, _ZN10NationBase26set_relation_should_attackEscc, (NationBase *yo, short k, char v, char r), (yo, k, v, r), ANOTAR("atacable %d %d", k, v))
ORDEN(void, _ZN4Game8game_endEiiii, (Game *yo, int g, int d, int s, int r), (yo, g, d, s, r), if( r ) ANOTAR("retirarse"))

// ------------------------------------------------------------------ lo que cambia sin llamar a nadie

struct DeUnidad { char agresiva, avisa, automatico; };
static std::map<int, DeUnidad> unidades;
static std::map<int, char>     defensas;		// de los fuertes

static DeUnidad ver(Unit *u)
{
	return { u->aggressive_mode, char(u->is_own_spy() ? spy_array[u->spy_recno]->notify_cloaked_nation_flag : 0),
				char(unit_res[u->unit_id]->unit_class == UNIT_CLASS_SHIP ? ((UnitMarine *) u)->auto_mode : 0) };
}

static void guardar_panel();
extern "C" void paso_termina();

extern "C" void mano_empieza()
{
	if( !salida )
	{
		salida = fopen(getenv("ORDENES"), "w");
		fprintf(salida, "7ksim ordenes 1\n%s\n", getenv("PARTIDA"));
		fflush(salida);
		guardar_panel();
		paso_termina();
	}
	anotadas = 0;
	para_todos = false;
	azar_antes = misc.get_random_seed();
	unidades.clear();
	defensas.clear();
	forzadas.clear();
	for( int i = 1; i <= unit_array.size(); i++ )
		if( !unit_array.is_deleted(i) && unit_array[i]->is_own() )
		{
			unidades[i] = ver(unit_array[i]);
			forzadas[i] = unit_array[i]->force_move_flag;
		}
	for( int i = 1; i <= firm_array.size(); i++ )
		if( !firm_array.is_deleted(i) && firm_array[i]->own_firm() )
		{
			cambiar_tabla(firm_array[i]);
			if( firm_array[i]->firm_id == FIRM_CAMP )
				defensas[i] = ((FirmCamp *) firm_array[i])->defense_flag;
		}
	en_manos = true;
}

extern "C" void mano_termina()
{
	en_manos = false;
	int torres = 0;
	for( int i = 1; i <= firm_array.size(); i++ )
		torres += !firm_array.is_deleted(i) && firm_array[i]->own_firm() && firm_array[i]->firm_id == FIRM_RESEARCH;
	if( investigan.size() > 1 && int(investigan.size()) == torres )
		anotar(azar_antes, "investigar_en_todas %d", tecnica);
	else
		for( int f : investigan )
			anotar(azar_antes, "investigar %d %d", f, tecnica);
	investigan.clear();
	if( anotadas )
		return;
	for( const auto &e : unidades )
	{
		if( unit_array.is_deleted(e.first) )
			continue;
		DeUnidad ahora = ver(unit_array[e.first]);
		if( ahora.agresiva != e.second.agresiva )
			anotar(azar_antes, "agresivas %d : %d", ahora.agresiva, e.first);
		if( ahora.avisa != e.second.avisa )
			anotar(azar_antes, "avisar_desercion %d : %d", ahora.avisa, e.first);
		// el botón queda vivo aunque se elija un barco que no lo tiene: el 2D se lo cambia igual, y el puente no lo acepta
		UnitInfo *info = unit_res[unit_array[e.first]->unit_id];
		if( ahora.automatico != e.second.automatico && !(info->carry_unit_capacity && info->carry_goods_capacity) )
			((UnitMarine *) unit_array[e.first])->auto_mode = e.second.automatico;
		else if( ahora.automatico != e.second.automatico )
			anotar(azar_antes, "comercio_automatico %d %d", e.first, ahora.automatico);
	}
	for( const auto &e : defensas )
		if( !firm_array.is_deleted(e.first) && ((FirmCamp *) firm_array[e.first])->defense_flag != e.second )
			anotar(azar_antes, "defender %d %d", e.first, !e.second);
}

// ------------------------------------------------------------------ lo que es del 2D y se guarda con la partida

// Arma el nombre adentro del reino, que se guarda. Acá se lo saca a los reportes, que lo llaman para mostrarlo; a las
// reglas, no
extern "C" char *__real__ZN10NationBase11nation_nameEv(NationBase *);
extern "C" char *__wrap__ZN10NationBase11nation_nameEv(NationBase *yo)
{
	static char nombres[MAX_NATION*2][NationBase::NATION_NAME_LEN+1];		// varios a la vez, en los diálogos
	static int turno;
	if( en_paso || (en_manos && hondura) )
		return __real__ZN10NationBase11nation_nameEv(yo);
	std::string antes(yo->nation_name_str, sizeof(yo->nation_name_str));
	char *nombre = nombres[turno++ % (MAX_NATION*2)];
	strcpy(nombre, __real__ZN10NationBase11nation_nameEv(yo));
	memcpy(yo->nation_name_str, antes.data(), antes.size());
	return nombre;
}

// El panel de la sede olvida al dios que murió recién cuando se lo mira
extern "C" int __real__ZN8FirmBase10can_invokeEv(FirmBase *);
extern "C" int __wrap__ZN8FirmBase10can_invokeEv(FirmBase *yo)
{
	short dios = yo->god_unit_recno;
	int res = __real__ZN8FirmBase10can_invokeEv(yo);
	if( !en_paso )
		yo->god_unit_recno = dios;
	return res;
}

// Dibujar un proyectil deja cosas anotadas en él, que se guardan
extern "C" void __real__ZN10Projectile4drawEv(Projectile *);
extern "C" void __wrap__ZN10Projectile4drawEv(Projectile *yo)
{
	std::string antes((char *) &yo->act_bullet, sizeof(yo->act_bullet)), sombra((char *) &yo->bullet_shadow, sizeof(yo->bullet_shadow));
	__real__ZN10Projectile4drawEv(yo);
	memcpy((void *) &yo->act_bullet, antes.data(), antes.size());
	memcpy((void *) &yo->bullet_shadow, sombra.data(), sombra.size());
}

// La espuma de los barcos avanza cuando se los dibuja: se guarda cómo estaba al nacer
static std::map<int, std::string> espumas;

static std::string espuma(int recno) { return std::string((char *) &((UnitMarine *) unit_array[recno])->splash, sizeof(Sprite)); }
static void poner_espuma(int recno, const std::string &e) { memcpy((void *) &((UnitMarine *) unit_array[recno])->splash, e.data(), e.size()); }

extern "C" void paso_termina()		// todavía no se dibujó lo que nació en este paso
{
	for( int i = 1; i <= unit_array.size(); i++ )
		if( unit_array.is_truly_deleted(i) || unit_res[unit_array[i]->unit_id]->unit_class != UNIT_CLASS_SHIP )
			espumas.erase(i);
		else if( !espumas.count(i) )
			espumas[i] = espuma(i);
}

// Los menús del panel de edificios. El resultado del último soborno lo dejan las reglas y lo borra el panel
struct Panel
{
	int menu, espia, soborno, asesinato;
	void leer() { menu = Firm::firm_menu_mode; espia = Firm::action_spy_recno; soborno = Firm::bribe_result; asesinato = Firm::assassinate_result; }
	void poner() { Firm::firm_menu_mode = menu; Firm::action_spy_recno = espia; Firm::bribe_result = soborno; Firm::assassinate_result = asesinato; }
};
static Panel sin_nadie;		// como estaría si nadie tocara el panel
static void guardar_panel() { sin_nadie.leer(); }

extern "C" void __real__ZN8AutoTest11after_frameEv(AutoTest *);
extern "C" void __wrap__ZN8AutoTest11after_frameEv(AutoTest *yo)
{
	Panel tocado;
	tocado.leer();
	if( tocado.soborno != BRIBE_NONE )
		sin_nadie.soborno = tocado.soborno;
	sin_nadie.poner();

	int elegidos[4] = { unit_array.selected_recno, firm_array.selected_recno, town_array.selected_recno, site_array.selected_recno };
	int cuantos = unit_array.selected_count;
	std::map<int, char> marcadas, trabajador, menu;
	std::map<int, short> pasajero;
	std::map<int, std::string> mojadas;
	std::string dialogo((char *) &talk_res, sizeof(TalkRes)-sizeof(talk_res.talk_msg_array));

	for( int i = 1; i <= unit_array.size(); i++ )
		if( !unit_array.is_truly_deleted(i) )
		{
			Unit *u = unit_array[i];
			marcadas[i] = u->selected_flag;
			u->selected_flag = 0;
			if( unit_res[u->unit_id]->unit_class == UNIT_CLASS_SHIP )
			{
				UnitMarine *b = (UnitMarine *) u;
				menu[i] = b->menu_mode;
				pasajero[i] = b->selected_unit_id;
				mojadas[i] = espuma(i);
				poner_espuma(i, espumas[i]);
				b->menu_mode = unit_res[u->unit_id]->carry_goods_capacity && !unit_res[u->unit_id]->carry_unit_capacity ? SHIP_MENU_GOODS : SHIP_MENU_UNIT;
				b->selected_unit_id = 0;
			}
		}
	for( int i = 1; i <= firm_array.size(); i++ )
		if( !firm_array.is_deleted(i) )
		{
			trabajador[i] = firm_array[i]->selected_worker_id;
			firm_array[i]->selected_worker_id = 0;
		}
	unit_array.selected_recno = firm_array.selected_recno = town_array.selected_recno = site_array.selected_recno = 0;
	unit_array.selected_count = 0;
	int panel = Town::if_town_recno;
	Town::if_town_recno = 0;
	memset((void *) &talk_res, 0, dialogo.size());

	__real__ZN8AutoTest11after_frameEv(yo);

	tocado.poner();
	memcpy((void *) &talk_res, dialogo.data(), dialogo.size());
	unit_array.selected_recno = elegidos[0];
	firm_array.selected_recno = elegidos[1];
	town_array.selected_recno = elegidos[2];
	site_array.selected_recno = elegidos[3];
	unit_array.selected_count = cuantos;
	Town::if_town_recno = panel;
	for( const auto &e : marcadas )
		unit_array[e.first]->selected_flag = e.second;
	for( const auto &e : menu )
	{
		((UnitMarine *) unit_array[e.first])->menu_mode = e.second;
		((UnitMarine *) unit_array[e.first])->selected_unit_id = pasajero[e.first];
	}
	for( const auto &e : mojadas )
		poner_espuma(e.first, e.second);
	for( const auto &e : trabajador )
		firm_array[e.first]->selected_worker_id = e.second;
}
