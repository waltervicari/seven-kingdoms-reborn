// Todo lo que se lee en la interfaz del 3D y no sale de la partida: rótulos, botones, ayudas y motivos. GPL-3.0-or-later.
//
// El frente 3D no lleva ningún texto escrito: pide cada uno por su nombre, texto("pausa"), o con nombre() y rotulo(). Lo que
// el 2D ya dice se pide con el mismo mensaje, así llega traducido; lo nuevo va en inglés y su traducción, en
// docs/textos-nuevos/. herramientas/sumar_textos.py lee este archivo para armar la plantilla de los catálogos.
#include "interno.h"

#include <ALL.h>
#include <ArtLabel.h>
#include <gettext.h>
#include <ConfigAdv.h>
#include <OCONFIG.h>
#include <ODATE.h>
#include <OENCYTXT.h>
#include <OFIRMALL.h>
#include <OGAME.h>
#include <OGODRES.h>
#include <OHELP.h>
#include <OINFO.h>
#include <OMISC.h>
#include <ONATION.h>
#include <OSKILL.h>
#include <ORACERES.h>
#include <OSPY.h>
#include <OTECHRES.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OUNITRES.h>

#include <algorithm>
#include <stdio.h>
#include <string.h>

#define NC_(contexto, texto)	contexto, texto

static const struct { const char *nombre, *contexto, *ingles; } textos[] =
{
	// el menú
	{ "un_jugador", NULL, N_("Single Player") },
	{ "multijugador", NULL, N_("Multi-Player") },
	{ "sin_multijugador", NULL, N_("Multiplayer is not available in this version yet.") },
	// TRANSLATORS: Shown during a network game when the computers no longer agree about it.
	{ "red_distinta", NULL, N_("The game is no longer the same on every computer.") },
	{ "red_nueva", NULL, N_("New Multi-Player Game") },
	{ "red_crear", NULL, N_("Create") },
	{ "red_unirse", NULL, N_("Join") },
	{ "red_nombre_partida", NULL, N_("Session Name:") },
	{ "red_clave", NULL, N_("Password:") },
	{ "red_pide_clave", NULL, N_("Enter the game's password:") },
	{ "red_direccion", NULL, N_("Enter the game's address:") },
	{ "red_partidas", NULL, N_("Available Games") },
	{ "red_conectando", NULL, N_("Attempting to connect") },
	{ "red_llena", NULL, N_("The game you tried to join is currently full.") },
	{ "red_mensajes", NULL, N_("Messages:") },
	{ "red_listo", NULL, N_("Ready") },
	{ "red_local", NULL, N_("On your local network") },
	{ "red_por_internet", NULL, N_("Over the Internet") },
	{ "red_ver_partidas", NULL, N_("See the games") },
	{ "red_mirar", NULL, N_("Watch") },
	{ "red_dejar_mirar", NULL, N_("Others can watch it, two minutes behind") },
	{ "red_dejar_abierta", NULL, N_("Leave it open: others can join during the game") },
	{ "red_se_entra", NULL, N_("In progress, you can join") },
	{ "red_va_a_surgir", NULL, N_("Your kingdom will arise in a free place on the map.") },
	{ "red_surge_despues", NULL, N_("The game is paused. Your kingdom will arise when it resumes.") },
	{ "red_velocidad_cambia", NULL, N_("The speed can be changed during the game") },
	{ "red_velocidad_lenta", NULL, N_("Slowest: %d") },
	{ "red_velocidad_rapida", NULL, N_("Fastest: %d") },
	{ "red_velocidad_una", NULL, N_("Speed: %d") },
	{ "red_velocidad_entre", NULL, N_("Speed: from %d to %d") },
	{ "red_velocidad_fija", NULL, N_("Speed: %d, fixed") },
	{ "red_velocidad_puso", NULL, N_("%s set the game speed to %d.") },
	{ "red_velocidad_paro", NULL, N_("%s paused the game.") },
	{ "red_velocidad_siguio", NULL, N_("%s resumed the game.") },
	{ "red_velocidad_no", NULL, N_("The speed of this game cannot be changed.") },
	{ "red_velocidad_fuera", NULL, N_("In this game, the speed goes from %d to %d.") },
	{ "red_mirar_atraso", NULL, N_("Games are watched two minutes behind. This one will start shortly...") },
	{ "red_nadie", NULL, N_("There are no games right now. Create the first one.") },
	{ "red_espera_gente", NULL, N_("Waiting for players") },
	{ "red_hace", NULL, N_("Being played: %d min") },
	{ "red_otra_version", NULL, N_("Another version") },
	{ "red_no_se_mira", NULL, N_("Cannot be watched") },
	{ "red_sin_servidor", NULL, N_("The game server cannot be reached. Check your Internet connection and try again.") },
	{ "red_volviendo", NULL, N_("The connection was lost. Reconnecting...") },
	{ "red_poniendo_al_dia", NULL, N_("Catching up with the game...") },
	{ "red_no_ocupado", NULL, N_("The server did not accept it. Try again.") },
	{ "red_no_hoy", NULL, N_("The game server has reached its limit for today. Try again tomorrow, or play on your local network.") },
	{ "red_no_muchas", NULL, N_("There are too many games right now. Try again later.") },
	{ "red_no_esta", NULL, N_("That game is no longer there.") },
	{ "red_no_version", NULL, N_("That game uses another version of Seven Kingdoms Reborn.") },
	{ "red_no_clave", NULL, N_("That is not the password.") },
	{ "red_no_espera", NULL, N_("Too many wrong passwords. Wait a minute and try again.") },
	{ "red_no_empezo", NULL, N_("That game has already started.") },
	{ "volver_a_la_sala", NULL, N_("Return") },
	{ "creditos", NULL, N_("Credits") },
	{ "modernizacion", NC_("Credits", "Modernization of the Game") },
	{ "derechos", NULL, N_("Copyright 1997/98 Trevor Chan & Enlight Software") },
	{ "guardar_encima", NULL, N_("Save") },
	{ "espacio_vacio", NULL, N_("Empty Game Slot") },
	{ "archivo", NULL, N_("File Name") },
	{ "fecha_del_archivo", NULL, N_("File Date") },
	{ "fecha_del_juego", NULL, N_("Game Date") },
	{ "rotulo_y_valor", NC_("Label and value", "%s : %s") },
	{ "al_menu_principal", NULL, N_("Quit to Main Menu") },
	{ "pregunta_al_menu", NULL, N_("Do you really want to quit to the Main Menu?") },
	{ "salir_del_juego", NULL, N_("Quit to Windows") },
	{ "cerrar_opciones", NULL, N_("Return") },
	{ "nueva", NULL, N_("New Game") },
	{ "cargar", NULL, N_("Load Game") },
	{ "guardar", NULL, N_("Save Game") },
	{ "guardar_nueva", NULL, N_("Save New") },
	{ "pisar", NULL, N_("Overwrite the existing saved game?") },
	{ "guardada", NULL, N_("The current game has been saved to %s.") },
	{ "vista_clasica", NULL, N_("Classic View") },
	{ "clasica_abriendo", NULL, N_("Opening the original graphics...") },
	{ "clasica_abierta", NULL, N_("The game is open with the original graphics. Close that window to go on here.") },
	{ "clasica_en_otra", NULL, N_("This game is already open with the original graphics, from another window of Seven Kingdoms. It goes on there.") },
	{ "clasica_no_abrio", NULL, N_("The original graphics could not be opened. The game goes on here.") },
	{ "clasica_se_corto", NULL, N_("The original graphics closed unexpectedly. The game goes on from the last time it was saved.") },
	{ "clasica_se_corto_ida", NULL, N_("The original graphics closed unexpectedly. The game goes on as it was when they were opened.") },
	{ "clasica_se_corto_nada", NULL, N_("The original graphics closed unexpectedly, and no game could be recovered.") },
	{ "clasica_vino_mala", NULL, N_("The game that came back from the original graphics is damaged. It goes on from the last time it was saved automatically.") },
	{ "clasica_vino_mala_ida", NULL, N_("The game that came back from the original graphics is damaged. It goes on as it was when they were opened.") },
	{ "clasica_vino_mala_nada", NULL, N_("The game that came back from the original graphics is damaged and cannot be opened.") },
	{ "no_guardo", NULL, N_("Error writing saved game data") },
	{ "borrar", NULL, N_("Delete") },
	{ "borrar_partida", NULL, N_("This saved game will be deleted. Proceed?") },
	{ "no_borro", NULL, N_("Cannot delete this slot") },
	{ "demo", NULL, N_("Watch the Computer Play") },
	{ "ver_intro", NULL, N_("Watch the Intro") },
	{ "enciclopedia", NULL, N_("Encyclopedia") },
	{ "escenarios", NULL, N_("Scenario") },
	{ "lecciones", NULL, N_("Training") },
	{ "otra_leccion", NULL, N_("Next Training") },
	{ "dejar_leccion", NULL, N_("Quit Training") },
	{ "puntos_extra", NULL, N_("Score Bonus") },
	{ "salon", NULL, N_("Hall of Fame") },
	{ "salon_del_2d", NULL, N_("Original Game") },
	{ "en_el_salon", NULL, N_("This score is number %d in the Hall of Fame.") },
	{ "puntos", NULL, N_("Score") },
	{ "periodo", NULL, N_("Period") },
	{ "continuar", NULL, N_("Continue Game") },
	{ "retirarse", NULL, N_("Retire") },
	{ "salir", NULL, N_("Quit") },
	{ "idioma", NULL, N_("Language") },
	{ "menu", NULL, N_("Game Menu") },
	{ "menu_corto", NULL, N_("Menu") },
	{ "sonido", NC_("Credits", "Sound Effects") },
	{ "volumen_efectos", NULL, N_("Sound Effects Volume") },
	{ "volumen_musica", NULL, N_("Music Volume") },
	// las del 2D (OOPTMENU.cpp)
	{ "silencio", NC_("Options|Volume", "Silent") },
	{ "bajo", NC_("Options|Volume", "Low") },
	{ "alto", NC_("Options|Volume", "High") },
	{ "tocar_musica", NULL, N_("Play Music") },
	{ "ayuda", NULL, N_("Help") },
	{ "ayuda0", NC_("Options|Help", "None") },
	{ "ayuda1", NC_("Options|Help", "Brief") },
	{ "ayuda2", NC_("Options|Help", "Detailed") },
	{ "fondo_informes", NULL, N_("Reports Background") },
	{ "opaco", NC_("Options|Reports", "Opaque") },
	{ "transparente", NC_("Options|Reports", "Transparent") },
	{ "mostrar_noticias", NULL, N_("Display News") },
	{ "noticias_todas", NC_("Options|News", "All") },
	{ "noticias_importantes", NC_("Options|News", "Major") },
	{ "insignias", NULL, N_("Show Unit Identities") },
	{ "insignias_siempre", NC_("Options|Identities", "Always") },
	{ "insignias_al_apuntar", NC_("Options|Identities", "Under Cursor") },
	{ "parada", NC_("Options|Speed", "Paused") },
	{ "lenta", NC_("Options|Speed", "Low") },
	{ "rapida", NC_("Options|Speed", "High") },
	{ "velocidad_mapa", NULL, N_("Scrolling Speed") },
	{ "rutas", NULL, N_("Show Unit Paths") },
	{ "rutas1", NC_("Options|Paths", "Main Map") },
	{ "rutas3", NC_("Options|Paths", "Both") },
	{ "calidad", NULL, N_("Graphics Quality") },
	{ "calidad_automatica", NC_("Graphics Quality", "Automatic") },
	{ "calidad_maxima", NC_("Graphics Quality", "Maximum") },
	{ "calidad_alta", NC_("Graphics Quality", "High") },
	{ "calidad_media", NC_("Graphics Quality", "Medium") },
	{ "calidad_baja", NC_("Graphics Quality", "Low") },
	{ "pantalla_completa", NULL, N_("Full Screen") },
	{ "sangre", NC_("Options", "Blood") },
	{ "que_es_automatica", NULL, N_("Measures your PC and picks the best level for it.") },
	{ "que_es_maxima", NULL, N_("Thicker grass, soft shadows and reflections in the water. For the latest graphics cards.") },
	{ "que_es_alta", NULL, N_("Sharper image and shadows, and detail that reaches farther. For dedicated graphics cards.") },
	{ "que_es_media", NULL, N_("The balance between detail and smoothness. For recent integrated graphics.") },
	{ "que_es_baja", NULL, N_("The smoothest: less grass, and simpler shadows and water. For older PCs.") },
	{ "preparando_graficos", NULL, N_("Preparing the graphics for your PC...") },
	{ "midiendo", NULL, N_("Measuring your PC to choose the graphics quality...") },
	{ "opciones", NULL, N_("Options") },
	{ "teclado", NULL, N_("Keyboard") },
	{ "teclado_moderno", NC_("Keyboard", "Modern") },
	{ "teclado_clasico", NC_("Keyboard", "Classic") },
	{ "que_es_moderno", NULL, N_("W, A, S and D move the camera, and Q and E turn it.") },
	{ "que_es_clasico", NULL, N_("Every letter does what it did in the original game. The arrows move the camera.") },
	{ "camara", NC_("Keyboard", "Camera") },		// las partes de la hoja de las teclas, y lo que hace cada una
	{ "grupos", NC_("Keyboard", "Groups") },
	{ "ir_a", NC_("Keyboard", "Go to (again: the next one)") },
	{ "ordenes", NC_("Keyboard", "Orders") },
	{ "rendimiento", NULL, N_("Performance") },
	{ "cuadros_por_segundo", NULL, N_("Frames per second") },
	{ "el_mas_lento", NULL, N_("At the slowest moment") },
	{ "tarda_la_placa", NULL, N_("Graphics card, per frame") },
	{ "tarda_el_procesador", NULL, N_("Processor, per frame") },
	{ "tarda_la_partida", NULL, N_("Processor, per game step") },
	{ "resolucion", NULL, N_("Resolution") },
	{ "la_placa", NULL, N_("Graphics card") },
	{ "memoria_de_la_placa", NULL, N_("Graphics memory of the game") },
	{ "memoria_de_la_pc", NULL, N_("Memory in use on the PC") },
	{ "triangulos_dibujados", NULL, N_("Triangles drawn") },
	{ "rinde_de_sobra", NULL, N_("It runs smoothly, with room to spare: you can raise the graphics quality.") },
	{ "rinde_de_sobra_ya", NULL, N_("It runs smoothly, with room to spare.") },
	{ "rinde_justo", NULL, N_("It runs smoothly, but with little room to spare.") },
	{ "frena_la_placa", NULL, N_("The graphics card is holding it back: lower the graphics quality.") },
	{ "frena_el_procesador", NULL, N_("The processor is holding it back: lowering the graphics quality will hardly help.") },
	{ "juego", NC_("Keyboard", "Game") },
	{ "minimapa", NC_("Options|Paths", "World Map") },
	{ "mover", NC_("Keyboard", "Move") },
	{ "girar", NC_("Keyboard", "Turn") },
	{ "inclinar", NC_("Keyboard", "Tilt") },
	{ "angulo_de_siempre", NC_("Keyboard", "Original angle") },
	{ "acercar", NC_("Keyboard", "Zoom") },
	{ "cambiar_luz", NC_("Keyboard", "Change the light") },
	{ "soltar_mouse", NC_("Keyboard", "Let the mouse leave the window") },
	{ "armar_grupo", NC_("Keyboard", "Group the selected units") },
	{ "llamar_grupo", NC_("Keyboard", "Select a group") },
	{ "mouse", NC_("Keyboard", "Mouse") },
	{ "toda_la_tropa", NC_("Keyboard", "Select a whole troop") },
	{ "sumar_uno", NC_("Keyboard", "Add or remove one") },
	{ "marchar", NC_("Keyboard", "March without fighting back") },
	{ "punto_de_paso", NC_("Keyboard", "Add a stop on the way") },
	{ "detonar", NC_("Keyboard", "Blow up your own Porcupine") },
	{ "fuerte", NULL, N_("Fort") },
	{ "parecido", NC_("Keyboard", "The next or previous one of the same kind and kingdom") },
	{ "parecido_de_todos", NC_("Keyboard", "The same, from any kingdom") },
	{ "para_construir", NC_("Keyboard", "Build, train or research") },
	{ "para_salir", NC_("Keyboard", "Recruit, hire, send out or go back to the fort") },
	{ "para_asentar", NC_("Keyboard", "Found a village") },
	{ "para_dejar", NC_("Keyboard", "Sell the building or disband the units") },
	{ "para_la_cola", NC_("Keyboard", "In a list, one more or one less; with Shift, several") },
	{ "para_elegir", NC_("Keyboard", "Choose from a list") },
	{ "responder", NC_("Keyboard", "Reply to the oldest diplomatic message") },
	{ "informes", NC_("Keyboard", "Reports") },
	{ "mapa_terreno", NULL, N_("Terrain Map") },
	{ "mapa_reinos", NULL, N_("Kingdom Power Map") },
	{ "mapa_reinos_otra_vez", NULL, N_("Press it again to show or hide the kingdoms on the ground.") },
	{ "mapa_puntos", NULL, N_("Villages and Units Map") },
	{ "tecla_ctrl", NC_("Key", "Ctrl") },
	{ "tecla_mayus", NC_("Key", "Shift") },
	{ "tecla_espacio", NC_("Key", "Space") },
	{ "tecla_intro", NC_("Key", "Enter") },
	{ "tecla_avpag", NC_("Key", "Page Down") },
	{ "tecla_repag", NC_("Key", "Page Up") },
	{ "tecla_inicio", NC_("Key", "Home") },
	{ "tecla_supr", NC_("Key", "Del") },
	{ "tecla_flechas", NC_("Key", "Arrows") },
	{ "tecla_rueda", NC_("Key", "Mouse wheel") },
	{ "tecla_clic", NC_("Key", "click") },
	{ "tecla_doble_clic", NC_("Key", "double-click") },
	{ "tecla_clic_derecho", NC_("Key", "right-click") },
	{ "tecla_doble_clic_derecho", NC_("Key", "double right-click") },
	{ "tu_pueblo", NULL, N_("Your Nationality") },
	{ "tu_color", NULL, N_("Your Color") },
	{ "dificultad", NULL, N_("Difficulty") },
	{ "nivel1", NULL, N_("Level I") },
	{ "nivel2", NULL, N_("Level II") },
	{ "nivel3", NULL, N_("Level III") },
	{ "nivel4", NULL, N_("Level IV") },
	{ "nivel5", NULL, N_("Level V") },
	{ "rivales", NULL, N_("Computer Controlled Kingdoms") },
	{ "raza1", NULL, N_("Norman") },		// por RACE_*
	{ "raza2", NULL, N_("Maya") },
	{ "raza3", NULL, N_("Greek") },
	{ "raza4", NULL, N_("Viking") },
	{ "raza5", NULL, N_("Persian") },
	{ "raza6", NULL, N_("Chinese") },
	{ "raza7", NULL, N_("Japanese") },
	{ "raza8", NULL, N_("Egyptian") },
	{ "raza9", NULL, N_("Mughul") },
	{ "raza10", NULL, N_("Zulu") },
	{ "persona1", NC_("Race|Person", "Norman") },		// una sola: en alemán, lo de arriba es el pueblo entero
	{ "persona2", NC_("Race|Person", "Maya") },
	{ "persona3", NC_("Race|Person", "Greek") },
	{ "persona4", NC_("Race|Person", "Viking") },
	{ "persona5", NC_("Race|Person", "Persian") },
	{ "persona6", NC_("Race|Person", "Chinese") },
	{ "persona7", NC_("Race|Person", "Japanese") },
	{ "persona8", NC_("Race|Person", "Egyptian") },
	{ "persona9", NC_("Race|Person", "Mughul") },
	{ "persona10", NC_("Race|Person", "Zulu") },
	// las hojas de una partida nueva: las opciones del 2D (GameOptionLabels.cpp)
	{ "titulo_nueva", NULL, N_("New Single Player Game") },
	{ "basicas", NULL, N_("Basic Options") },
	{ "avanzadas1", NULL, N_("Advanced Options I") },
	{ "avanzadas2", NULL, N_("Advanced Options II") },
	{ "objetivos", NULL, N_("Goals") },
	{ "tu_nombre", NULL, N_("Your Name") },
	{ "sin_nombre", NULL, N_("New Player") },
	{ "nivel6", NC_("New Game|Difficulty", "Custom") },
	{ "numero_de_mapa", NULL, N_("Map I.D.") },
	{ "terreno", NULL, N_("Terrain") },
	{ "terreno1", NC_("New Game|Terrain", "Standard") },
	{ "terreno2", NC_("New Game|Terrain", "Snow") },
	{ "terreno3", NC_("New Game|Terrain", "Badlands") },
	{ "tierra", NULL, N_("Land Mass") },
	{ "tierra1", NULL, N_("Small") },
	{ "tierra2", NULL, N_("Medium") },
	{ "tierra3", NULL, N_("Large") },
	{ "explorado", NULL, N_("World Map") },
	{ "explorado0", NC_("New Game|World Map", "Unexplored") },
	{ "explorado1", NC_("New Game|World Map", "Explored") },
	{ "niebla", NULL, N_("Fog of War") },
	{ "niebla0", NC_("New Game|Fog of War", "Off") },
	{ "niebla1", NC_("New Game|Fog of War", "On") },
	{ "recursos", NULL, N_("Natural Resources at Start") },
	{ "recursos_cerca", NULL, N_("Natural Resources Nearby?") },
	{ "sucesos", NULL, N_("Random Events") },
	{ "sucesos0", NC_("New Game|Random Events", "Never") },
	{ "sucesos1", NC_("New Game|Random Events", "Seldom") },
	{ "sucesos2", NC_("New Game|Random Events", "Occasional") },
	{ "sucesos3", NC_("New Game|Random Events", "Frequent") },
	{ "tesoro_tuyo", NULL, N_("Human's Treasure") },
	{ "tesoro_rivales", NULL, N_("Computer's Treasure") },
	{ "tesoro1", NC_("New Game|Treasure", "Small") },
	{ "tesoro2", NC_("New Game|Treasure", "Medium") },
	{ "tesoro3", NC_("New Game|Treasure", "Large") },
	{ "tesoro4", NC_("New Game|Treasure", "Very Large") },
	{ "agresividad", NULL, N_("Computer's Aggressiveness") },
	{ "agresividad1", NC_("New Game|Aggressiveness", "Low") },
	{ "agresividad2", NC_("New Game|Aggressiveness", "Medium") },
	{ "agresividad3", NC_("New Game|Aggressiveness", "High") },
	{ "agresividad4", NC_("New Game|Aggressiveness", "Very High") },
	{ "fryhtans", NULL, N_("Fryhtans") },
	{ "fryhtans0", NC_("New Game|Fryhtans", "None") },
	{ "fryhtans1", NC_("New Game|Fryhtans", "Defensive") },
	{ "fryhtans2", NC_("New Game|Fryhtans", "Offensive") },
	{ "reinos_al_azar", NULL, N_("Random Kingdoms") },
	{ "surgen_reinos", NULL, N_("New Kingdoms Emerge?") },
	{ "pueblos_independientes", NULL, N_("Independent Villages") },
	{ "pueblos7", NC_("New Game|Villages", "Few") },
	{ "pueblos15", NC_("New Game|Villages", "More") },
	{ "pueblos30", NC_("New Game|Villages", "Many") },
	{ "resistencia_independiente", NULL, N_("Independent Village Resistance") },
	{ "resistencia1", NC_("New Game|Resistance", "Low") },
	{ "resistencia2", NC_("New Game|Resistance", "Medium") },
	{ "resistencia3", NC_("New Game|Resistance", "High") },
	{ "surgen_pueblos", NULL, N_("New Villages Emerge?") },
	{ "se_gana", NULL, N_("A Kingdom will achieve Victory when:") },
	{ "meta_vencer", NULL, N_("It Defeats all other Kingdoms") },
	{ "meta_aliados", NULL, N_("Only Kingdoms allied with each other remain: they win together") },
	{ "meta_fryhtans", NULL, N_("All Fryhtans have been Destroyed and it achieves the highest Fryhtan Battling Score") },
	{ "meta_poblacion", NULL, N_("It achieves a Population of %s") },
	{ "meta_economia", NULL, N_("It reaches an Economic Score of %s") },
	{ "meta_puntaje", NULL, N_("It reaches a Total Score of %s") },
	{ "empezar", NULL, N_("Start") },
	{ "abrir", NULL, N_("Load") },
	{ "sin_guardadas", NULL, N_("You haven't saved any games yet.") },
	{ "preparando", NULL, N_("Preparing the map...") },
	{ "no_empezo", NULL, N_("The game could not be started.") },
	{ "no_sirve", NULL, N_("This saved game cannot be loaded: the file is damaged or it is from another version.") },
	{ "no_esta", NULL, N_("Cannot open save game file") },
	{ "pregunta_dejar", NULL, N_("The current game will be lost unless you save it first. Continue?") },
	{ "pregunta_vender", NULL, N_("Do you really want to sell this building?") },
	{ "pregunta_demoler", NULL, N_("Do you really want to destroy this building?") },
	{ "pregunta_licenciar", NULL, N_("Do you really want to disband the selected units?") },
	{ "pregunta_salir", NULL, N_("Do you really want to quit Seven Kingdoms?") },
	{ "pregunta_retirarse", NULL, N_("Do you really want to retire?") },
	{ "si", NULL, N_("Yes") },
	{ "no", NULL, N_("No") },
	{ "cancelar", NULL, N_("Cancel") },
	{ "volver", NULL, N_("Previous Menu") },

	{ "mil", NC_("Number", "1,000") },		// de acá sale el separador de miles, como en LocaleRes::thousand_separator

	// la barra de arriba
	{ "comida", NULL, N_("Food") },
	{ "tesoro", NULL, N_("Treasure") },
	{ "reputacion", NULL, N_("Reputation") },
	{ "fecha", NULL, N_("Date") },
	{ "velocidad", NULL, N_("Game Speed") },
	{ "pausa", NC_("Options|Speed", "Paused") },
	{ "reanudar", NULL, N_("Continue") },
	{ "mas_rapido", NULL, N_("Faster") },
	{ "mas_lento", NULL, N_("Slower") },

	// los paneles
	{ "unidades", NULL, N_("Units") },
	{ "bienes", NULL, N_("Goods") },
	{ "vida", NULL, N_("Hit Points") },
	{ "poblacion", NULL, N_("Population") },
	{ "campesinos", NC_("Column", "Peasants") },
	{ "lealtad", NULL, N_("Loyalty") },
	{ "resistencia", NULL, N_("Resistance") },
	{ "combate", NULL, N_("Combat") },
	{ "reside", NULL, N_("Residence") },
	{ "ver_en_todos", NULL, N_("Click to show it next to everyone's portrait.") },
	{ "total", NULL, N_("Total") },
	{ "nd", NULL, N_("N/A") },
	{ "rey", NULL, N_("King") },
	{ "general", NULL, N_("General") },
	{ "recurso", NULL, N_("Natural Resource") },
	{ "pergamino", NULL, N_("Scroll of Power") },
	{ "invoca", NULL, N_("Invoke") },
	{ "vale", NULL, N_("Worth") },
	{ "costo", NULL, N_("Cost: %s") },
	{ "independiente", NULL, N_("Independent") },
	{ "espia", NULL, N_("Spy") },
	{ "menu_espias", NULL, N_("Spy Menu") },
	{ "disfraz", NULL, N_("Spy Cloak:") },
	{ "espionaje", NULL, N_("Spy Skill") },
	{ "accion", NULL, N_("Action") },
	{ "entrenar", NULL, N_("Train (Cost: $30, Skill: 20)") },
	{ "automatico", NULL, N_("Automatic") },
	{ "nunca", NULL, N_("Disabled") },
	{ "auto_impuesto", NULL, N_("Automatically Collect Tax from Villagers when their Loyalty reaches:") },
	{ "auto_subvencion", NULL, N_("Automatically Grant Money to Villagers when their Loyalty drops below:") },
	{ "este_pueblo", NULL, N_("This Village Only") },
	{ "todos_los_pueblos", NULL, N_("All Your Villages") },
	{ "parada1", NULL, N_("Stop 1") },
	{ "parada2", NULL, N_("Stop 2") },
	{ "parada3", NULL, N_("Stop 3") },
	{ "fijar_parada", NULL, N_("Set Stop") },
	{ "ver_parada", NULL, N_("View Stop") },
	{ "recoge", NULL, N_("Pick up:") },
	{ "nada", NULL, N_("Nothing") },
	{ "tirar", NULL, N_("Clear") },
	{ "quitar_parada", NC_("Stop", "Remove") },
	{ "sin_rey", NULL, N_("Your Kingdom Has No King!") },
	{ "sin_rey_que_hacer", NULL, N_("Select who will inherit the crown and click \"Succeed to the Crown\". If he is inside a building or a ship, send him out first.") },
	// los reportes
	{ "reinos", NULL, N_("Kingdoms") },
	{ "pueblos", NULL, N_("Villages") },
	{ "economia", NULL, N_("Economy") },
	{ "comercio", NULL, N_("Trade") },
	{ "militar", NULL, N_("Military") },
	{ "tecnologia", NULL, N_("Technology") },
	{ "espias", NULL, N_("Espionage") },
	{ "clasificacion", NULL, N_("Ranking") },
	{ "de_datos", NULL, N_("Information") },
	{ "de_hablar", NULL, N_("Diplomacy") },
	{ "de_cartas", NULL, N_("Diplomatic Log") },
	{ "mercado", NULL, N_("Market") },
	{ "fabrica", NULL, N_("Factory") },
	{ "mina", NULL, N_("Mine") },
	{ "cualquiera", NULL, N_("Any") },
	{ "caravana", NULL, N_("Caravan") },
	{ "barco", NULL, N_("Ship") },
	{ "rendirse", NULL, N_("Surrender.") },
	{ "robar", NULL, N_("Steal which type of secrets?") },
	{ "soborno_bien", NULL, N_("Bribe Succeeded.") },
	{ "soborno_mal", NULL, N_("Bribe Failed.") },
	{ "asesinato_bien", NULL, N_("Assassination Succeeded.") },
	{ "asesinato_mal", NULL, N_("Assassination Failed.") },
	{ "espia_ejecutado", NULL, N_("Your Spy Was Caught\nAnd Executed.") },
	{ "espia_escapo", NULL, N_("Your Spy Escaped.") },
	{ "hay_espia", NULL, N_("(Spy)") },		// sobre el pueblo o el edificio donde está
	{ "espia_color", NULL, N_("To get in, the spy has to wear the color of that kingdom.") },
	{ "de_paso", NULL, N_("It is inside now. It will take orders again when it comes out.") },
	{ "nadie_adentro", NULL, N_("There is no one inside.") },		// lo que quiere decir FALTA_GENTE en cada botón: ver PanelInterfaz.motivo_de
	{ "viven_afuera", NULL, N_("Those who work here live in other kingdoms.") },
	{ "mas_aldeanos", NULL, N_("Each caravan needs 10 villagers.") },
	{ "sin_desocupados", NULL, N_("There are no peasants without a job.") },
	{ "nada_que_cargar", NULL, N_("There is nothing to load here now. Once there is, choose it.") },
	{ "no_hay_aca", NULL, N_("This stop does not have it now.") },
	{ "uno_solo", NULL, N_("This stop has a single product: choose it, or leave it.") },
	{ "espionaje_menu", NULL, N_("Espionage") },
	{ "mensaje_enviado", NULL, N_("The message has been sent.") },
	{ "seguir_hablando", NULL, N_("Continue.") },
	{ "mudar", NULL, N_("Move People to Another Village") },
	{ "mudar_ayuda", NULL, N_("Click to move 1 person, right-click to move 10.") },
	{ "cortar_enlace", NULL, N_("Click to cut the link.") },
	{ "unir_enlace", NULL, N_("Click to restore the link.") },
	{ "enlace_ajeno", NULL, N_("The other side has cut it.") },
	{ "enlace_gente", NULL, N_("Right-click to send a peasant to work there.") },
	{ "enlace_mudar", NULL, N_("Right-click to move the selected worker to that village.") },
	{ "soborno", NULL, N_("Offer %s") },

	// los avisos y la ayuda
	{ "noticias", NULL, N_("News Log") },
	{ "borrar_noticias", NULL, N_("Clear News Messages") },
	{ "ir", NULL, N_("Zoom to Activity") },
	{ "aceptar", NULL, N_("Accept.") },
	{ "rechazar", NULL, N_("Reject.") },
	{ "dias_para_contestar", NULL, N_("Days left to reply: %d") },
	{ "donde_parada", NULL, N_("Click one of your markets, mines or factories, or the market of a kingdom that has a trade treaty with you.") },
	{ "donde_puerto", NULL, N_("Click one of your harbors, or the harbor of a kingdom that has a trade treaty with you.") },
	{ "donde_poder", NULL, N_("Click where the power will act. It affects everything in the white area.") },
	{ "donde_poder_ir", NULL, N_("Click where the Greater Being will go to use its power.") },
	{ "a_la_costa", NULL, N_("Get closer to the shore.") },
	{ "grupo", NULL, N_("Group %d") },
	{ "no_hay", NULL, N_("There is none.") },
	{ "sin_mensajes", NULL, N_("No message is waiting for your reply.") },
	{ "sin_ruta", NULL, N_("%s has no trade route any more: one of its stops can no longer be used.") },
	{ "como_parada", NULL, N_("To add a stop, click \"%s\" in the panel and then the building.") },
	{ "ruta_llena", NULL, N_("This route already has its three stops. To change one, click \"%s\" in the panel and then the building.") },
	{ "achicar", NULL, N_("Make this notice smaller") },
	{ "agrandar", NULL, N_("Show who can inherit the crown") },
	{ "clic_derecho_cancela", NULL, N_("Right-click to cancel.") },
	{ "ayuda_ordenes", NULL, N_("Left-click or drag to select. Right-click to give an order.") },
	{ "ayuda_camara", NULL, N_("Move the mouse to the edge of the screen to look around. Use the wheel to zoom.") },
	{ "ayuda_angulo", NULL, N_("Ctrl and the wheel tilt the view; Shift and the wheel turn it.") },
	{ "volver_la_camara", NULL, N_("Return the camera to its original angle") },
};

const char *texto_de_interfaz(const char *cual)
{
	static std::string s;
	int cuantos;
	if( sscanf(cual, "meta_plazo:%d", &cuantos) == 1 )		// el único que cambia con el número
	{
		char t[300];
		snprintf(t, sizeof(t), ngettext("The Goal must be achieved within %d Year", "The Goal must be achieved within %d Years", cuantos), cuantos);
		s = texto_limpio(t);
		return s.c_str();
	}
	if( sscanf(cual, "creditos:%d", &cuantos) == 1 )
	{
		s = creditos_de(cuantos);
		return s.c_str();
	}
	if( !strncmp(cual, "cartel:", 7) )		// put_banner_label(): x1, y1, x2, y2 en la imagen, y si va a la izquierda
	{
		s.clear();
		for( const ArtLabel &c : banner_label_array )
			if( !strcasecmp(c.image_name, cual+7) )
				s = std::to_string(c.x1) + "\t" + std::to_string(c.y1) + "\t" + std::to_string(c.x2) + "\t" + std::to_string(c.y2) + "\t" + (c.align == LABEL_LEFT ? "1" : "0");
		return s.c_str();
	}
	if( !strncmp(cual, "orden:", 6) )		// el botón del que habla la página de una lección
	{
		s = std::to_string(orden_del_boton(cual+6));
		return s.c_str();
	}
	if( !strncmp(cual, "version:", 8) )		// la nuestra: el número lo pone quien la pide
	{
		s = texto_limpio(_("Version")) + " " + (cual+8);
		return s.c_str();
	}
	if( !strcmp(cual, "basado_en") )		// el juego original y su versión, la de Game::disp_version, que decide qué partidas se pueden abrir
	{
		std::string original = std::string("Seven Kingdoms: Ancient Adversaries ") + GAME_VERSION_STR;
		char t[256];
		snprintf(t, sizeof(t), pgettext("Version", "Based on %s"), original.c_str());
		s = texto_limpio(t);
		return s.c_str();
	}
	for( const auto &t : textos )
		if( !strcmp(t.nombre, cual) )
		{
			s = texto_limpio(t.contexto ? pgettext_expr(t.contexto, t.ingles) : _(t.ingles));
			return s.c_str();
		}
	return NULL;
}

// ------------------------------------------------------------------ por qué no se puede

static const char *texto_de_motivo(int m)
{
	switch( m )
	{
	case SIM_MOTIVO_SIN_JUGADOR:		return _("You no longer rule a kingdom.");
	case SIM_MOTIVO_MAL_PEDIDA:			return _("That cannot be done.");
	case SIM_MOTIVO_NO_ESTA:			return _("It is no longer there.");
	case SIM_MOTIVO_AJENO:				return _("It is not yours.");
	case SIM_MOTIVO_NO_SABE:			return _("This unit does not know how to do that.");
	case SIM_MOTIVO_NO_CORRESPONDE:		return _("That cannot be done now.");
	case SIM_MOTIVO_EN_OBRA:			return _("Under Construction");
	case SIM_MOTIVO_OCUPADO:			return _("There is no room for it here.");
	case SIM_MOTIVO_NO_LLEGA:			return _("There is no way to get there.");
	case SIM_MOTIVO_FALTA_DINERO:		return _("You do not have enough money.");
	case SIM_MOTIVO_FALTA_TECNOLOGIA:	return _("Your scientists have to research it first.");
	case SIM_MOTIVO_FALTA_GENTE:		return _("There are not enough people.");
	case SIM_MOTIVO_FALTA_LEALTAD:		return _("Loyalty is too low.");
	case SIM_MOTIVO_FALTA_FUERTE:		return _("It needs one of your forts nearby, with a General.");
	case SIM_MOTIVO_FALTA_CONSTRUCTOR:	return _("There is no idle Construction Worker.");
	case SIM_MOTIVO_LLENO:				return _("There is no room for more.");
	case SIM_MOTIVO_SIN_ENLACE:			return _("They are too far from each other.");
	case SIM_MOTIVO_EN_PAZ:				return _("Your units are not allowed to attack this kingdom.");
	case SIM_MOTIVO_ENEMIGOS_CERCA:		return _("Enemies Nearby");
	case SIM_MOTIVO_SIN_CONTACTO:		return _("You have not met this kingdom yet.");
	case SIM_MOTIVO_MUCHOS_MENSAJES:	return _("This kingdom has not replied to your previous messages.");
	case SIM_MOTIVO_REPITIENDO:			return _("A recorded game is being played back.");
	case SIM_MOTIVO_FALTA_JEFE:			return _("Nobody commands this building.");
	case SIM_MOTIVO_FALTAN_ORACIONES:	return _("The Seat of Power needs more prayers.");
	case SIM_MOTIVO_YA_HAY_UNO:			return _("Your Greater Being is already in the world.");
	case SIM_MOTIVO_FALTA_COMIDA:		return _("You do not have enough food.");
	case SIM_MOTIVO_ES_PROPIO:			return _("It is one of yours.");
	case SIM_MOTIVO_NO_SE_SOBORNA:		return _("A King, a weapon or someone who already spies for you cannot be bribed.");
	case SIM_MOTIVO_VIVEN_AHI:			return _("Those who are here live in the building, not in a village.");
	case SIM_MOTIVO_NADIE_TRABAJA:		return _("No one works in this kind of building.");
	}
	return "";
}

// ------------------------------------------------------------------ los botones de las órdenes

// El mismo nombre y la misma ayuda que el botón del 2D (HELP.RES)
static std::string de_la_ayuda(const char *codigo)
{
	for( int i = 0; i < help.help_info_count; i++ )
	{
		HelpInfo &h = help.help_info_array[i];
		if( strncmp(h.help_code, codigo, HelpInfo::HELP_CODE_LEN) )		// Help::load corta los códigos
			continue;
		std::string texto(h.help_text_ptr, h.help_text_len);
		std::string s = texto_limpio(_(h.help_title));
		return texto.empty() ? s : s + "\n" + texto_limpio(_(texto.c_str()));
	}
	return "";
}

static std::string dos_renglones(const char *nombre, const char *ayuda)
{
	return texto_limpio(nombre) + "\n" + texto_limpio(ayuda);
}

// Qué botón del 2D da cada orden
static const struct { int orden; const char *codigo; } del_2d[] =
{
	{ SIM_ORDEN_ASENTAR, "SETTLE" }, { SIM_ORDEN_CONSTRUIR, "BUILD" }, { SIM_ORDEN_VOLVER_AL_FUERTE, "RETCAMP" },
	{ SIM_ORDEN_PREMIAR, "REWARD" }, { SIM_ORDEN_DESBANDAR, "RESIGN" }, { SIM_ORDEN_ASCENDER, "PROMOTE" }, { SIM_ORDEN_DEGRADAR, "DEMOTE" },
	{ SIM_ORDEN_CORONAR, "SUCCEED" },
	{ SIM_ORDEN_DEJAR_DE_ESPIAR, "NOSPY" }, { SIM_ORDEN_PARADA, "CSETSTOP" }, { SIM_ORDEN_QUITAR_PARADA, "CDELSTOP" },
	{ SIM_ORDEN_DESEMBARCAR, "OUTSHIP" }, { SIM_ORDEN_VENDER, "SELLFIRM" }, { SIM_ORDEN_DEMOLER, "DESTFIRM" }, { SIM_ORDEN_CANCELAR_OBRA, "CANCELBLD" },
	{ SIM_ORDEN_SACAR_TRABAJADORES, "MOBILIZE" },
	{ SIM_ORDEN_PREMIAR_EN_EDIFICIO, "REWARDCB" }, { SIM_ORDEN_PATRULLAR, "PATROL" },
	{ SIM_ORDEN_DEFENDER, "DEFENSE0" }, { SIM_ORDEN_DEFENDER+1000, "DEFENSE1" }, { SIM_ORDEN_CONTRATAR, "HIREUNIT" },
	{ SIM_ORDEN_TIRAR_MERCADERIA, "MK_CLEAR" }, { SIM_ORDEN_CAMBIAR_REPOSICION, "MK_RSTKS" }, { SIM_ORDEN_CONTRATAR_CARAVANA, "HIRECARA" },
	{ SIM_ORDEN_INVESTIGAR, "RESEARCH" }, { SIM_ORDEN_FABRICAR, "MAKEWEAP" }, { SIM_ORDEN_FABRICAR+1000, "MAKESHIP" },
	{ SIM_ORDEN_CANCELAR_FABRICACION, "CANCELWP" }, { SIM_ORDEN_CANCELAR_FABRICACION+1000, "CANCELSHP" }, { SIM_ORDEN_ZARPAR, "SAILOUT" },
	{ SIM_ORDEN_PRODUCIR, "CHGPROD" }, { SIM_ORDEN_INVOCAR_DIOS, "INVOKE" }, { SIM_ORDEN_RECLUTAR, "RECRUIT" }, { SIM_ORDEN_ENTRENAR, "TRAIN" },
	{ SIM_ORDEN_CANCELAR_ENTRENAMIENTO, "CANCELTRA" }, { SIM_ORDEN_COBRAR_IMPUESTO, "COLLTAX" },
	{ SIM_ORDEN_SUBVENCIONAR, "GRANT" }, { SIM_ORDEN_SUBVENCIONAR+1000, "GRANT2" }, { SIM_ORDEN_CAMBIAR_MISION, "SPYCHACT" },
	{ SIM_ORDEN_SACAR_ESPIA, "MOBILSPY" }, { SIM_ORDEN_PREMIAR_ESPIA, "REWARD" }, { SIM_ORDEN_ASESINAR, "ASSASSIN" },
	{ SIM_ORDEN_TOMAR_CON_ESPIA, "SPYCAPT" }, { SIM_ORDEN_DELATAR, "VSECRET" }, { SIM_ORDEN_TOMAR_EDIFICIO, "CAPTURE" }, { SIM_ORDEN_SOBORNAR, "BRIBE" },
	{ SIM_ORDEN_PODER_DIVINO+1000*GOD_PERSIAN+100, "GODHEAL" }, { SIM_ORDEN_PODER_DIVINO+1000*GOD_JAPANESE+100, "GODMIND" },
	{ SIM_ORDEN_PODER_DIVINO+1000*GOD_MAYA+100, "GODINCCL" }, { SIM_ORDEN_PODER_DIVINO+1000*GOD_VIKING+100, "GODRAIN" },
	{ SIM_ORDEN_PODER_DIVINO+1000*GOD_VIKING+200, "GODTORNA" },
};

static std::string texto_de_boton(int cual)
{
	// los que en el 2D no son un botón, o tienen por nombre una frase larga
	switch( cual )
	{
	case SIM_ORDEN_PARAR:
		return dos_renglones(_("Stop"), _("The selected units stop what they are doing."));
	case SIM_ORDEN_AGRESIVAS:
	case SIM_ORDEN_AGRESIVAS+1000:
	{
		std::string ayuda = de_la_ayuda(cual == SIM_ORDEN_AGRESIVAS ? "AGGRESS0" : "AGGRESS1");
		return texto_limpio(_("Attack on Sight")) + "\n" + ayuda;
	}
	case SIM_ORDEN_AVISAR_DESERCION:
	case SIM_ORDEN_AVISAR_DESERCION+1000:
		return texto_limpio(_("Announce Change of Color")) + "\n" + de_la_ayuda(cual == SIM_ORDEN_AVISAR_DESERCION ? "SPYNOTI0" : "SPYNOTI1");
	case SIM_ORDEN_SACAR_TRABAJADOR:
	case SIM_ORDEN_SACAR_JEFE:
		return dos_renglones(_("Send Out"), _("The selected person leaves the building."));
	case SIM_ORDEN_PEDIR_REPARACION:
		return dos_renglones(_("Request Repairs"), _("The nearest idle Construction Worker comes to repair this building."));
	case SIM_ORDEN_SACAR_CONSTRUCTOR:
		return dos_renglones(_("Send Builder Out"), _("The Construction Worker who repairs this building leaves it."));
	case SIM_ORDEN_PRODUCIR_SOLA:
	case SIM_ORDEN_PRODUCIR_SOLA+1000:
		return dos_renglones(_("Automatic Production"), _("Once it has used up and sold what it had, the factory switches by itself to the raw material that reaches it."));
	case SIM_ORDEN_COMERCIO_AUTOMATICO:
	case SIM_ORDEN_COMERCIO_AUTOMATICO+1000:
		return dos_renglones(_("Follow the Trade Route"), _("The ship sails between its stops by itself."));
	// el 2D tiene los botones (GODEGYPT, GODMUGL, GODZULU), pero HELP.RES no dice nada de ellos
	case SIM_ORDEN_PODER_DIVINO+1000*GOD_EGYPTIAN+100:
		return dos_renglones(_("Increase Population"), _("Choose one of your villages: its population grows at once, if there is room."));
	case SIM_ORDEN_PODER_DIVINO+1000*GOD_INDIAN+100:
		return dos_renglones(_("Frighten Enemies"), _("Choose a place: the enemy units there lose loyalty, and may betray their King."));
	case SIM_ORDEN_PODER_DIVINO+1000*GOD_ZULU+100:
		return dos_renglones(_("Inspire Zulu Generals"), _("Choose one of your Zulu Generals, your Zulu King, or the building they are in: their Leadership increases greatly."));
	}
	for( const auto &b : del_2d )
		if( b.orden == cual )
			return de_la_ayuda(b.codigo);
	return "";
}

int orden_del_boton(const char *codigo)
{
	if( !strncmp(codigo, "SPYNOTI", 7) )
		return SIM_ORDEN_AVISAR_DESERCION + (codigo[7] == '1' ? 1000 : 0);
	for( const auto &b : del_2d )
		if( !strcmp(b.codigo, codigo) )
			return b.orden;
	return 0;
}

// Como se llama en el 3D el botón que en el 2D tiene ese código
std::string nombre_del_boton(const char *codigo)
{
	std::string s = !strncmp(codigo, "SPYNOTI", 7) ? texto_de_boton(SIM_ORDEN_AVISAR_DESERCION) : de_la_ayuda(codigo);
	return s.substr(0, s.find('\n'));
}

// ------------------------------------------------------------------ frases sueltas

static const char *donde_construir_eso(int tipo)		// Unit::disp_build y disp_settle (OUNITIF)
{
	static const char *por_tipo[] =
	{
		N_("Please select a location to settle."),
		N_("Please select a location to build the Seat of Power."),
		N_("Please select a location to build the Factory."),
		N_("Please select a location to build the Inn."),
		N_("Please select a location to build the Market."),
		N_("Please select a location to build the Fort."),
		N_("Please select a location to build the Mine."),
		N_("Please select a location to build the Tower of Science."),
		N_("Please select a location to build the War Factory."),
		N_("Please select a location to build the Harbor."),
	};
	return tipo >= 0 && tipo < int(sizeof(por_tipo)/sizeof(por_tipo[0])) ? _(por_tipo[tipo]) : "";
}

// Cómo terminó: disp_goal_str(), disp_losing_str() y disp_retire_str() de OGAMEND
static std::string final_de_la_partida()
{
	GameResult &r = game.result;
	String s;

	if( r.goal == GOAL_NONE )
	{
		if( r.retire_flag )
			snprintf(s, MAX_STR_LEN+1, _("You Retired on %s."), date.date_str(r.game_date));
		else if( r.surrender_to_name.len() )
			snprintf(s, MAX_STR_LEN+1, _("You Surrendered to %s's Kingdom on %s."), (char *) r.surrender_to_name, date.date_str(r.game_date));
		else if( r.out_of_time )
			s = _("Your Kingdom has Failed to Achieve its Goal Within the Time Limit.");
		else
			s = _("Your Kingdom has Gone Down to Ignominious Defeat !");
		return texto_limpio(s);
	}

	std::string antes = r.player_won ? "" : texto_limpio(_("You Have Lost the Game !")) + "\n";
	switch( r.goal )
	{
	case GOAL_DESTROY_MONSTER:
		antes += texto_limpio(_("All Fryhtans have been Destroyed !")) + "\n";
		if( r.player_won )
			s = _("Your Kingdom has Achieved the Highest Fryhtan Battling Score !");
		else
			snprintf(s, MAX_STR_LEN+1, _("%s's Kingdom has Achieved the Highest Fryhtan Battling Score !"), (char *) r.winner_name);
		break;
	case GOAL_POPULATION:
		if( r.player_won )
			snprintf(s, MAX_STR_LEN+1, _("Your Kingdom has Reached its Population Goal of %s !"), misc.format(config.goal_population));
		else
			snprintf(s, MAX_STR_LEN+1, _("%s's Kingdom has Reached its Population Goal of %s !"), (char *) r.winner_name, misc.format(config.goal_population));
		break;
	case GOAL_ECONOMIC_SCORE:
		if( r.player_won )
			snprintf(s, MAX_STR_LEN+1, _("Your Kingdom has Reached its Economic Score Goal of %s !"), misc.format(config.goal_economic_score));
		else
			snprintf(s, MAX_STR_LEN+1, _("%s's Kingdom has Reached its Economic Score Goal of %s !"), (char *) r.winner_name, misc.format(config.goal_economic_score));
		break;
	case GOAL_TOTAL_SCORE:
		if( r.player_won )
			snprintf(s, MAX_STR_LEN+1, _("Your Kingdom has Reached its Total Score Goal of %s !"), misc.format(config.goal_total_score));
		else
			snprintf(s, MAX_STR_LEN+1, _("%s's Kingdom has Reached its Total Score Goal of %s !"), (char *) r.winner_name, misc.format(config.goal_total_score));
		break;
	case GOAL_ALLIED_VICTORY:
		if( r.player_won )
			s = _("You and Your Allies have Defeated All Other Kingdoms !");
		else
			snprintf(s, MAX_STR_LEN+1, _("%s's Kingdom and its Allies have Defeated All Other Kingdoms !"), (char *) r.winner_name);
		break;
	default:
		if( r.player_won )
			s = _("Your Kingdom has Defeated All Other Kingdoms !");
		else
			snprintf(s, MAX_STR_LEN+1, _("%s's Kingdom has Defeated All Other Kingdoms !"), (char *) r.winner_name);
	}
	return antes + texto_limpio(s);
}

// Cómo llama Unit::disp_unit_profile al que sabe ese oficio, si no manda a nadie
const char *quien_sabe(int oficio)
{
	switch( oficio )
	{
	case SKILL_LEADING:			return _("Soldier");
	case SKILL_CONSTRUCTION:	return _("Construction Worker");
	case SKILL_MINING:			return _("Miner");
	case SKILL_MFT:				return _("Worker");
	case SKILL_RESEARCH:		return _("Scientist");
	case SKILL_SPYING:			return _("Spy");
	default:					return _("Peasant");
	}
}

// Unit::disp_unit_profile (OUNITIF): lo que dice arriba del nombre
std::string que_es_la_unidad(Unit *u)
{
	const char *s = "";
	if( !u->race_id )
		return "";
	if( u->rank_id == RANK_KING )
		s = _("King");
	else if( u->rank_id == RANK_GENERAL )
		s = u->unit_mode == UNIT_MODE_REBEL ? _("Rebel Leader") : _("General");
	else if( u->unit_mode == UNIT_MODE_DEFEND_TOWN )
		s = _("Defending Villager");
	else if( u->unit_mode == UNIT_MODE_REBEL )
		s = _("Rebel");
	else if( unit_res[u->unit_id]->unit_class == UNIT_CLASS_GOD )
		s = _("Greater Being");
	else if( !u->should_show_info() )
		s = u->skill.skill_id == SKILL_LEADING ? _("Soldier") : u->is_civilian() ? _("Civilian") : "";
	else
		s = quien_sabe(u->skill.skill_id);
	return texto_limpio(s);
}

// ------------------------------------------------------------------ por qué un edificio está parado, y por qué alguien deja de ser leal

// Por qué no trabaja nadie, y si va a venir alguien: Firm::recruit_worker()
static const char *sin_nadie(Firm *f)
{
	bool enlazado = false;
	for( int i = 0; i < f->linked_town_count; i++ )
	{
		Town *t = town_array[f->linked_town_array[i]];
		if( f->linked_town_enable_array[i] != LINK_EE || (nation_array[f->nation_recno]->cash < 0 && t->nation_recno != f->nation_recno) )
			continue;
		if( t->jobless_population > 0 )
			return _("No one works here. Peasants without a job will come from a linked village.");
		enlazado = true;
	}
	return enlazado ? _("No one works here, and in the linked villages everyone has a job.") : f->linked_town_count ? _("No one works here, and its links with the villages are cut.")
		: _("No one works here, and no village is linked to it. Send workers, or found a village nearby.");
}

// Si por sus enlaces le puede llegar algo de esa materia prima, aunque ahora no haya: FirmFactory::input_raw(). Con 0, algo para vender:
// FirmMarket::input_goods(), que sólo toma de lo que se eligió para reponer
static bool le_pueden_traer(Firm *f, int materia, bool minas = true, bool fabricas = true)
{
	for( int i = 0; i < f->linked_firm_count; i++ )
	{
		Firm *otro = firm_array[f->linked_firm_array[i]];
		if( f->linked_firm_enable_array[i] != LINK_EE )
			continue;
		if( otro->firm_id == FIRM_MINE && minas )
		{
			FirmMine *m = (FirmMine *) otro;
			if( m->raw_id && (!materia || m->raw_id == materia) && (m->stock_qty > 0 || (m->worker_count && m->reserve_qty > 0)) )
				return true;
		}
		if( otro->firm_id == FIRM_FACTORY && !materia && fabricas && (((FirmFactory *) otro)->stock_qty > 0 || (otro->worker_count && ((FirmFactory *) otro)->raw_stock_qty > 0)) )
			return true;
		if( otro->firm_id == FIRM_MARKET && materia )
			for( const MarketGoods &g : ((FirmMarket *) otro)->market_goods_array )
				if( g.raw_id == materia && g.stock_qty > 0 )
					return true;
	}
	return false;
}

// Si por sus enlaces alguien le puede sacar lo que tiene
static bool le_pueden_sacar(Firm *f)
{
	for( int i = 0; i < f->linked_firm_count; i++ )
	{
		int tipo = firm_array[f->linked_firm_array[i]]->firm_id;
		if( f->linked_firm_enable_array[i] == LINK_EE && (tipo == FIRM_MARKET || tipo == FIRM_HARBOR || (tipo == FIRM_FACTORY && f->firm_id == FIRM_MINE)) )
			return true;
	}
	return false;
}

// Lo que frena ahora a uno del jugador en su next_day(), un renglón por cosa. Vacío si anda, y también si tiene todo y no rinde: puede ser un saboteador,
// y de eso el 2D no avisa. A la que le traen de a poco lo gasta en el día, y a la que le van sacando siempre está llena: si tiene cómo, y este mes hizo
// algo, no está parada
static std::string por_que_parado(int recno)
{
	Firm *f = recno >= 1 && recno <= firm_array.size() && !firm_array.is_deleted(recno) ? firm_array[recno] : NULL;
	if( !f || !f->own_firm() || f->under_construction )
		return "";

	std::string s;
	auto falta = [&](const char *que) { s += (s.empty() ? "" : "\n") + texto_limpio(que); };
	bool sin_gente = !f->worker_count, solo = config.fast_build;		// con la trampa, avanza aunque no haya nadie

	switch( f->firm_id )
	{
	case FIRM_MINE:
	{
		FirmMine *m = (FirmMine *) f;
		if( !m->raw_id )			// ya lo dice
			break;
		if( m->reserve_qty == 0 )
		{
			falta(_("The deposit has run out."));
			break;
		}
		if( sin_gente )
			falta(sin_nadie(f));
		if( m->stock_qty == m->max_stock_qty && !(le_pueden_sacar(f) && int(m->production_30days())) )
			falta(_("The store is full. A linked building or a caravan has to take something away."));
		break;
	}
	case FIRM_FACTORY:
	{
		FirmFactory *x = (FirmFactory *) f;
		if( sin_gente )
			falta(sin_nadie(f));
		if( x->raw_stock_qty == 0 && !(le_pueden_traer(f, x->product_raw_id) && int(x->production_30days())) )
			falta(x->auto_product ? _("It has no raw material. A linked mine or market, or a caravan, has to bring it.") : _("It has none of the raw material it uses. A linked mine or market, or a caravan, has to bring it."));
		if( x->stock_qty == x->max_stock_qty && !(le_pueden_sacar(f) && int(x->production_30days())) )
			falta(_("The store is full. A linked building or a caravan has to take something away."));
		break;
	}
	case FIRM_MARKET:
	{
		FirmMarket *m = (FirmMarket *) f;
		float hay = 0;
		for( const MarketGoods &g : m->market_goods_array )
			hay += g.stock_qty;
		if( hay == 0 && !le_pueden_traer(f, 0, m->is_raw_market(), m->is_retail_market()) )
			falta(le_pueden_traer(f, 0) ? _("There is nothing to sell. Change its restock source: it takes nothing from what is linked to it.")
				: _("There is nothing to sell. A linked mine or factory, or a caravan, has to bring goods."));
		break;
	}
	case FIRM_CAMP:
		if( !f->overseer_recno )		// Town::update_camp_link() y FirmCamp::train_unit()
			falta(_("This fort has no General: it does not rule the villages nearby, and it trains no one."));
		break;
	case FIRM_RESEARCH:
	{
		bool hay = false;
		for( int t = 1; t <= tech_res.tech_count; t++ )
			hay = hay || tech_res[t]->can_research(f->nation_recno);
		if( sin_gente && !solo )
			falta(sin_nadie(f));
		if( !((FirmResearch *) f)->tech_id )
			falta(hay ? _("Choose what to research.") : _("There is nothing left to research."));
		break;
	}
	case FIRM_WAR_FACTORY:
	{
		FirmWar *w = (FirmWar *) f;
		bool sabe = false;
		for( int t = 1; t <= MAX_UNIT_TYPE; t++ )
			sabe = sabe || (unit_res[t]->unit_class == UNIT_CLASS_WEAPON && unit_res[t]->get_nation_tech_level(f->nation_recno) > 0);
		if( sin_gente && !solo )
			falta(sin_nadie(f));
		if( !w->build_unit_id && !w->build_queue_count )
			falta(sabe ? _("Choose what to build.") : _("Your scientists have to research a weapon first."));
		if( !w->build_unit_id && w->build_queue_count && nation_array[f->nation_recno]->cash < unit_res[w->build_queue_array[0]]->build_cost )
			falta(_("You do not have enough money."));
		break;
	}
	case FIRM_BASE:
		if( ((FirmBase *) f)->pray_points >= MAX_PRAY_POINTS )
			break;
		if( !f->overseer_recno )
			falta(_("Nobody commands this building."));
		if( sin_gente )
			falta(_("No one is praying here. Send people of its nationality."));
		break;
	case FIRM_INN:
		if( !((FirmInn *) f)->inn_unit_count )
			falta(_("There is no one to hire now. Travelers come and go."));
		break;
	}
	return s;
}

// La lealtad del 2D es una suma: cada cosa que le resta, o que no llega a sumar todo lo que puede, y cuánto pesa. Se dice la que más
struct Causa
{
	int pesa;
	const char *dice;
};

static const char *la_que_mas_pesa(std::initializer_list<Causa> causas)
{
	return std::max_element(causas.begin(), causas.end(), [](const Causa &a, const Causa &b) { return a.pesa < b.pesa; })->dice;
}

// Quien lo manda, si está cerca: Unit::is_leader_in_range(), que de paso olvida al que murió, y consultar no puede cambiar la partida. "tiene": aunque esté lejos
static Unit *jefe_a_mano(Unit *u, bool &tiene)
{
	tiene = u->leader_unit_recno && !unit_array.is_deleted(u->leader_unit_recno);
	if( !tiene )
		return NULL;
	Unit *jefe = unit_array[u->leader_unit_recno];
	short x, y, suya_x, suya_y;
	if( !config_adv.unit_loyalty_require_local_leader )
		return jefe;
	if( !jefe->is_visible() && jefe->unit_mode == UNIT_MODE_CONSTRUCT )
		return NULL;
	jefe->get_cur_loc2(suya_x, suya_y);
	u->get_cur_loc2(x, y);
	return suya_x >= 0 && misc.points_distance(x, y, suya_x, suya_y) <= EFFECTIVE_LEADING_DISTANCE ? jefe : NULL;
}

// Un soldado con su jefe, afuera o en un fuerte. liderazgo: lo que le falta al jefe para sumar todo lo que puede
static const char *por_su_jefe(int raza, Unit *jefe, int liderazgo)
{
	return la_que_mas_pesa({ { liderazgo, _("Its leader has too little Leadership for someone so skilled.") }, { race_res.is_same_race(raza, jefe->race_id) ? 0 : 20, _("Its leader is of another nationality.") } });
}

// Por qué baja la lealtad de alguien del jugador: la cuenta de Unit::update_loyalty(), que se hace una vez por mes, con lo que hay ahora. Vacío si no baja, o
// si con lo de ahora ya no va a bajar
static const char *por_que_se_va(Unit *u)
{
	enum { MUCHA_GENTE = 60 };		// a cargo de un general: con eso, y lo demás a favor, llega a 100
	Nation *reino = nation_array[u->nation_recno];
	if( u->rank_id == RANK_KING || !u->race_id )
		return "";
	if( reino->cash <= 0 )
		return _("There is no money left to pay wages.");
	if( u->target_loyalty >= u->loyalty )
		return "";
	if( u->rank_id == RANK_SOLDIER )
	{
		bool tiene;
		Unit *jefe = jefe_a_mano(u, tiene);
		if( !jefe )
			return tiene ? _("Its leader is too far away. Loyalty drops until they are together again, or until it enters a building or a village.")
				: _("It has no leader: only those who leave a fort together with its General or the King follow one. Loyalty drops until it enters a building or a village.");
		int lidera = jefe->skill.get_skill(SKILL_LEADING);
		int va = 30 + lidera - u->skill.combat_level/2 - u->skill.skill_level + (jefe->rank_id == RANK_KING ? 20 : 0) + (race_res.is_same_race(u->race_id, jefe->race_id) ? 20 : 0);
		return va < u->loyalty ? por_su_jefe(u->race_id, jefe, 100 - lidera) : "";
	}
	int gente = u->commander_power(), fama = (int) reino->reputation/4;
	int del_rey = reino->king_unit_recno ? unit_array[reino->king_unit_recno]->skill.skill_level/4 : 0;
	int deuda = u->nation_contribution > u->total_reward*2 ? std::min(50, (u->nation_contribution - u->total_reward*2)/2) : 0;
	bool paisano = reino->race_id == u->race_id;
	if( gente + (paisano ? 20 : 0) + fama + del_rey - deuda >= u->loyalty )
		return "";
	return la_que_mas_pesa({
		{ deuda, _("It has done a lot for the kingdom and has received few honors.") },
		{ -fama, _("Your kingdom's reputation is too low.") },
		{ 25 - del_rey, reino->king_unit_recno ? _("The King has too little Leadership.") : _("The kingdom has no King.") },
		{ paisano ? 0 : 20, _("The King is of another nationality.") },
		{ MUCHA_GENTE - gente, _("It has few soldiers and few villagers under its command.") } });
}

// El que manda un edificio (0) o el trabajador que tiene ese número, contando desde 1: Worker::target_loyalty(). Al que vive en un pueblo le pasa lo que a su pueblo
static const char *por_que_se_va(Firm *f, int cual)
{
	if( cual == 0 )
		return f->overseer_recno ? por_que_se_va(unit_array[f->overseer_recno]) : "";
	if( cual > f->worker_count || lealtad_del_trabajador(f->worker_array + cual-1, f) < 0 )
		return "";
	if( nation_array[f->nation_recno]->cash <= 0 )
		return _("There is no money left to pay wages.");
	Worker *w = f->worker_array + cual-1;
	if( w->town_recno || !f->overseer_recno || w->target_loyalty(f->firm_recno) >= w->worker_loyalty )
		return "";
	Unit *jefe = unit_array[f->overseer_recno];
	return por_su_jefe(w->race_id, jefe, 50 - jefe->skill.get_skill(SKILL_LEADING)/2);
}

// La gente de un pueblo: Town::update_target_loyalty(), que se hace cada quince días, con lo que hay ahora
static std::string por_que_se_va(Town *t, int raza)
{
	Nation *reino = nation_array[t->nation_recno];
	auto entre = [](int n) { return std::max(0, std::min(100, n)); };
	int cuantos = t->race_pop_array[raza-1], libres = t->jobless_race_pop_array[raza-1];
	if( !cuantos || t->race_target_loyalty_array[raza-1] >= int(t->race_loyalty_array[raza-1]) )
		return "";
	int fama = (int) reino->reputation/4, juntos = t->race_harmony(raza)/3, sin_trabajo = 30*libres / cuantos;
	bool paisanos = race_res.is_same_race(raza, reino->race_id);
	int va = entre(juntos + fama + 30 - sin_trabajo + (paisanos ? 10 : 0)), propios = 0, ajenos = 0;
	bool hay_general = false;

	for( int i = 0; i < t->linked_firm_count; i++ )
	{
		Firm *f = firm_array[t->linked_firm_array[i]];
		if( t->linked_firm_enable_array[i] != LINK_EE || f->firm_id != FIRM_CAMP || !f->overseer_recno )
			continue;
		Unit *jefe = unit_array[f->overseer_recno];
		int pesa = jefe->skill.get_skill(SKILL_LEADING)/3 + (jefe->rank_id == RANK_KING ? 20 : 0) + (jefe->race_id == raza ? 8 : 0)
			+ (nation_array[f->nation_recno]->race_id == raza ? 8 : 0);
		if( f->nation_recno == t->nation_recno )
			va = entre(va + pesa), propios += pesa, hay_general = true;
		else if( jefe->race_id == raza )
			va = entre(va - pesa), ajenos += pesa;
	}
	int bienes = config_adv.town_loyalty_qol ? (t->quality_of_life-50)/3 : 0;
	if( va > 30 )
		va = std::min(100, std::max(30, va + bienes));
	if( va >= int(t->race_loyalty_array[raza-1]) )
		return "";

	char trabajo[300];
	snprintf(trabajo, sizeof(trabajo), _("Without a job: %d of %d."), libres, cuantos);
	return la_que_mas_pesa({
		{ ajenos, _("A General of their own nationality, in a fort of another kingdom, wins them over.") },
		{ sin_trabajo, trabajo },
		{ -fama, _("Your kingdom's reputation is too low.") },
		{ 33 - juntos, _("They live among many people of other nationalities.") },
		{ 27 - propios, hay_general ? _("The General of the nearby fort has too little Leadership.") : _("No fort of yours with a General watches over the village.") },		// con los otros, llega a 100
		{ va >= 30 ? -bienes : 0, _("They have few goods to buy. A linked market improves that.") },
		{ paisanos ? 0 : 10, _("The King is of another nationality.") } });
}

// Un pueblo de otro reino tan disgustado que se entregaría: qué falta para que sea al jugador. Town::think_surrender(), que se piensa cada quince días, o
// todos si la lealtad es 0. Vacío si no llega a ese disgusto, o si ya se está por entregar
static const char *por_que_no_se_entrega(Town *t)
{
	int yo = nation_array.player_recno, disgustados = 0;
	if( !yo || !t->nation_recno || t->nation_recno == yo )
		return "";
	for( int r = 0; r < MAX_RACE; r++ )
		if( t->race_pop_array[r] > t->race_spy_count_array[r] && t->race_loyalty_array[r] <= SURRENDER_LOYALTY )
			disgustados += t->race_pop_array[r];
	if( disgustados < t->population * 2 / 3 )
		return "";
	if( t->has_linked_own_camp )
		return _("They will not surrender while a fort of their own kingdom, with a General, is linked to the village.");

	bool hay = false, enlazado = false, alguno = false;		// uno del jugador; uno de cualquiera, enlazado de los dos lados; y uno que los convenza
	for( int i = 0; i < t->linked_firm_count; i++ )
	{
		Firm *f = firm_array[t->linked_firm_array[i]];
		if( f->firm_id != FIRM_CAMP || !f->nation_recno || f->nation_recno == t->nation_recno || !f->overseer_recno )
			continue;
		hay |= f->nation_recno == yo;
		enlazado |= t->linked_firm_enable_array[i] == LINK_EE;		// si se levantó cuando el pueblo tenía un fuerte de los suyos, nace cortado
		alguno |= t->camp_influence(f->overseer_recno) > t->average_loyalty();
	}
	return !hay ? _("They would surrender to you if a fort of yours with a General were linked to the village.")
		: !enlazado ? _("They would surrender to you if the link with your fort were not cut. Select the fort and click the link to restore it.")
		: !alguno ? _("The General of your fort does not win them over yet. More Leadership, being of your King's nationality and a better reputation help.") : "";
}

static std::string por_que_se_va(int clase, int cual)
{
	if( clase == 'w' && foto_a_la_vista('u', cual) )
	{
		Unit *u = (Unit *) unit_array.get_ptr(cual);
		bool espia = u->spy_recno && spy_array[u->spy_recno]->true_nation_recno == nation_array.player_recno;		// de uno propio se ve la de espía, que es otra
		return u->is_own() && u->nation_recno == nation_array.player_recno && !espia ? texto_limpio(por_que_se_va(u)) : "";
	}
	int recno = cual / 100;
	if( clase == 'P' )
		return recno >= 1 && recno <= town_array.size() && !town_array.is_deleted(recno) && nation_array.player_recno && town_array[recno]->nation_recno == nation_array.player_recno
			&& cual % 100 >= 1 && cual % 100 <= MAX_RACE ? texto_limpio(por_que_se_va(town_array[recno], cual % 100).c_str()) : "";
	return clase == 'W' && recno >= 1 && recno <= firm_array.size() && !firm_array.is_deleted(recno) && firm_array[recno]->own_firm()
		? texto_limpio(por_que_se_va(firm_array[recno], cual % 100)) : "";
}

// ------------------------------------------------------------------ para qué sirve un edificio

// Lo que dice de él la Enciclopedia. raza: la de quien lo construye, que en una sede dice cuál es
static std::string para_que_sirve(int tipo, int raza)
{
	static const struct { int tipo; const char *lamina; } laminas[] = { { FIRM_FACTORY, "FACTORY" }, { FIRM_INN, "INN" }, { FIRM_MARKET, "MARKET" }, { FIRM_CAMP, "FORT" },
		{ FIRM_MINE, "MINE" }, { FIRM_RESEARCH, "SCIENCE" }, { FIRM_WAR_FACTORY, "WARFACT" }, { FIRM_HARBOR, "HARBOR" } };
	const EncyText *lamina = NULL;
	if( tipo == FIRM_BASE && raza >= 1 && raza <= MAX_RACE )
		lamina = ency_text(ENCY_SEATS, race_res[raza]->code);
	for( const auto &l : laminas )
		if( l.tipo == tipo )
			lamina = ency_text(ENCY_STRUCTURES, l.lamina);
	std::string s;
	for( const char *const *p = lamina ? lamina->para_array : NULL; p && *p; p++ )
		s += (s.empty() ? "" : "\n") + texto_limpio(_(*p));
	return s;
}

// Las clases, en sim.h: SimApi::nombre
std::string frase(int clase, int cual)
{
	switch( clase )
	{
	case 'd': return por_que_parado(cual);
	case 'w':
	case 'W':
	case 'P': return por_que_se_va(clase, cual);
	case 'E': return foto_a_la_vista('p', cual) ? texto_limpio(por_que_no_se_entrega(town_array[cual])) : "";
	case 'F': return para_que_sirve(cual % 100, cual / 100);
	case 'b': return texto_de_boton(cual);
	case 'v': return texto_limpio(texto_de_motivo(cual));
	case 'l': return texto_limpio(donde_construir_eso(cual));
	case 'c': return texto_limpio(date.date_str(info.game_date-cual, 1));
	case 'y': return final_de_la_partida();
	case 'Q': return cual >= 1 && cual <= spy_array.size() && !spy_array.is_deleted(cual) && nation_array.player_recno
			&& spy_array[cual]->true_nation_recno == nation_array.player_recno ? texto_limpio(race_res[spy_array[cual]->race_id]->get_name(spy_array[cual]->name_id)) : "";
	case 'q': return cual >= 1 && cual <= spy_array.size() && !spy_array.is_deleted(cual) && nation_array.player_recno
			&& spy_array[cual]->true_nation_recno == nation_array.player_recno && spy_array[cual]->spy_place != SPY_MOBILE
			? texto_limpio(spy_array[cual]->action_str()) : "";
	}
	return "";
}
