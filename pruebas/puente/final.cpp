// El final de una partida en el 2D: anota cada texto que escriben sus dos páginas, para compararlos con los del puente (7k-moderno,
// GPL-2.0-or-later). Se enlaza con los .o ya compilados usando --wrap: no toca juego/. La usa "./sk probar puente".
//
//   PREPARAR="poblacion yo" 7kaa-final -testload X.SAV      arma LISTA.SAV, una partida que está por terminar así:
//        poblacion, economia, puntaje, fryhtans o reinos: esa meta la cumple quien se diga, "yo" u "otro"
//        aliados: los que quedan son aliados, y ganan juntos
//        plazo: se acaba el tiempo      igual: sin cambiar nada
//      además, PREMIO=50 le pone los puntos de un escenario, TRAMPA=1, que la persona hizo trampa, RAZA=5, de qué pueblo es, y
//      TERMINADA=1, que ya había terminado y se quedó
//   COMO="retirarse" SALIDA=ruta 7kaa-final -testload LISTA.SAV      la termina: "retirarse", "rendirse 3", o "" y espera a que pase
//
// En SALIDA, "X texto" por cada uno, "L nombre" cuando pone una imagen de pantalla entera, "W" donde el 2D espera un clic para pasar de página, y "P" el puntaje para el salón de la fama, si lo
// anota. Ése lo escribe el juego en HALLFAME.DAT, si entra.
#include <ALL.h>
#include <OBOX.h>
#include <OCONFIG.h>
#include <OFIRM.h>
#include <OFIRMRES.h>
#include <OGAME.h>
#include <OGAMHALL.h>
#include <OGFILE.h>
#include <OHELP.h>
#include <OINFO.h>
#include <OMOUSE.h>
#include <ONATION.h>
#include <OSYS.h>
#include <OUNIT.h>
#include <OUNITRES.h>
#include <vga_util.h>
#include <TextCheck.h>
#include <stdio.h>
#include <stdlib.h>
#include <string>
#include <functional>

static FILE *out;

static void salir(const char *por)
{
	fprintf(stderr, "MAL %s\n", por);
	_Exit(3);
}

// Un número que sólo alcanza quien se pide
static int entre(bool yo, std::function<int(int)> cuanto)
{
	int mio = 0, de_otro = 0;
	for( int i = 1; i <= nation_array.size(); i++ )
		if( !nation_array.is_deleted(i) )
			(i == nation_array.player_recno ? mio : de_otro) = MAX(i == nation_array.player_recno ? mio : de_otro, cuanto(i));
	if( yo ? mio <= de_otro+1 : de_otro <= mio+1 )
		salir("ahí no puede ganar ése");
	return (mio+de_otro)/2 + 1;
}

static void preparar(const std::string &que)
{
	bool yo = que.find(" yo") != std::string::npos;
	std::string meta = que.substr(0, que.find(' '));

	info.set_rank_data(0);
	if( meta == "poblacion" )
	{
		config.goal_population_flag = 1;
		config.goal_population = entre(yo, [](int i) { return nation_array[i]->all_population(); });
	}
	else if( meta == "economia" )
	{
		config.goal_economic_score_flag = 1;
		config.goal_economic_score = entre(yo, [](int i) { return info.get_rank_score(3, i); });
	}
	else if( meta == "puntaje" )
	{
		config.goal_total_score_flag = 1;
		config.goal_total_score = entre(yo, [](int i) { return info.get_total_score(i); });
	}
	else if( meta == "fryhtans" )
	{
		config.goal_destroy_monster = 1;
		config.monster_type = OPTION_MONSTER_DEFENSIVE;
		for( int i = 1; i <= firm_array.size(); i++ )
			if( !firm_array.is_deleted(i) && firm_array[i]->firm_id == FIRM_MONSTER )
				firm_array.del_firm(i);		// salen los que estaban adentro
		for( int i = 1; i <= unit_array.size(); i++ )
			if( !unit_array.is_deleted(i) && unit_res[unit_array[i]->unit_id]->unit_class == UNIT_CLASS_MONSTER )
				unit_array.del(i);
		for( int i = 1; i <= nation_array.size(); i++ )
			if( !nation_array.is_deleted(i) )
				nation_array[i]->kill_monster_score = (i == nation_array.player_recno) == yo ? 250 : 40;
	}
	else if( meta == "reinos" )
	{
		for( int i = 1; i <= nation_array.size(); i++ )
			if( !nation_array.is_deleted(i) && i != nation_array.player_recno )
				nation_array[i]->defeated();
	}
	else if( meta == "aliados" )		// queda uno solo de los otros, y es aliado
	{
		int aliado = 0;
		config.goal_allied_victory = 1;
		for( int i = 1; i <= nation_array.size(); i++ )
			if( !nation_array.is_deleted(i) && i != nation_array.player_recno )
			{
				if( aliado )
					nation_array[i]->defeated();
				else
					aliado = i;
			}
		(~nation_array)->form_alliance_treaty(aliado);
	}
	else if( meta == "plazo" )
	{
		config.goal_year_limit_flag = 1;
		info.goal_deadline = info.game_date + 1;
	}
	else if( meta != "igual" )
		salir("no conozco esa meta");
	if( getenv("PREMIO") )
		info.goal_score_bonus = atoi(getenv("PREMIO"));
	if( getenv("TRAMPA") )
		(~nation_array)->cheat_enabled_flag = 1;
	if( getenv("RAZA") )
		(~nation_array)->race_id = atoi(getenv("RAZA"));
	if( getenv("TERMINADA") )
		game.game_has_ended = 1;
	if( game_file.save_game("LISTA.SAV") <= 0 )
		salir("no se guardó LISTA.SAV");
}

extern "C" {

void __real__ZN3Sys6detectEv(Sys *);
void __wrap__ZN3Sys6detectEv(Sys *self)
{
	static int vueltas;

	config.help_mode = NO_HELP;
	if( getenv("PREPARAR") )
	{
		preparar(getenv("PREPARAR"));
		_Exit(0);
	}
	if( !vueltas++ )
	{
		std::string como = getenv("COMO");
		if( como == "retirarse" )
			game.game_end(0, 0, 0, 1);		// lo que hace el botón, después de preguntar (OINGMENU)
		else if( !como.find("rendirse ") )
			(~nation_array)->surrender(atoi(como.c_str()+9));
	}
	if( vueltas > 5000 )
		salir("la partida no termina");
}

void __real__ZN4Game13show_game_endEv(Game *);
void __wrap__ZN4Game13show_game_endEv(Game *self)
{
	if( !self->result.pending )
		return;
	out = fopen(getenv("SALIDA"), "w");
	text_check.is_on = 1;		// así cada texto pasa por begin_text()
	__real__ZN4Game13show_game_endEv(self);
	fclose(out);
	_Exit(0);
}

void __real__ZN7VgaUtil15disp_image_fileEPKcii(VgaUtil *, const char *, int, int);
void __wrap__ZN7VgaUtil15disp_image_fileEPKcii(VgaUtil *self, const char *nombre, int x, int y)
{
	if( out )
		fprintf(out, "L %s\n", nombre);
	__real__ZN7VgaUtil15disp_image_fileEPKcii(self, nombre, x, y);
}

void __wrap__ZN5Mouse10wait_pressEi(Mouse *, int)
{
	if( out )
		fprintf(out, "W\n");
}

int __real__ZN10HallOfFame16add_hall_of_fameEi(HallOfFame *, int);
int __wrap__ZN10HallOfFame16add_hall_of_fameEi(HallOfFame *self, int puntaje)
{
	FILE *antes = out;
	fprintf(out, "P %d\n", puntaje);
	out = NULL;		// si entra, muestra el salón
	int entro = __real__ZN10HallOfFame16add_hall_of_fameEi(self, puntaje);
	out = antes;
	return entro;
}

int __wrap__ZN3Box3askEPKcS1_S1_ii(Box *, const char *, const char *, const char *, int, int) { return 0; }

void __wrap__ZN9TextCheck10begin_textEPK4FontPKciii(TextCheck *, const Font *, const char *texto, int, int, int)
{
	std::string s = texto ? texto : "";
	for( char &c : s )
		if( c == '\n' )
			c = ' ';
	if( out )
		fprintf(out, "X %s\n", s.c_str());
}

// De lo demás que hace TextCheck, que mira píxel por píxel, no hace falta nada
void __wrap__ZN9TextCheck5checkEv(TextCheck *) {}
void __wrap__ZN9TextCheck8end_textEii(TextCheck *, int, int) {}
void __wrap__ZN9TextCheck9add_glyphEiiPKc(TextCheck *, int, int, const char *) {}
void __wrap__ZN9TextCheck7add_boxEiiiiiii(TextCheck *, int, int, int, int, int, int, int) {}
void __wrap__ZN9TextCheck8add_markEiiiii(TextCheck *, int, int, int, int, int) {}
void __wrap__ZN9TextCheck13end_paragraphEPK4FontPKciiii(TextCheck *, const Font *, const char *, int, int, int, int) {}

}
