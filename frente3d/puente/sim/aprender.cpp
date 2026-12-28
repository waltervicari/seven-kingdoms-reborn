// Para aprender a jugar: la Enciclopedia del 2D, sus escenarios y sus lecciones. Los textos y las fotos, sin partida o en medio de una; y cómo empieza cada uno.
// GPL-3.0-or-later.
//
// Los archivos del juego que hacen esto (OGAMENCY, OGAMSCEN, OGAMSCE2, OTUTOR y OTUTOR2) son de pantalla, y no están en la biblioteca: acá se repite lo que hacen, sin
// dibujar. Si cambian, "./sk probar puente" lo nota (prueba_aprender).
#include "interno.h"

#include <ALL.h>
#include <ConfigAdv.h>
#include <gettext.h>
#include <OCONFIG.h>
#include <ODATE.h>
#include <ODB.h>
#include <ODIR.h>
#include <OENCYTXT.h>
#include <OF_MONS.h>
#include <OFILETXT.h>
#include <OFIRM.h>
#include <OFIRMRES.h>
#include <OGAME.h>
#include <OINFO.h>
#include <OMONSRES.h>
#include <ONATION.h>
#include <ONEWS.h>
#include <OSYS.h>
#include <OTUTOR.h>
#include <PlayerStats.h>
#include <SimFront.h>

#include <algorithm>

// ------------------------------------------------------------------ la Enciclopedia

// Dónde está el nombre de cada foto en la lámina de unas guaridas: draw_lairs(), en EncyPlate.cpp. Si son tres, la última va al medio
static std::string de_guaridas(const EncyText *lamina)
{
	enum { ANCHO = 300, ALTO = 46, IZQUIERDA = 5, DERECHA = 309, MEDIO = 156 };
	static const short y[] = { 9, 292 };
	std::string s;
	int cuantas = 0;

	while( cuantas <= EncyText::MAX_PARA && lamina->para_array[cuantas] )
		cuantas++;
	for( int i = 0; i < cuantas; i++ )
		s += "@" + std::to_string(i%2 ? DERECHA : i == cuantas-1 ? MEDIO : IZQUIERDA) + "\t" + std::to_string(y[i/2]) + "\t" + std::to_string(ANCHO) + "\t"
			+ std::to_string(ALTO) + "\t" + texto_limpio(_(lamina->para_array[i])) + "\n";
	return s;
}

// Un renglón por párrafo, con esa marca adelante: una traducción puede partir en dos el que en inglés es uno solo
static std::string en_parrafos(const char *marca, const std::string &texto)
{
	std::string s = marca;
	for( char c : texto )
		s += c == '\n' ? "\n" + std::string(marca) : std::string(1, c);
	return s + "\n";
}

// Ver SimApi::enciclopedia
std::string enciclopedia_de(int clase, int cual)
{
	std::string s;

	if( clase < 1 || clase > ENCY_CLASS_COUNT )
		return s;
	if( cual == 0 )
	{
		s = texto_limpio(ency_class_title(clase)) + "\n";
		for( int i = 1; i <= ency_text_count(clase); i++ )
			s += texto_limpio(ency_title(ency_text(clase, i))) + "\n";
		return s;
	}
	const EncyText *lamina = ency_text(clase, cual);
	if( !lamina )
		return s;
	s = "#" + texto_limpio(ency_title(lamina)) + "\n";
	if( clase == ENCY_LAIRS )
		return s + de_guaridas(lamina);
	for( const char *const *p = lamina->para_array; *p; p++ )
		s += en_parrafos(":", texto_limpio(_(*p)));
	EncyLine ficha[ENCY_MAX_LINE];
	int renglones = ency_combat_lines(lamina, ficha, ENCY_MAX_LINE);
	for( int i = 0; i < renglones; i++ )
		s += (ficha[i].indent ? "-" : "*") + texto_limpio(ficha[i].text) + "\n";
	return s;
}

// La foto de una lámina, sin la extensión: disp_picture(), en OGAMENCY.cpp. Primero se busca en ENCYC2. Vacío si no está
std::string enciclopedia_foto(int clase, int cual)
{
	static const char *carpetas[] = { "UNIT/", "UNIT/", "UNIT/", "FIRM/", "SEAT/", "GOD/", "MONSTER/", "MONSTER/" };		// por ENCY_*
	const EncyText *lamina = clase >= 1 && clase <= ENCY_CLASS_COUNT ? ency_text(clase, cual) : NULL;

	if( lamina )
		for( const char *donde : { DIR_ENCYC2, DIR_ENCYC } )
		{
			std::string ruta = std::string(donde) + carpetas[clase-1] + lamina->name;
			if( *donde && misc.is_file_exist((ruta + ".ICN").c_str()) )
				return ruta;
		}
	return "";
}

// ------------------------------------------------------------------ los escenarios

// Game::select_run_scenario: los de las dos carpetas, por dificultad. Los que empatan quedan como los deja su qsort(), que recibe lo mismo. "carpetas" tiene
// los nombres: mientras se use la lista, no se puede ir
static std::vector<ScenInfo> buscar_escenarios(Directory *carpetas)
{
	std::vector<ScenInfo> todos;
	playerStats.load_player_stats(true);
	for( int d = 0; d < MAX_SCENARIO_PATH; d++ )
	{
		if( !DIR_SCENARIO_PATH(d)[0] )
			continue;
		carpetas[d].read((std::string(DIR_SCENARIO_PATH(d)) + "*.SCN").c_str(), 1);
		for( int i = 1; i <= carpetas[d].size(); i++ )
		{
			ScenInfo e;
			char textos[FilePath::MAX_FILE_PATH+1];
			memset(&e, 0, sizeof(e));
			e.file_name = carpetas[d][i]->name;
			e.dir_id = d;
			misc.change_file_ext(textos, e.file_name, "SCT");
			String ruta;
			ruta  = DIR_SCENARIO_PATH(d);
			ruta += textos;
			FileTxt archivo(ruta);
			archivo.read_line(e.scen_name, ScenInfo::SCEN_NAME_LEN);
			archivo.get_token();		// "Difficulty:"
			e.goal_difficulty = (short) archivo.get_num();
			archivo.get_token();		// "Bonus:"
			e.goal_score_bonus = (short) archivo.get_num();
			e.play_status = int(playerStats.get_scenario_play_status(e.file_name));
			todos.push_back(e);
		}
	}
	qsort(todos.data(), todos.size(), sizeof(ScenInfo), [](const void *a, const void *b) { return ((ScenInfo *) a)->goal_difficulty - ((ScenInfo *) b)->goal_difficulty; });
	return todos;
}

static std::string ruta_de(const ScenInfo &e)
{
	return std::string(DIR_SCENARIO_PATH(int(e.dir_id))) + e.file_name;
}

static std::string texto_del_3d(const std::string &cual, int pagina, const char *del_2d);

// Lo que dice de qué se trata: como lo lee Game::select_scenario, que así es como está en los catálogos. Si en el 3D es otra cosa, sigue lo del 2D
static std::string descripcion_de(const ScenInfo &e)
{
	std::string ruta = ruta_de(e);
	File archivo;
	if( !archivo.file_open((ruta.substr(0, ruta.size()-3) + "SCT").c_str(), 0) )
		return "";
	int largo = archivo.file_size();
	std::vector<char> texto(largo+8);
	FileTxt lector(&archivo, largo);
	for( int i = 0; i < 4; i++ )		// el nombre, la dificultad, los puntos y una raya
		lector.next_line();
	lector.read_paragraph(texto.data(), largo);
	std::string del_2d = texto_limpio(_(texto.data())), dice = texto_del_3d(ruta, 0, texto.data());
	return dice == del_2d ? dice : dice + "\t" + del_2d;
}

// Ver SimApi::escenarios
std::string escenarios_de(const char *cual)
{
	Directory carpetas[MAX_SCENARIO_PATH];
	std::string s;
	for( const ScenInfo &e : buscar_escenarios(carpetas) )
		if( *cual && ruta_de(e) == cual )
			return descripcion_de(e);
		else if( !*cual )
			s += ruta_de(e) + "\t" + texto_limpio(_(e.scen_name)) + "\t" + std::to_string(e.goal_difficulty) + "\t" + std::to_string(e.goal_score_bonus) + "\t"
				+ std::to_string(e.play_status) + "\n";
	return s;
}

// Las dos cosas del escenario que no están en su partida. Falso si no es uno de la lista
static bool datos_del_escenario(const std::string &cual, int &dificultad, int &puntos)
{
	Directory carpetas[MAX_SCENARIO_PATH];
	for( const ScenInfo &e : buscar_escenarios(carpetas) )
		if( ruta_de(e) == cual )
		{
			dificultad = e.goal_difficulty;
			puntos = e.goal_score_bonus;
			return true;
		}
	return false;
}

bool es_escenario(const std::string &cual)
{
	int nada;
	return datos_del_escenario(cual, nada, nada);
}

// Las guaridas de una partida de otra versión: "fix firm_build_id problem", en init_scenario_var() y en Tutor::run()
static void corregir_guaridas()
{
	for( int i = firm_array.size(); i > 0; i-- )
		if( !firm_array.is_deleted(i) && firm_array[i]->firm_id == FIRM_MONSTER )
			firm_array[i]->firm_build_id = firm_res[FIRM_MONSTER]->get_build_id(monster_res[((FirmMonster *) firm_array[i])->monster_id]->firm_build_code);
}

// Las opciones avanzadas de esa carpeta, si el jugador no las apagó. No hace falta reponer las suyas: arrancar_sistema() las lee de nuevo cada vez
static void opciones_de_la_carpeta(const std::string &carpeta)
{
	if( config_adv.scenario_config )
		config_adv.load(&(carpeta + "config.txt")[0]);
}

// Game::run_scenario, con el archivo ya cargado, y su init_scenario_var()
void escenario_empezar(const std::string &cual, const std::string &jugador)
{
	int dificultad = 0, puntos = 0;

	datos_del_escenario(cual, dificultad, puntos);
	opciones_de_la_carpeta(cual.substr(0, cual.rfind('/')+1));

	config.king_undie_flag = config.disable_ai_flag = config.fast_build = config.show_ai_info = config.show_all_unit_icon = config.show_unit_path = 0;
	sys.set_speed(config_adv.game_load_default_frame_speed, COMMAND_AUTO);
	info.goal_deadline = date.julian(date.year(info.game_date)+config.goal_year_limit, date.month(info.game_date), date.day(info.game_date));
	info.goal_difficulty = dificultad;
	info.goal_score_bonus = puntos;
	info.total_play_time = 0;

	Nation *reino = ~nation_array;		// las cuentas y las estadísticas, de cero
	reino->cheat_enabled_flag = 0;
	memset(&reino->cur_year_profit, 0, (char *) reino->relation_array - (char *) &reino->cur_year_profit);
	memset(&reino->enemy_soldier_killed, 0, (char *) &reino->own_firm_destroyed - (char *) &reino->enemy_soldier_killed + sizeof(reino->own_firm_destroyed));
	nation_array.update_statistic();

	saved_view.map_mode = saved_view.power_mode = 0;
	news_array.reset();
	corregir_guaridas();

	reino->nation_name_id = -nation_array.player_recno;
	nation_array.set_human_name(nation_array.player_recno, const_cast<char *>(jugador.c_str()));
	strcpy(config.player_name, jugador.c_str());

	// load_game() deja acá el nombre que el escenario tenía adentro, y al ganar hace falta el de la lista. Como en el 2D
	misc.extract_file_name(scenario_file_name, cual.c_str());
	playerStats.set_scenario_play_status(scenario_file_name, nsPlayerStats::PlayStatus::PLAYED);
}

// La imagen del cartel de ese puesto de la lista, sin su título. Vacía si no hay
std::string escenario_foto(int cual)
{
	Directory carpetas[MAX_SCENARIO_PATH];
	std::vector<ScenInfo> todos = buscar_escenarios(carpetas);
	if( cual < 1 || cual > int(todos.size()) )
		return "";
	std::string ruta = ruta_de(todos[cual-1]);
	return ruta.substr(0, ruta.size()-3) + "SCP";
}

// ------------------------------------------------------------------ las lecciones

struct Pagina
{
	std::string boton;		// el código del botón que muestra, o nada
	std::string texto;		// en inglés, como está en los catálogos
};

// Tutor::load_tutor_info
static const std::vector<TutorInfo> &lecciones()
{
	static std::vector<TutorInfo> todas;
	if( todas.empty() )
	{
		Database archivo(DIR_RES "TUT_LIST.RES", 1);
		for( int i = 1; i <= archivo.rec_count(); i++ )
		{
			TutorRec *r = (TutorRec *) archivo.read(i);
			TutorInfo l;
			memset(&l, 0, sizeof(l));
			misc.rtrim_fld(l.code, r->code, r->CODE_LEN);
			misc.rtrim_fld(l.des, r->des, r->DES_LEN);
			todas.push_back(l);
		}
	}
	return todas;
}

static int cual_leccion(const std::string &codigo)		// desde 1; 0 si no está
{
	for( size_t i = 0; i < lecciones().size(); i++ )
		if( codigo == lecciones()[i].code )
			return i+1;
	return 0;
}

// Tutor::load
static std::vector<Pagina> paginas_de(const std::string &codigo)
{
	static ResourceIdx archivo;
	std::vector<Pagina> todas;
	int largo;

	if( !archivo.init_flag )
		archivo.init(DIR_RES "TUT_TEXT.RES", 0);
	File *suyo = cual_leccion(codigo) ? archivo.get_file(codigo.c_str(), largo) : NULL;
	if( !suyo )
		return todas;
	FileTxt lector(suyo, largo);
	std::vector<char> texto(largo+8);
	lector.next_line();		// dos de título, que no se muestran
	lector.next_line();
	while( !lector.is_eof() )
	{
		char *palabra = lector.get_token(0);		// sin pasarla
		if( !palabra )
			break;
		Pagina p;
		if( !strcasecmp(palabra, "Button") )
		{
			lector.get_token(1);
			p.boton = std::string(lector.get_token(1)).substr(0, TutorTextBlock::BUTTON_CODE_LEN);
		}
		lector.read_paragraph(texto.data(), largo);
		p.texto = texto.data();
		todas.push_back(p);
		lector.next_line();
	}
	return todas;
}

// Tutor::get_intro
static std::string de_que_trata_la_leccion(const std::string &codigo)
{
	static ResourceIdx archivo;
	int largo;

	if( !archivo.init_flag )
		archivo.init(DIR_RES "TUT_INTR.RES", 0);
	File *suyo = cual_leccion(codigo) ? archivo.get_file(codigo.c_str(), largo) : NULL;
	if( !suyo )
		return "";
	FileTxt lector(suyo, largo);
	std::vector<char> texto(largo+8);
	lector.read_paragraph(texto.data(), largo);
	return texto_limpio(_(texto.data()));
}

// Ver SimApi::lecciones
std::string lecciones_de(const char *cual)
{
	std::string s;
	if( *cual )
		return de_que_trata_la_leccion(cual);
	for( const TutorInfo &l : lecciones() )
		s += std::string(l.code) + "\t" + texto_limpio(_(l.des)) + "\n";
	return s;
}

// Las páginas de las lecciones, y las descripciones de los escenarios, que hablan de la pantalla del 2D, donde en el 3D es de otra manera: lo mismo, con lo
// de acá. Las demás dicen lo del 2D
static const struct PaginaDel3D
{
	const char *cual;		// la lección, o el escenario
	int pagina;				// 0 en un escenario
	const char *texto;		// NULL: el del 2D
	const char *boton;		// el que muestra: NULL, el del 2D; "", ninguno, porque en el 3D no hay tal botón
} en_el_3d[] =
{
	{ "1BAS_MIL", 3, N_("While playing the game, try holding your cursor over any button or icon for a few seconds. This will bring up a tooltip, describing the button's or "
		"icon's function."), NULL },
	{ "1BAS_MIL", 7, N_("These Soldiers will be drawn from your first Village, where they are now working their fields as Peasants. Click on your Village."), NULL },
	{ "1BAS_MIL", 9, N_("You want to Recruit eight of these Peasants to serve as Soldiers under the King's command. You should therefore Click eight times on the Recruit Tile "
		"at the top left of the Village Control Area."), NULL },
	{ "1BAS_MIL", 13, N_("You must also be careful to leave enough Peasants in the field, because it is they who grow the food. You can see how much food you have by looking "
		"at the number to the right of the bread icon, at the top left of your screen."), NULL },
	{ "1BAS_MIL", 15, N_("Now that the eight Peasants have been selected, order them into the Fort to begin their training. Right-Click on the Fort."), NULL },
	{ "1BAS_MIL", 24, N_("Now that the Troops are no longer selected, Double-Click on any Soldier of your Troop."), NULL },
	{ "1BAS_MIL", 26, N_("If you wish to select a single soldier, you should Click only once on him. You may then direct him anywhere by himself. He will still remain a member "
		"of that Troop, unless he is sent into a Fort."), NULL },
	{ "1BAS_MIL", 28, N_("To order it to disengage from all activity and move to the selected area, Double-Click on that area with your Right mouse button."), NULL },
	{ "1BAS_MIL", 32, N_("If you wish to review a lesson from within any game, Click on the Menu Button at the top right of your screen and then Click on the Training Button.  "
		"Then select the lesson you want to review.  When you Click on the Start Button, the lesson will begin in a game of its own. Save your present game "
		"first, if you wish to return to it."), NULL },
	{ "2BAS_ECO", 6, N_("Each Click on the Mining option will train one Miner. If you wish to train more, Click on it once for each of the Miners you want. The number to its "
		"right shows how many are left to train, and a Right-Click takes one away."), NULL },
	{ "2BAS_ECO", 9, N_("You will now see the shape of the Mine under your cursor. It moves with it over the land."), NULL },
	{ "2BAS_ECO", 10, N_("It will be green when it is over a Natural Resource, yellow when there is nothing to extract there, and red when it is over an area where nothing can "
		"be built."), NULL },
	{ "2BAS_ECO", 11, N_("Click your mouse once when the shape is green and is over the Natural Resource image."), NULL },
	{ "2BAS_ECO", 20, N_("You will now see the shape of the Factory under your cursor. It is green where the Factory can be built, and red where it cannot."), NULL },
	{ "2BAS_ECO", 21, N_("Click your mouse when the shape is green and when there are Linking Lines between it, your Mine and your Village."), NULL },
	{ "2BAS_ECO", 25, N_("Another thing you can do is to close the Link between the Village and the Factory. Select the Factory and Click on the chain icon on the line between "
		"them. If you close the Link, the chain will be shown broken. This will prevent any Peasants from volunteering for work in the Factory."), NULL },
	{ "2BAS_ECO", 33, N_("You will see the shape of the Market under your cursor. It is green where the Market can be built, and red where it cannot."), NULL },
	{ "2BAS_ECO", 34, N_("Click your mouse when the shape is green and when there are Linking Lines between it, your Factory and your Village."), NULL },
	{ "2BAS_ECO", 38, N_("Every building can hold one Construction Worker. When inside a building, a Construction Worker will repair the building unless it is under attack. To "
		"take a Construction Worker out of the building, first select the building and then Click on the Send Builder Out Tile."), NULL },
	{ "2BAS_ECO", 45, N_("A more systematic way of collecting taxes from your people is to Click on the Automatic Tile, to the right of the Tax Tile. This will bring up a "
		"selection of buttons. Clicking on one of the numbers under This Village Only will collect tax from that Village whenever its Loyalty Level reaches "
		"the number on the button."), NULL },
	{ "2BAS_ECO", 46, N_("If you wish to collect tax from all your Villages in the same way, Click on one of the numbers under All Your Villages instead. You will then collect "
		"tax from all of your present and future Villages whenever their Loyalty Level reaches this number."), NULL },
	{ "2B_TRADE", 3, N_("To make a trade treaty, you must either press the F1 key on your keyboard or else Click on the Kingdoms icon, a crown at the top right of your screen."), NULL },
	{ "2B_TRADE", 10, N_("You're not the only Kingdom that can initiate a treaty proposal. If another Kingdom does so, you will see their message at the top left of the main "
		"screen."), NULL },
	{ "2B_TRADE", 11, N_("If you want to reply to this message, Click on either Accept or Reject, right below it."), NULL },
	{ "2B_TRADE", 20, N_("To do that, Click on the Set Stop Button of the second stop, and then Click on a Market in a Kingdom you've established a treaty with. Your cursor "
		"will show a flag wherever your Caravan can stop."), NULL },
	{ "2B_TRADE", 35, N_("If you wish to clear a stop from one of the stops you've chosen, Click on the Remove Button for that stop. The stop will be cleared, and ready for "
		"you to set to another stop. You may, alternately, set a new stop on top of the old one.  The old one will be replaced with the new."), NULL },
	{ "2B_TRADE", 37, N_("If you go to war against a Kingdom you've established a trade treaty with, the treaty will automatically be terminated. You may also terminate a "
		"trade treaty at any time by Clicking on the \"Terminate our trade treaty\" option, under the Diplomacy Button of the Kingdoms page."), NULL },
	{ "2B_TRADE", 41, N_("Click on the Set Stop Button of the first stop, and then Click on the Mine. As you can see, your Caravan has begun to move towards the Mine."), NULL },
	{ "2B_TRADE", 43, N_("Because the Factory is beyond direct Linking distance with the Mine, you may have to set the production there manually, to match the Mine's Raw "
		"Materials.  Do this by Clicking on the Change Production Tile and then on the product that matches the incoming Raw Material."), NULL },
	{ "LOYALTY", 10, N_("The loyalty levels of your people, in villages and out, can be greatly affected by the reputation of your Kingdom. You can see your Kingdom's "
		"reputation to the right of the shield icon, at the top left of your screen."), NULL },
	{ "7MERCENA", 5, N_("If you choose to hire a particular Mercenary, just Click on him. When you do, the Mercenary will exit the Inn and wait for your further commands."), "" },
	{ "SPYING", 5, N_("Above the color choices you will see the Announce Change of Color Tile. While it is not lit, changing the color of your Spy's cloak will be done "
		"secretly."), NULL },
	{ "SPYING", 6, N_("If you Click on this Tile it will light up. While it is lit, the changing of a Spy's color will notify the Kingdom of that color that a person from "
		"your Kingdom has betrayed you and joined them."), NULL },
	{ "SPYING", 7, N_("To infiltrate a Foreign or Independent Village with your Spy, you must click on the Settle Button while your Spy is selected, and then click on the "
		"targeted Village. Your Spy will now travel to and infiltrate the targeted Village."), NULL },
	{ "SPYING", 8, N_("Once your Spy has settled in a Village, he will have several new options available to him. Once you select a Village you've infiltrated with your "
		"Spy, you will see the Spy Menu Tile on the right. Click on this Tile to bring up your Spy's options."), "SPYMENU" },
	{ "SPYING", 9, N_("In a Village a Spy will have but two choices: Sleeping or Sowing Dissent. The default task is Sleeping. To toggle from Sleeping to Sowing Dissent, "
		"Click the Spy's Task Tile."), "SPYCHACT" },
	{ "SPYING", 20, N_("In the Spy Menu, you will now see different monetary amounts under Offer Bribe. Click on the amount you wish to offer to the enemy unit. If he "
		"accepts the bribe, he will become yours and, like your first Spy, will slowly increase his Skill Level."), "" },
	{ "SPYING", 21, N_("If you wish to steal Information, Click on one of the subjects listed in the Spy Menu; they're the same as the subjects of the icons at the top right "
		"of your screen."), "" },
	{ "SPYING", 25, N_("A Spy in a Fort or a Seat of Power will be able to attempt an assassination on the enemy commander, be he General or King. To do this, Click on the "
		"building, then on the Spy Menu Tile and then on the Assassinate Button. You do not need to select the enemy target as the commander is the only "
		"possible one."), NULL },
	{ "10CAPTUR", 4, N_("If you have an Independent Village selected, press the Tab key on your keyboard, or Shift and Tab together to go back. This will cycle you through "
		"all of the Independent Villages in the world."), NULL },
	{ "10CAPTUR", 5, N_("You can judge the nationality of the Villagers by the name at the far left of the row. You will also be able to distinguish them by the style of "
		"houses in the Village."), NULL },
	{ "3RESEARC", 12, N_("To view your research progress and your current technological level quickly, Click on the Technology icon, a flask at the top right of your screen, "
		"or press the F6 key on your keyboard."), NULL },
	{ "4WEAPONS", 6, N_("Now Click on a Weapon or Weapons once for each one you wish to build. The number to the right of a Weapon shows how many are left to make, and a "
		"Right-Click takes one away. If you hold down the Shift key, each Click counts for ten."), NULL },
	{ "4WEAPONS", 12, N_("Now, with a Cannon, Catapult, Spitfire or flaming arrow (Egyptian), target and attack a Porcupine. To do so, first select any other weapon. Then, "
		"while holding down the Shift key on your keyboard, Right-Click on a Porcupine."), NULL },
	{ "5BAS_NAV", 1, N_("Before you can build a single Ship, you must build a Harbor. Harbors may be built only in certain places along coastal areas. Only Construction units "
		"or your King can build Harbors. When selecting a site to build a Harbor, make sure that the shape under your cursor is green before you Click your "
		"mouse."), NULL },
	{ "5BAS_NAV", 6, N_("Each Ship in the Harbor registry has a Tile of its own. To move the Ship out of your Harbor, Click on it."), NULL },
	{ "5BAS_NAV", 12, N_("If you wish to unload a single unit, first move the Transport onto the shore and then Click on the picture of the unit you wish to disembark. That "
		"unit will then exit the Transport and stand on the shore."), NULL },
	{ "6SEATRAD", 8, N_("If you have selected a Caravel or a Galleon, you will see two things inside the Ship: its Units and its Goods."), NULL },
	{ "6SEATRAD", 9, N_("For trading purposes, you will need to look at the stops and, below them, at the Goods."), NULL },
	{ "6SEATRAD", 11, N_("When you Click on one of the Ship's Set Stop Buttons, your cursor will show a flag wherever the Ship can stop. Click on the first Harbor."), NULL },
	{ "6SEATRAD", 17, N_("When a Galleon or Caravel is selected, you will notice the Follow the Trade Route Button. It is lit from the start. If you Click on this button it "
		"will go out."), NULL },
	{ "6SEATRAD", 18, N_("While the button is lit, the Ship will continue to ply its trade route. If at any time you wish to regain total control over that Ship, you must "
		"Click on the button, so that it goes out."), NULL },
	{ "6SEATRAD", 19, N_("While the button is not lit, you can use the Ship for other purposes, such as transporting Soldiers or for war at sea.  Once those tasks are "
		"finished, Click on the button to light it again. Your Ship will then immediately return to its existing trading route."), NULL },
	{ "9SEATPOW", 5, N_("You will know your units' prayers have reached the desired level when you see the golden bar with the name of the Greater Being filled to 100%. Now "
		"you can Invoke the Greater Being at his full strength and power, by Clicking on the Invoke Tile."), NULL },
	{ "SCENARIO/7FOR7.SCN", 0, N_("You will begin this scenario with seven generals, each of a different nationality. They all possess the highest fighting and leadership skills. It is "
		"up to you to make the best use of these skills in your race to achieve a total score of 1,000. You may check up on your total score in the middle "
		"section of the Ranking Scroll (F8). To check on the score of other Kingdoms, click on their names in the top section. A reminder of your goal will be "
		"displayed to the right of the score. "), NULL },
	{ "SCENARIO/ERADICAT.SCN", 0, N_("Your world is overrun with Fryhtans and your kingdom, as well as the others, are weak and almost helpless. You must ally with these other Kingdoms "
		"and wipe out every last Fryhtan. After they have all been destroyed, victory will go to the kingdom with the highest Fryhtan Battling Score. You may "
		"check up on your Fryhtan Battling Score in the middle section of the Ranking Scroll (F8). To check on the score of other kingdoms, click on their "
		"names in the top section. A reminder of your goal will be displayed to the right of the score. "), NULL },
	{ "SCENARIO/H&M.SCN", 0, N_("Although you will begin this scenario with all technological advances, the Japanese Scroll of Power and a troop of extremely well-trained soldiers, "
		"you will have no peasants and control no villages. To win you must build a population of 700 within 20 years and, of course, prevent other Kingdoms "
		"from doing the same. You may check up on your Population Score in the middle section of the Ranking Scroll (F8). To check on the Population Score of "
		"other Kingdoms, click on their names in the top section. A reminder of your goal will be displayed to the right of the score. "), NULL },
	{ "SCENARIO/INSULPOS.SCN", 0, N_("Your homeland is a small, underdeveloped land separated from the \"civilized\" mainland. Your goal is to rapidly catch up to and surpass the other "
		"kingdoms before they can overwhelm you with their decadent ways. Achieve an economic score of 600 within 25 years (and before any other kingdom) and "
		"you shall be victorious. You will also win if you can destroy every other kingdom by this time. You may check up on your Economic Score in the middle "
		"section of the Ranking Scroll (F8). To check on the Economic Score of other kingdoms, click on their names in the top section. A reminder of your "
		"goal will be displayed to the right of the score. "), NULL },
	{ "SCENARIO/IRONFIST.SCN", 0, N_("You have built your large empire through treachery and bloody conquest. Your reputation has reached rock bottom and your people are beginning to tire "
		"of your rule. Will you succeed in changing your ways and finding a way to deal with this crisis or will you go on as before and suffer the "
		"consequences? Your goal is to reach a total score of 1,000 before any other kingdom. You may check up on your Total Score in the middle section of "
		"the Ranking Scroll (F8). To check on the Total Score of other kingdoms, click on their names in the top section. A reminder of your goal will be "
		"displayed to the right of the score. Destroying all of the other kingdoms will also ensure your victory. "), NULL },
	{ "SCENARIO/NOTLOST.SCN", 0, N_("Your armies have just suffered crushing defeat in battle.  Only your King remains alive.  Although the situation is desperate, your extensive "
		"treasure is well hidden and with it you may eventually be able to exact your revenge. You will have 20 years in which to raise your population to "
		"500.  You must do this before any other kingdom. You may check up on your Population Score in the middle section of the Ranking Scroll (F8). To check "
		"on the Population Score of other kingdoms, click on their names in the top section. A reminder of your goal will be displayed to the right of the "
		"score. Victory will also come with the total defeat of other kingdoms within the allotted time period. "), NULL },
	{ "SCENARIO/VIKBLITZ.SCN", 0, N_("You will have five and twenty things in this scenario: Five forts filled with the best Viking berserkers and 20 years in which to conquer the world. "
		"If you can reach a population of 500 you shall also be victorious. You may check up on your Population Score in the middle section of the Ranking "
		"Scroll (F8). To check on the Population Score of other kingdoms, click on their names in the top section. A reminder of your goal will be displayed "
		"to the right of the score. "), NULL },
	{ "SCENARI2/SCN_02.SCN", 0, N_("Use the vast deposits of natural resources near your village to build a powerful economic base. With this economic wealth you should be able to build "
		"a population of 100 before any other kingdom. You may check up on your population under the Ranking Scroll (F8). To check on the population of other "
		"Kingdoms, click on their names in the top section. A reminder of your goal will be displayed to the right of the score. "), NULL },
	{ "SCENARI2/SCN_03.SCN", 0, N_("You find yourself in a land rich with natural resources.  Make good use of the world's bounty to fill your treasury and raise your Kingdom's economic "
		"score to 200. This must be done within the space of five years. You may check up on your economic score under the Ranking Scroll (F8). To check on "
		"the economic score of other Kingdoms, click on their names in the top section. A reminder of your goal will be displayed to the right of the score. "), NULL },
};

static const PaginaDel3D *pagina_del_3d(const std::string &codigo, int pagina)
{
	for( const PaginaDel3D &q : en_el_3d )
		if( codigo == q.cual && pagina == q.pagina )
			return &q;
	return NULL;
}

// Lo que se muestra de uno de esos textos. En un idioma que todavía no lo tiene, mejor el del 2D que uno en inglés
static std::string texto_del_3d(const std::string &cual, int pagina, const char *del_2d)
{
	const PaginaDel3D *q = pagina_del_3d(cual, pagina);
	bool esta = q && q->texto && (strcmp(_(q->texto), q->texto) || !strcmp(_(del_2d), del_2d));
	return texto_limpio(_(esta ? q->texto : del_2d));
}

static std::string en_un_renglon(std::string s)
{
	std::replace(s.begin(), s.end(), '\n', '\v');
	return s;
}

// Ver SimApi::paginas
std::string paginas_en_texto(const char *cual)
{
	std::string s;
	int n = 0;
	for( const Pagina &p : paginas_de(cual) )
	{
		const PaginaDel3D *q = pagina_del_3d(cual, ++n);
		std::string del_2d = en_un_renglon(texto_limpio(_(p.texto.c_str()))), texto = en_un_renglon(texto_del_3d(cual, n, p.texto.c_str()));
		std::string boton = q && q->boton ? q->boton : p.boton;
		s += boton + "\t" + (boton.empty() ? "" : nombre_del_boton(boton.c_str())) + "\t" + texto;
		if( texto != del_2d || boton != p.boton )
			s += "\t" + p.boton + "\t" + del_2d;
		s += "\n";
	}
	return s;
}

std::string boton_de_la_pagina(int leccion, int pagina)
{
	if( leccion < 1 || leccion > int(lecciones().size()) )
		return "";
	std::vector<Pagina> todas = paginas_de(lecciones()[leccion-1].code);
	if( const PaginaDel3D *q = pagina_del_3d(lecciones()[leccion-1].code, pagina) )
		if( q->boton )
			return q->boton;
	return pagina >= 1 && pagina <= int(todas.size()) ? todas[pagina-1].boton : "";
}

std::string leccion_codigo(int cual)		// "" si no hay
{
	return cual >= 1 && cual <= int(lecciones().size()) ? lecciones()[cual-1].code : "";
}

// Dónde está la partida de esa lección. Vacía si no es una. Si falta el archivo, el 2D abre STANDARD.TUT, que no viene con el juego
std::string leccion_partida(const std::string &codigo)
{
	return cual_leccion(codigo) ? DIR_TUTORIAL + codigo + ".TUT" : "";
}

// Tutor::run, con el archivo ya cargado. No cambia el nombre ni las opciones que trae
void leccion_empezar(const std::string &codigo)
{
	misc.extract_file_name(scenario_file_name, leccion_partida(codigo).c_str());
	corregir_guaridas();
	sys.set_speed(config_adv.game_load_default_frame_speed, COMMAND_AUTO);
	saved_view.cur_tutor_id = cual_leccion(codigo);
	saved_view.cur_text_block_id = 1;
	game.game_mode = GAME_TUTORIAL;		// no es sólo de la pantalla: la computadora juega distinto en una lección
	opciones_de_la_carpeta(DIR_TUTORIAL);
}

// Cuál está en marcha, y en qué página va. Vale también para una guardada en medio de una lección, en el 2D o acá
int leccion_en_marcha(int32_t *pagina)
{
	int cual = game.game_mode == GAME_TUTORIAL ? saved_view.cur_tutor_id : 0;
	if( cual < 1 || cual > int(lecciones().size()) )
		return *pagina = 0;
	*pagina = saved_view.cur_text_block_id;
	return cual;
}

void leccion_pagina(int cual)
{
	int32_t nada;
	int leccion = leccion_en_marcha(&nada);
	if( leccion && cual >= 1 && cual <= int(paginas_de(lecciones()[leccion-1].code).size()) )
		saved_view.cur_text_block_id = cual;
}
