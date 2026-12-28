// Lo que el 2D escribe en su Enciclopedia, en la lista de escenarios, en la de lecciones y en cada página de ellas, en todos los idiomas, para compararlo con lo
// que da el puente; y un escenario o una lección, empezados desde el menú (7k-moderno, GPL-2.0-or-later). Se enlaza con los .o ya compilados usando --wrap: no toca juego/. La usa "./sk probar puente".
//
//   CODIGOS=en,es,de SALIDA=ruta 7kaa-aprender -win -noaudio
//   ESCENARIO=5 NOMBRE=Ana 7kaa-aprender -win -noaudio -speed 99 ...      el quinto de la lista, jugado por Ana
//   ESCENARIO=5 GANAR=20 ...         a los 20 cuadros lo gana, y sale cuando el 2D iba a mostrar el final
//   TILDES=ruta 7kaa-aprender -win -noaudio      sólo la lista de escenarios: "archivo" y con qué marca se dibuja: 0 nada, 1 jugado, 2 ganado
//   LECCION=5 7kaa-aprender ...      la quinta lección. Con SALIR=30, a los 30 cuadros se sale de ella, y la partida sigue
//
// En SALIDA: "I es" al empezar cada idioma; "M" y los botones de las clases; "L clase primero" y los de sus temas; "E clase botón" y lo que va en esa lámina;
// "S lugar" y lo que dice la pantalla de los escenarios con ése elegido, y antes "A archivo"; "T lugar", lo mismo con una lección; y "P lección página", lo que
// dice esa página, y antes "B código" si muestra un botón.
// Cada texto, "X x y texto", con el lugar en la pantalla y un \x1f donde el texto cambia de renglón.
#include <ALL.h>
#define private public
#define protected public
#include <OMOUSE.h>
#undef private
#undef protected
#include <EncyPlate.h>
#include <LabelText.h>
#include <LocaleRes.h>
#include <OBATTLE.h>
#include <OBUTT3D.h>
#include <OB_PROJ.h>
#include <OCONFIG.h>
#include <OENCYTXT.h>
#include <OGAME.h>
#include <OIMGRES.h>
#include <ONATION.h>
#include <OFIRM.h>
#include <OSITE.h>
#include <OSYS.h>
#include <OTOWN.h>
#include <OTUTOR.h>
#include <OUNIT.h>
#include <OU_MARI.h>
#include <TextCheck.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <string>

static FILE *out;
static FILE *tildes;
static int   dibujada;					// la marca del que se está mostrando
static int   vueltas_en_la_lista;		// si se está mostrando una, para verla y nada más

static std::string en_uno(const char *s)
{
	std::string t = s;
	for( char &c : t )
		if( c == '\n' )
			c = '\x1f';
	return t;
}

static void enciclopedia()
{
	enum { PRIMERA = 1, SEGUNDA = 8 };		// las páginas de los fryhtans
	int fryhtans = ency_text_count(ENCY_FRYHTANS);

	fprintf(out, "M\n");
	ency_draw_frame();
	for( int c = 1; c <= ENCY_FRYHTANS; c++ )
	{
		for( int primero : { int(PRIMERA), int(SEGUNDA), fryhtans+1 } )
			if( primero == PRIMERA || c == ENCY_FRYHTANS )
			{
				fprintf(out, "L %d %d\n", c, primero);
				ency_draw_list(c, primero);
			}
		for( int b = 1; b <= ency_text_count(c) + (c == ENCY_FRYHTANS ? ency_text_count(ENCY_LAIRS) : 0); b++ )
		{
			fprintf(out, "E %d %d\n", c, b);
			ency_draw_plate(c, b);
		}
	}
}

static void clic(int x, int y)
{
	mouse.cur_x = x;
	mouse.cur_y = y;
	mouse.click_buffer[LEFT_BUTTON].count = 0;		// que dos seguidos no sean un doble clic
	mouse.add_event(LEFT_BUTTON);
}

static void lecciones()
{
	for( int i = 1; i <= tutor.tutor_count; i++ )
	{
		fprintf(out, "T %d\nA %s\n", i, tutor[i]->code);
		tutor.cur_tutor_id = i;		// así la lista se abre con ésa elegida
		vueltas_en_la_lista = 1;
		tutor.select_tutor(1);
		vueltas_en_la_lista = sys.signal_exit_flag = 0;
		tutor.load(i);
		for( int k = 1; k <= tutor.text_block_count; k++ )
		{
			fprintf(out, "P %d %d\n", i, k);
			tutor.cur_text_block_id = k;
			tutor.disp();
		}
	}
	tutor.cur_tutor_id = 0;
}

static void anotar_tildes()
{
	out = fopen("/dev/null", "w");
	tildes = fopen(getenv("TILDES"), "w");
	game.select_run_scenario();
	fclose(tildes);
	_Exit(0);
}

static void anotar_todo()
{
	std::string codigos = getenv("CODIGOS");

	out = fopen(getenv("SALIDA"), "w");
	text_check.is_on = 1;		// así cada texto pasa por begin_text() o end_paragraph()
	for( char *c = strtok(&codigos[0], ","); c; c = strtok(NULL, ",") )
	{
		if( !locale_res.set_language(c) )
			_Exit(3);
		fprintf(out, "I %s\n", c);
		enciclopedia();
		game.select_run_scenario();
		lecciones();
	}
	fclose(out);
	_Exit(0);
}

extern "C" {

LabelResult __wrap__ZN9LabelText3putEiiiiPKcRK11LabelFormat(LabelText *, int x1, int y1, int, int, const char *texto, const LabelFormat &)
{
	if( out )
		fprintf(out, "X %d %d %s\n", x1, y1, en_uno(texto).c_str());
	return LabelResult();
}

void __wrap__ZN9TextCheck10begin_textEPK4FontPKciii(TextCheck *, const Font *, const char *texto, int x, int y, int parrafo)
{
	if( out && !parrafo )
		fprintf(out, "X %d %d %s\n", x, y, en_uno(texto).c_str());
}

void __wrap__ZN9TextCheck13end_paragraphEPK4FontPKciiii(TextCheck *, const Font *, const char *texto, int x, int y, int, int)
{
	if( out )
		fprintf(out, "X %d %d %s\n", x, y, en_uno(texto).c_str());
}

// De lo demás que hace TextCheck, que mira píxel por píxel, no hace falta nada
void __wrap__ZN9TextCheck5checkEv(TextCheck *) {}
void __wrap__ZN9TextCheck8end_textEii(TextCheck *, int, int) {}
void __wrap__ZN9TextCheck9add_glyphEiiPKc(TextCheck *, int, int, const char *) {}
void __wrap__ZN9TextCheck7add_boxEiiiiiii(TextCheck *, int, int, int, int, int, int, int) {}
void __wrap__ZN9TextCheck8add_markEiiiii(TextCheck *, int, int, int, int, int) {}

void __real__ZN8Button3D6createEiicPKccc(Button3D *, int, int, char, const char *, char, char);
void __wrap__ZN8Button3D6createEiicPKccc(Button3D *self, int x, int y, char estilo, const char *codigo, char elastico, char apretado)
{
	if( out )
		fprintf(out, "B %s\n", codigo);
	__real__ZN8Button3D6createEiicPKccc(self, x, y, estilo, codigo, elastico, apretado);
}

// La tilde del casillero de un escenario, en draw_checkbox()
void __real__ZN8ImageRes9put_frontEiiPKci(ImageRes *, int, int, const char *, int);
void __wrap__ZN8ImageRes9put_frontEiiPKci(ImageRes *self, int x, int y, const char *nombre, int comprimida)
{
	if( !strcmp(nombre, "NMPG-RCH") )
		dibujada = 2;
	__real__ZN8ImageRes9put_frontEiiPKci(self, x, y, nombre, comprimida);
}

int __real__ZN5Tutor12select_tutorEi(Tutor *, int);
int __wrap__ZN5Tutor12select_tutorEi(Tutor *self, int modo)
{
	return out ? __real__ZN5Tutor12select_tutorEi(self, modo) : atoi(getenv("LECCION"));
}

int __real__ZN4Game15select_scenarioEiP8ScenInfo(Game *, int, ScenInfo *);
int __wrap__ZN4Game15select_scenarioEiP8ScenInfo(Game *self, int cuantos, ScenInfo *lista)
{
	if( !out )
	{
		config.store_player_name(config.player_name, getenv("NOMBRE"));		// lo que hace el campo del nombre
		return atoi(getenv("ESCENARIO"));
	}
	for( int i = 0; i < cuantos; i++ )		// de a uno: en la lista entran cuatro
	{
		fprintf(out, "S %d\nA %s%s\n", i+1, DIR_SCENARIO_PATH(int(lista[i].dir_id)), lista[i].file_name);
		vueltas_en_la_lista = 1;
		dibujada = -1;
		__real__ZN4Game15select_scenarioEiP8ScenInfo(self, 1, lista+i);
		vueltas_en_la_lista = sys.signal_exit_flag = 0;
		if( tildes )
			fprintf(tildes, "%s %d\n", lista[i].file_name, dibujada == 2 ? 2 : lista[i].play_status == 2 ? -1 : lista[i].play_status);
	}
	return 0;
}

// Lo que estaba elegido cuando se hizo el archivo es de la pantalla, pero entra en la suma de cada parte: el puente empieza sin nada elegido
void __real__ZN6Battle10run_loadedEv(Battle *);
void __wrap__ZN6Battle10run_loadedEv(Battle *self)
{
	for( int i = 1; i <= unit_array.size(); i++ )
		if( !unit_array.is_deleted(i) )
			unit_array[i]->selected_flag = 0;
	unit_array.selected_count = 0;
	unit_array.selected_recno = firm_array.selected_recno = town_array.selected_recno = site_array.selected_recno = 0;
	__real__ZN6Battle10run_loadedEv(self);
}

// Un barco cuenta los cuadros de su espuma, y una flecha los de su sombra, al dibujarse; y eso se guarda con ellos. No es de las reglas
void __wrap__ZN10UnitMarine4drawEv(UnitMarine *) {}
void __wrap__ZN10UnitMarine13draw_outlinedEv(UnitMarine *) {}		// el que está debajo del mouse
void __wrap__ZN10Projectile4drawEv(Projectile *) {}

// El botón «Salir de la lección»: Tutor::detect(). Antes de ese paso, que es cuando el 2D atiende los clics
void __real__ZN3Sys7processEv(Sys *);
void __wrap__ZN3Sys7processEv(Sys *self)
{
	static int pasos;
	if( getenv("SALIR") && pasos++ == atoi(getenv("SALIR")) )
		game.game_mode = GAME_SINGLE_PLAYER;
	if( getenv("GANAR") && pasos++ == atoi(getenv("GANAR")) )
		game.game_end(nation_array.player_recno);
	__real__ZN3Sys7processEv(self);
}

// Si la partida termina, el 2D muestra cómo le fue y espera un clic: hasta acá se compara
void __wrap__ZN4Game13show_game_endEv(Game *self)
{
	if( !self->result.pending )
		return;
	fflush(NULL);
	_Exit(0);
}

int __real__ZN5Mouse9get_eventEv(Mouse *);
int __wrap__ZN5Mouse9get_eventEv(Mouse *self)
{
	static int vueltas;

	if( out )
	{
		if( vueltas_en_la_lista && ++vueltas_en_la_lista > 2 )		// ya se dibujó
			sys.signal_exit_flag = 1;
		return __real__ZN5Mouse9get_eventEv(self);
	}
	if( getenv("TILDES") )
		anotar_tildes();
	if( getenv("SALIDA") )
		anotar_todo();		// la primera vez, en el menú principal
	if( sys.sys_flag == SYS_RUN )
		config.frame_speed = 99;		// la partida trae la suya, y no hay nadie mirando
	if( ++vueltas == 4 )
		clic(400, 230);		// un jugador
	if( vueltas == 8 )
		clic(400, getenv("LECCION") ? 230 : 397);		// entrenamiento, o escenarios
	if( vueltas % 4 == 2 && mouse.left_press )
		mouse.add_event(LEFT_BUTTON_RELEASE);
	return __real__ZN5Mouse9get_eventEv(self);
}

}
