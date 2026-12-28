// Anota todo lo que escribe el panel del 2D de cada unidad, edificio y pueblo de una partida guardada, y la barra de
// arriba (7k-moderno, GPL-2.0-or-later). Se enlaza con los .o ya compilados usando --wrap: no toca juego/. La usa
// "./sk probar puente" para comparar los números del puente con los del 2D.
//
//   SALIDA=ruta 7kaa-paneles -testload X.SAV -speed 0
//
// Con CASOS=ruta, en vez de eso, los reportes: un renglón "R cual modo elegido espía" por cada uno de ese archivo, que son los datos de
// SimApi::reporte (frente3d/puente/sim/sim.h), y todas las filas de cada lista, no sólo las que entran en la pantalla.
//
// Con TECLAS=1, las de ir a algo: desde cada cosa que se puede elegir, qué queda elegido y a dónde mira el mapa. "V clase recno tecla | clase recno x y",
// y los grupos: "G" y a cuál quedó cada unidad del jugador, después de armar varios, y qué elige llamar a uno. Y "E clase recno", sobre qué pueblos y
// edificios el mapa escribe "(Spy)". Y "T recno | recno recno...", lo que elige el clic derecho en cada unidad del jugador: su tropa. Y "C cual tipo color color", los colores de reino con los que se ve cada noticia, -1 si no hay.
//
// Un renglón por cosa, "O clase recno" (y "T recno cual" por cada trabajador elegido), y debajo cada texto como se escribió
// ("X texto"), cada barra de avance ("X #milésimos") y, por cada retrato de una persona, de qué etnia es ("X etnia Normando"): el 2D la dice con el dibujo.
#define private public		// Sys::detect_letter_key
#define protected public	// ZoomMatrix::disp_text
#include <OSYS.h>
#include <OTALKRES.h>
#include <OWORLDMT.h>
#undef protected
#undef private
#include <ALL.h>
#include <OMOUSE2.h>
#include <OCONFIG.h>
#include <OFIRMALL.h>
#include <OFONT.h>
#include <OGFILE.h>
#include <OHELP.h>
#include <OINFO.h>
#include <ONEWS.h>
#include <OMOUSE.h>
#include <ONATION.h>
#include <ORACERES.h>
#include <OPOWER.h>
#include <OSITE.h>
#include <OSPY.h>
#include <OSYS.h>
#include <OTOWN.h>
#include <OUNITALL.h>
#include <OVGA.h>
#include <OVGABUF.h>
#include <OVBROWSE.h>
#include <LocaleRes.h>
#include <TextCheck.h>
#include <gettext.h>
#include <stdlib.h>
#include <string>
#include <vector>

static FILE *out;
static bool  callado, listas_enteras;
static int   boton_x = -1;		// el botón del reporte de comercio que se "aprieta"

static void anotar(std::string s)
{
	for( char &c : s )
		if( c == '\n' )
			c = ' ';
	if( out && !callado )
		fprintf(out, "X %s\n", s.c_str());
}

static bool conocido(int reino)
{
	int quien = info.viewing_nation_recno;
	return !nation_array.is_deleted(reino) && (reino == quien || nation_array[quien]->get_relation(reino)->has_contact);
}

static void apretar_en_comercio(int x)
{
	boton_x = x;
	info.detect_trade();
	boton_x = -1;
}

static void reporte(int cual, int modo, int elegido, int espia)
{
	enum { BOTON_X = 8, BOTON_ANCHO = 90 };		// REPORT_BUTTON_* de OR_TRADE

	power.reset_selection();
	info.viewing_nation_recno = espia ? spy_array[espia]->spy_place_nation_recno() : nation_array.player_recno;
	int lugar = 0;
	for( int i = 1; cual != 4 && i <= (elegido ? elegido : info.viewing_nation_recno); i++ )
		lugar += conocido(i);
	info.browse_nation_recno = lugar;
	info.nation_report_mode = cual == 9 ? NATION_REPORT_TALK_LOG : NATION_REPORT_INFO;
	switch( cual )
	{
	case 1:
	case 9: info.disp_nation(INFO_REPAINT); break;
	case 2: info.disp_town(INFO_REPAINT); break;
	case 3: info.disp_economy(INFO_REPAINT); break;
	case 4:
		if( elegido > 0 )
			unit_array.selected_recno = elegido;
		if( elegido < 0 )
			firm_array.selected_recno = -elegido;
		callado = true;
		info.disp_trade(INFO_REPAINT);
		apretar_en_comercio(BOTON_X + modo%10 * BOTON_ANCHO);
		apretar_en_comercio(BOTON_X + 4*BOTON_ANCHO + 10 + modo/10 * BOTON_ANCHO);
		callado = false;
		info.disp_trade(INFO_REPAINT);
		unit_array.selected_recno = firm_array.selected_recno = 0;
		break;
	case 5: info.disp_military(INFO_REPAINT); break;
	case 6: info.disp_tech(INFO_REPAINT); break;
	case 7: info.disp_spy(INFO_REPAINT); break;
	case 8: info.disp_rank(INFO_REPAINT); break;
	}
}

static void elegir(int edificio, int pueblo, int unidad)
{
	power.reset_selection();
	firm_array.selected_recno = edificio;
	town_array.selected_recno = pueblo;
	unit_array.selected_recno = unidad;
	unit_array.selected_count = unidad ? 1 : 0;
	if( unidad )
		unit_array[unidad]->selected_flag = 1;
	if( edificio )
		firm_array[edificio]->sort_worker();
	info.disp();
}

static void teclear(SDL_Keycode tecla, int con = 0)
{
	mouse.unique_key_code = mouse.is_key(tecla, 0, (unsigned short) 0, K_UNIQUE_KEY);
	mouse.skey_state = con;
	sys.detect_letter_key(tecla, con);
	mouse.unique_key_code = mouse.skey_state = 0;
}

// Lo que ZoomMatrix::disp_text() escribe en el mapa: cada texto, con el lugar del medio
struct Escrito { std::string que; int x, y; };
static std::vector<Escrito> *en_el_mapa;
static std::string           por_escribir;

static void espias()
{
	std::vector<Escrito> hay;
	const int antes_x = World::view_top_x, antes_y = World::view_top_y;
	auto mirar = [&](char clase, int recno, int x, int y) {		// con eso en el medio de la pantalla
		World::view_top_x = x - ZOOM_WIDTH/2;
		World::view_top_y = y - ZOOM_HEIGHT/2;
		hay.clear();
		en_el_mapa = &hay;
		world.zoom_matrix->disp_text();
		en_el_mapa = NULL;
		for( const Escrito &e : hay )
			if( e.que == _("(Spy)") && abs(e.x - (ZOOM_X1 + ZOOM_WIDTH/2)) <= 1 && abs(e.y - (ZOOM_Y1 + ZOOM_HEIGHT/2)) <= 8 )
				fprintf(out, "E %c %d\n", clase, recno);
	};
	for( int i = 1; i <= town_array.size(); i++ )
		if( !town_array.is_deleted(i) )
			mirar('p', i, (town_array[i]->abs_x1 + town_array[i]->abs_x2) / 2, (town_array[i]->abs_y1 + town_array[i]->abs_y2) / 2);
	for( int i = 1; i <= firm_array.size(); i++ )
		if( !firm_array.is_deleted(i) )
			mirar('e', i, (firm_array[i]->abs_x1 + firm_array[i]->abs_x2) / 2, (firm_array[i]->abs_y1 + firm_array[i]->abs_y2) / 2);
	World::view_top_x = antes_x;
	World::view_top_y = antes_y;
}

// Lo que dibuja News::put(): el cuadrado de adelante y las marcas "@COL" del texto
static std::vector<int> *colores;
static const char *ultima;		// la marca más adelantada que ya se contó

static void colores_del_texto(const char *texto)		// de un párrafo llega cada renglón, y trae también los que siguen
{
	for( const char *p = texto; colores && p && (p = strstr(p, "@COL")); p += 4 )
		if( !ultima || p > ultima )
		{
			colores->push_back(p[4]-'0');
			ultima = p;
		}
}

static void colores_de_noticias()
{
	std::vector<int> hay;
	for( int i = news_array.size(); i > 0; i-- )
	{
		News *n = news_array[i];
		if( n->id == NEWS_DIPLOMACY && talk_res.is_talk_msg_deleted(n->short_para1) )
			continue;
		int alto;
		hay.clear();
		colores = &hay;
		ultima = NULL;
		n->put(ZOOM_Y2-60, 0, alto);
		colores = NULL;
		fprintf(out, "C %d %d %d %d\n", i, n->id, hay.size() > 0 ? hay[0] : -1, hay.size() > 1 ? hay[1] : -1);
	}
}

static void teclas()
{
	struct { int clase, recno; } elegido;
	auto cual = [&]() {
		elegido = unit_array.selected_recno ? decltype(elegido) { 'u', unit_array.selected_recno } : firm_array.selected_recno ? decltype(elegido) { 'e', firm_array.selected_recno }
			: town_array.selected_recno ? decltype(elegido) { 'p', town_array.selected_recno } : site_array.selected_recno ? decltype(elegido) { 's', site_array.selected_recno } : decltype(elegido) { '0', 0 };
	};
	auto poner = [](int clase, int recno) {
		elegir(clase == 'e' ? recno : 0, clase == 'p' ? recno : 0, clase == 'u' ? recno : 0);
		if( clase == 's' )
			site_array.selected_recno = recno;
	};
	auto desde = [&](int clase, int recno) {
		for( const char *t = "KGYHFJ+-><"; *t; t++ )
		{
			poner(clase, recno);
			world.zoom_matrix->cur_x_loc = -1;
			if( *t >= 'A' )
				teclear(SDLK_a + *t - 'A');
			else
				world.disp_next(*t == '+' || *t == '>' ? 1 : -1, *t == '>' || *t == '<');
			cual();
			if( world.zoom_matrix->cur_x_loc < 0 )
				fprintf(out, "V %c %d %c | nada\n", clase, recno, *t);
			else
				fprintf(out, "V %c %d %c | %c %d %d %d\n", clase, recno, *t, elegido.clase, elegido.recno, world.zoom_matrix->cur_x_loc, world.zoom_matrix->cur_y_loc);
		}
	};
	desde('0', 0);
	std::vector<int> propias;
	for( int i = 1; i <= unit_array.size(); i++ )
		if( !unit_array.is_deleted(i) && unit_array[i]->is_visible() && unit_array[i]->is_own() )
			desde('u', i), propias.push_back(i);
	for( int i = 1; i <= firm_array.size(); i++ )
		if( !firm_array.is_deleted(i) && firm_array[i]->own_firm() )
			desde('e', i);
	for( int i = 1; i <= town_array.size(); i++ )
		if( !town_array.is_deleted(i) && town_array[i]->nation_recno == nation_array.player_recno )
			desde('p', i);
	for( int i = 1; i <= site_array.size(); i++ )
		if( !site_array.is_deleted(i) && world.get_loc(site_array[i]->map_x_loc, site_array[i]->map_y_loc)->explored() )
			desde('s', i);

	// los mismos que arma probar_sim: el grupo g, con las que caen en g al contarlas de a tres, y después el 1 otra vez, con otras
	auto armar = [&](int grupo, int cada, int resto) {
		power.reset_selection();
		for( int k = resto; k < int(propias.size()); k += cada )
		{
			unit_array[propias[k]]->selected_flag = 1;
			unit_array.selected_count++;
			if( !unit_array.selected_recno )
				unit_array.selected_recno = propias[k];
		}
		teclear(SDLK_0 + grupo, LEFT_CONTROL_KEY_MASK);
		fprintf(out, "G");
		for( int i : propias )
			fprintf(out, " %d:%d", i, unit_array[i]->nation_recno == nation_array.player_recno ? unit_array[i]->group_select_id : 0);
		power.reset_selection();
		teclear(SDLK_0 + grupo, LEFT_ALT_KEY_MASK);
		fprintf(out, " |");
		for( int i : propias )
			if( unit_array[i]->selected_flag )
				fprintf(out, " %d", i);
		fprintf(out, "\n");
	};
	armar(1, 3, 0), armar(2, 3, 1), armar(9, 3, 2), armar(1, 2, 1), armar(2, 1, 0);
}

// Con cada una en el medio de la pantalla. Si la tapa otra, el clic es de la otra: esa no se anota
static void tropas()
{
	const int alto = ZOOM_HEIGHT / ZOOM_LOC_HEIGHT, ancho = ZOOM_WIDTH / ZOOM_LOC_WIDTH;
	for( int i = 1; i <= unit_array.size(); i++ )
	{
		Unit *u = unit_array.is_deleted(i) ? NULL : unit_array[i];
		if( !u || !u->is_visible() || !u->is_own() )
			continue;
		world.zoom_matrix->top_x_loc = std::max(0, std::min(MAX_WORLD_X_LOC-ancho, u->cur_x_loc()-ancho/2));
		world.zoom_matrix->top_y_loc = std::max(0, std::min(MAX_WORLD_Y_LOC-alto, u->cur_y_loc()-alto/2));
		World::view_top_x = world.zoom_matrix->top_x_loc * ZOOM_LOC_WIDTH;
		World::view_top_y = world.zoom_matrix->top_y_loc * ZOOM_LOC_HEIGHT;
		u->update_abs_pos();
		int x = ZOOM_X1 + (u->abs_x1+u->abs_x2)/2 - World::view_top_x, y = ZOOM_Y1 + (u->abs_y1+u->abs_y2)/2 - World::view_top_y;
		power.reset_selection();
		power.detect_select(x, y, x, y, 1, 0);
		if( !u->selected_flag )
			continue;
		fprintf(out, "T %d |", i);
		for( int r = 1; r <= unit_array.size(); r++ )
			if( !unit_array.is_deleted(r) && unit_array[r]->selected_flag && unit_array[r]->is_visible() )
				fprintf(out, " %d", r);
		fprintf(out, "\n");
	}
	power.reset_selection();
}

// Las noticias que dicen de qué lado estaba el jugador: con su rey, con un rey nuevo, después de perder, y al guardar esa partida y volver a
// cargarla: "N <idioma> <cuál> | <lo que dice, y si es importante> | ...". Se pierde de verdad, así que va al final.
static void noticias()
{
	const int yo = nation_array.player_recno;
	auto otro = [=](int n) { return n && n != yo && !nation_array.is_deleted(n) && nation_array[yo]->get_relation(n)->has_contact; };
	enum { MIO, DE_OTRO, DE_NADIE };
	auto es = [=](int n, int de) { return de == MIO ? n == yo : de == DE_OTRO ? otro(n) : n == 0; };
	int soldado[2] = {}, pueblo[3] = {}, heredero = 0, tercero = 0;
	for( int i = 1; i <= unit_array.size(); i++ )
	{
		Unit *u = unit_array.is_deleted(i) ? NULL : unit_array[i];
		if( !u || !u->race_id || u->rank_id == RANK_KING || !u->is_visible() )
			continue;
		for( int de : { MIO, DE_OTRO } )
			if( es(u->nation_recno, de) && !soldado[de] )
				soldado[de] = i;
		if( u->nation_recno == yo && i != soldado[MIO] )
			heredero = i;
	}
	for( int i = 1; i <= town_array.size(); i++ )
		for( int de : { MIO, DE_OTRO, DE_NADIE } )
			if( !town_array.is_deleted(i) && es(town_array[i]->nation_recno, de) && !pueblo[de] )
				pueblo[de] = i;
	const int ajeno = pueblo[DE_OTRO] ? town_array[pueblo[DE_OTRO]]->nation_recno : 0;
	for( int n = 1; n <= nation_array.size(); n++ )
		if( otro(n) && n != ajeno )
			tercero = n;
	if( !soldado[MIO] || !soldado[DE_OTRO] || !heredero || !pueblo[MIO] || !ajeno || !pueblo[DE_NADIE] || !tercero )
		return;

	// como si hubiera elegido otro color: el 1 es el de una configuración recién hecha, y no se notaría si se pierde
	config.player_nation_color = (~nation_array)->color_scheme_id = nation_array.random_unused_color();

	std::vector<std::string> cuales, dicen[2];
	std::vector<char> ids;
	auto anotada = [&](const char *cual) { cuales.push_back(cual); ids.push_back(news_array[news_array.size()]->id); };
	auto leer = [&]()
	{
		// siempre están todas seguidas, pero se corren: al perder se borran las cartas del reino, y después de ellas llegan otras
		int primera = news_array.size() - int(ids.size()) + 1;
		auto son = [&]() { for( size_t i = 0; i < ids.size(); i++ ) if( news_array[primera+i]->id != ids[i] ) return false; return true; };
		while( primera > 1 && !son() )
			primera--;
		for( bool aleman : { true, false } )
		{
			locale_res.set_language(aleman ? "de" : "es");
			dicen[aleman].resize(ids.size());
			for( size_t i = 0; i < ids.size(); i++ )
				dicen[aleman][i] += std::string(" | ") + (news_array[primera+i]->is_major() ? "(importante) " : "") + news_array[primera+i]->msg();
		}
	};
	news_array.unit_betray(soldado[MIO], unit_array[soldado[DE_OTRO]]->nation_recno);              anotada("deserta uno mío");
	news_array.unit_betray(soldado[DE_OTRO], yo);                                                  anotada("deserta uno ajeno");
	news_array.migrate(pueblo[MIO], pueblo[DE_OTRO], RACE_NORMAN, 2);                              anotada("se mudan a otro reino");
	news_array.migrate(pueblo[DE_OTRO], pueblo[MIO], RACE_NORMAN, 2);                              anotada("se mudan de otro reino");
	news_array.migrate(pueblo[MIO], pueblo[DE_NADIE], RACE_NORMAN, 2);                             anotada("se mudan a uno independiente");
	news_array.migrate(pueblo[DE_NADIE], pueblo[MIO], RACE_NORMAN, 2);                             anotada("se mudan de uno independiente");
	news_array.town_surrendered(pueblo[MIO], ajeno);                                               anotada("se rinde un pueblo mío");
	news_array.town_surrendered(pueblo[DE_OTRO], yo);                                              anotada("se rinde un pueblo ajeno");
	news_array.town_surrendered(pueblo[DE_NADIE], yo);                                             anotada("se rinde uno independiente");
	news_array.king_die(yo);                                                                       anotada("muere mi rey");
	news_array.king_die(ajeno);                                                                    anotada("muere otro rey");
	news_array.new_king(yo, heredero);                                                             anotada("mi nuevo rey");
	news_array.new_king(ajeno, soldado[DE_OTRO]);                                                  anotada("otro nuevo rey");
	news_array.nation_surrender(ajeno, yo);                                                        anotada("se rinde un reino ante mí");
	news_array.nation_surrender(ajeno, tercero);                                                   anotada("se rinde un reino ante otro");
	news_array.scroll_acquired(yo, RACE_NORMAN);                                                   anotada("un pergamino mío");
	news_array.scroll_acquired(ajeno, RACE_NORMAN);                                                anotada("un pergamino ajeno");
	news_array.town_rebel(pueblo[MIO], 2);                                                         anotada("rebelión en un pueblo mío");
	news_array.town_rebel(pueblo[DE_OTRO], 2);                                                     anotada("rebelión en un pueblo ajeno");
	leer();
	(~nation_array)->succeed_king(heredero);
	leer();
	(~nation_array)->defeated();
	if( nation_array.player_recno )
		return;
	leer();
	text_check.is_on = 0;		// al guardar se dibuja la pantalla, y no tiene dónde anotar
	if( game_file.save_game("PERDIDA.SAV") <= 0 || game_file.load_game(sys.dir_config, "PERDIDA.SAV") <= 0 || nation_array.player_recno )
		return;
	leer();
	for( bool aleman : { false, true } )
		for( size_t i = 0; i < ids.size(); i++ )
			fprintf(out, "N %s %s%s\n", aleman ? "de" : "es", cuales[i].c_str(), dicen[aleman][i].c_str());
}

extern "C" {

void __wrap__ZN9TextCheck10begin_textEPK4FontPKciii(TextCheck *self, const Font *letra, const char *texto, int x, int y, int parrafo)
{
	anotar(texto ? texto : "");
	colores_del_texto(texto);
}

// De lo demás que hace TextCheck, que mira píxel por píxel, no hace falta nada
void __wrap__ZN9TextCheck8end_textEii(TextCheck *, int, int) {}
void __wrap__ZN9TextCheck9add_glyphEiiPKc(TextCheck *, int, int, const char *) {}
void __wrap__ZN9TextCheck7add_boxEiiiiiii(TextCheck *, int, int, int, int, int, int, int) {}
void __wrap__ZN9TextCheck8add_markEiiiii(TextCheck *, int, int, int, int, int) {}
void __wrap__ZN9TextCheck13end_paragraphEPK4FontPKciiii(TextCheck *, const Font *, const char *, int, int, int, int) {}

void __real__ZN6VgaBuf9indicatorEiiiffi(VgaBuf *, int, int, int, float, float, int);
void __wrap__ZN6VgaBuf9indicatorEiiiffi(VgaBuf *self, int tipo, int x, int y, float hecho, float entero, int color)
{
	float parte = entero > 0 ? hecho/entero : 0;
	anotar("#" + std::to_string(int(1000 * (parte < 0 ? 0 : parte > 1 ? 1 : parte))));
	__real__ZN6VgaBuf9indicatorEiiiffi(self, tipo, x, y, hecho, entero, color);
}

void __real__ZN7VBrowse4openEii(VBrowse *, int, int);
void __wrap__ZN7VBrowse4openEii(VBrowse *self, int cual, int cuantas)
{
	bool antes = callado;
	callado = callado || listas_enteras;
	__real__ZN7VBrowse4openEii(self, cual, cuantas);
	callado = antes;
	for( int i = 1; listas_enteras && i <= self->total_rec(); i++ )
		self->disp_rec_func(i, self->ix1, self->iy1, 0);
}

void __real__ZN10NationBase17disp_nation_colorEii(NationBase *, int, int);
void __wrap__ZN10NationBase17disp_nation_colorEii(NationBase *self, int x, int y)
{
	if( colores )
		colores->push_back(self->color_scheme_id);
	__real__ZN10NationBase17disp_nation_colorEii(self, x, y);
}

void __real__ZN4Font13put_to_bufferEPciiiPKc(Font *, char *, int, int, int, const char *);
void __wrap__ZN4Font13put_to_bufferEPciiiPKc(Font *self, char *donde, int ancho, int x, int y, const char *texto)
{
	por_escribir = texto;
	if( !en_el_mapa )
		__real__ZN4Font13put_to_bufferEPciiiPKc(self, donde, ancho, x, y, texto);
}

void __real__ZN6VgaBuf16put_bitmap_transEiiPc(VgaBuf *, int, int, char *);
void __wrap__ZN6VgaBuf16put_bitmap_transEiiPc(VgaBuf *self, int x, int y, char *dibujo)
{
	if( en_el_mapa )
		en_el_mapa->push_back({ por_escribir, x + ((short *) dibujo)[0]/2, y + ((short *) dibujo)[1]/2 });
	else
		__real__ZN6VgaBuf16put_bitmap_transEiiPc(self, x, y, dibujo);
}

void __real__ZN6VgaBuf10put_bitmapEiiPc(VgaBuf *, int, int, char *);
void __wrap__ZN6VgaBuf10put_bitmapEiiPc(VgaBuf *self, int x, int y, char *dibujo)
{
	for( int i = 1; i <= MAX_UNIT_TYPE; i++ )
		for( int rango : { RANK_SOLDIER, RANK_GENERAL, RANK_KING } )
			if( unit_res[i]->unit_class == UNIT_CLASS_HUMAN && (dibujo == unit_res[i]->get_large_icon_ptr(rango) || dibujo == unit_res[i]->get_small_icon_ptr(rango)) )
			{
				anotar(std::string("etnia ") + _(race_res[unit_res[i]->race_id]->name));
				i = MAX_UNIT_TYPE;
				break;
			}
	for( int r = 1; r <= MAX_RACE; r++ )		// el dibujo de un pueblo, en la tabla de una aldea y al entrenar
		if( dibujo == race_res[r]->icon_bitmap_ptr )
			anotar(std::string("etnia ") + _(race_res[r]->name));
	__real__ZN6VgaBuf10put_bitmapEiiPc(self, x, y, dibujo);
}

int __wrap__ZN5Mouse12single_clickEiiiii(Mouse *, int x, int, int, int, int)
{
	return boton_x >= 0 && x == boton_x;
}

// Los nombres largos el 2D los corta para que entren
const char *__real__Z8fit_namePKci(const char *, int);
const char *__wrap__Z8fit_namePKci(const char *nombre, int ancho)
{
	return listas_enteras ? nombre : __real__Z8fit_namePKci(nombre, ancho);
}

void __wrap__ZN3Sys6detectEv(Sys *)
{
	config.help_mode = NO_HELP;
	text_check.is_on = 1;		// así cada texto pasa por begin_text()
	out = fopen(getenv("SALIDA"), "w");
	if( FILE *casos = getenv("CASOS") ? fopen(getenv("CASOS"), "r") : NULL )
	{
		int cual, modo, elegido, espia = getenv("SORTEOS") ? atoi(getenv("SORTEOS")) : 0;
		if( espia )		// cada vez que se cierra un informe secreto, si el espía quedó delatado
		{
			fprintf(out, "S ");
			for( int i = 0; i < 40; i++ )
			{
				info.viewing_spy_recno = espia;
				info.end_viewing_spy();
				fprintf(out, "%d", spy_array[espia]->exposed_flag != 0);
				spy_array[espia]->exposed_flag = 0;
			}
			fprintf(out, "\n");
		}
		listas_enteras = true;
		while( fscanf(casos, "%d %d %d %d", &cual, &modo, &elegido, &espia) == 4 )
		{
			fprintf(out, "R %d %d %d %d\n", cual, modo, elegido, espia);
			reporte(cual, modo, elegido, espia);
		}
		fclose(casos);
		noticias();
		fclose(out);
		_Exit(0);
	}
	if( getenv("TECLAS") )
	{
		callado = true;
		espias();
		colores_de_noticias();
		tropas();
		teclas();
		fclose(out);
		_Exit(0);
	}
	fprintf(out, "O barra 0\n");
	info.disp_heading();
	for( int i = 1; i <= town_array.size(); i++ )
		if( !town_array.is_deleted(i) )
		{
			fprintf(out, "O p %d\n", i);
			elegir(0, i, 0);
		}
	for( int i = 1; i <= firm_array.size(); i++ )
	{
		if( firm_array.is_deleted(i) )
			continue;
		Firm *f = firm_array[i];
		fprintf(out, "O e %d\n", i);
		f->selected_worker_id = 0;
		elegir(i, 0, 0);
		for( int w = 1; f->should_show_info() && f->worker_array && w <= f->worker_count; w++ )
		{
			f->selected_worker_id = w;
			info.disp();		// la primera vez, el panel se pide a sí mismo otra vuelta
			fprintf(out, "T %d %d\n", i, w);
			info.disp();
		}
		f->selected_worker_id = 0;
	}
	for( int i = 1; i <= unit_array.size(); i++ )
		if( !unit_array.is_deleted(i) && unit_array[i]->is_visible() )
		{
			fprintf(out, "O u %d\n", i);
			elegir(0, 0, i);
			if( unit_res[unit_array[i]->unit_id]->unit_class == UNIT_CLASS_SHIP && unit_array[i]->should_show_info() )
			{
				((UnitMarine *) unit_array[i])->menu_mode = SHIP_MENU_GOODS;		// la otra solapa
				info.disp();
			}
		}
	fclose(out);
	_Exit(0);
}

}
