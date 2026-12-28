/*
 * Seven Kingdoms: Ancient Adversaries
 *
 * Copyright 1997,1998 Enlight Software Ltd.
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 2 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <http://www.gnu.org/licenses/>.
 *
 */

//Filename    : AM.CPP
//Description : Ambition Entry Program

#include <HandOver.h>
#include <LoadCheck.h>
#include <ALL.h>
#include <version.h>

#ifdef ENABLE_INTRO_VIDEO
#include <initguid.h>
#include <dshow.h>
#endif

#include <OANLINE.h>
#include <OAUDIO.h>
#include <OBATTLE.h>
#include <OBOX.h>
#include <OBULLET.h>
#include <OCONFIG.h>
#include <ODATE.h>
#include <OFIRM.h>
#include <OFLAME.h>
#include <OFONT.h>
#include <OGAME.h>
#include <OGAMESET.h>
#include <OGFILE.h>
#include <OGAMHALL.h>
#include <OGODRES.h>
#include <OHELP.h>
#include <OHILLRES.h>
#include <OIMGRES.h>
#include <OINFO.h>
#include <OMONSRES.h>
#include <OMOUSE.h>
#include <OMOUSECR.h>
#include <ONATION.h>
#include <ONEWS.h>
#include <OPLANT.h>
#include <OPOWER.h>
#include <ORACERES.h>
#include <OREBEL.h>
#include <OREMOTE.h>
#include <OSPATH.h>
#include <OSITE.h>
#include <OSPREUSE.h>
#include <OSPY.h>
#include <OSYS.h>
#include <OTALKRES.h>
#include <OTECHRES.h>
#include <OTERRAIN.h>
#include <OTOWN.h>
#include <OTownNetwork.h>
#include <OUNIT.h>
#include <OVGA.h>
#include <vga_util.h>
#ifdef ENABLE_INTRO_VIDEO
#include <OVIDEO.h>
#endif
#include <OWALLRES.h>
#include <OWORLD.h>
#include <OWEATHER.h>
#include <OTORNADO.h>
#include <OTUTOR.h>
#include <OSE.h>
#include <OSERES.h>
#include <OSNOWRES.h>
#include <OSNOWG.h>
#include <OROCKRES.h>
#include <OROCK.h>
#include <OEFFECT.h>
#include <OEXPMASK.h>
#include <OREGION.h>
#include <OWARPT.h>
#include <multiplayer.h>
#ifdef HAVE_LIBCURL
#include <WebService.h>
#endif
#include <OERRCTRL.h>
#include <OMUSIC.h>
#include <OLOG.h>
#include <OLONGLOG.h>
//### begin alex 3/10 ###//
#include <OGRPSEL.h>
//#### end alex 3/10 ####//
#include <OFIRMDIE.h>
#include <OCRC_STO.h>
// ###### begin Gilbert 23/10 #######//
#include <OOPTMENU.h>
#include <OINGMENU.h>
// ###### end Gilbert 23/10 #######//
#include <dbglog.h>
#include <CmdLine.h>
#include <LabelTest.h>
#include <LanguageMenu.h>
#include <LocaleRes.h>
#include <PlayerStats.h>
#include <SimView.h>
#include "gettext.h"
#include <ConfigAdv.h>

//-------- System class ----------//
//
// Only what the screen, the sound, the mouse and the network need. The objects of the
// game are in GameObjects.cpp.

Mouse             mouse;
MouseCursor       mouse_cursor;
Vga               vga;
VgaUtil           vga_util;
VgaBuf            vga_front, vga_back, vga_true_front;
#ifdef ENABLE_INTRO_VIDEO
Video             video;
#endif
Audio             audio;
Music             music;
MultiPlayer       mp_obj;
#ifdef HAVE_LIBCURL
WebService        ws;
#endif
Flame             flame[FLAME_GROW_STEP];
AnimLine          anim_line;
SECtrl            se_ctrl(&audio);
SERes             se_res;
//### begin alex 3/10 ###//
GroupSelect			group_select;
//#### end alex 3/10 ####//

//------- Resource class ----------//

Font              font_san, font_std, font_small, font_mid, font_news;
Font              font_hitpoint, font_bible, font_bard, font_copyright;

#if( defined(GERMAN) || defined(FRENCH) || defined(SPANISH) )
Font					font_hall;
#endif

Box               box;
ImageRes          image_icon, image_interface, image_menu,
						image_button, image_spict;
ImageRes          image_encyc;
ImageRes				image_tpict;
ImageRes				image_tutorial;
ImageRes				image_menu_plus;
ImageRes&			image_menu2 = image_menu_plus;
WallRes           wall_res;
ExploredMask      explored_mask;
Tutor             tutor;

//--------- Game Surface class ------------//

Power             power;
// ###### begin Gilbert 23/10 #######//
OptionMenu			option_menu;
InGameMenu			in_game_menu;
// ###### end Gilbert 23/10 #######//

//----------- Global Variables -----------//

char 	new_config_dat_flag=0;

DBGLOG_DEFAULT_CHANNEL(am);

//------- Define static functions --------//

static void extra_error_handler();
static void report_error(const char* errMsg);

//---------- Begin of function main ----------//
//
// Compilation constants:
//
// DEBUG  - normal debugging
// DEBUG2 - shortest path searching and unit action debugging
// DEBUG3 - debugging some functions (e.g. Location::get_loc()) which
//          will cause major slowdown.
//
int main(int argc, char **argv)
{
#ifdef USE_WINDOWS
	// the 387 as Linux leaves it, with all its bits: Windows can start with 53, and the rules would round in another way
	__asm__ volatile ("fninit");
#endif

	err.set_report_handler( report_error );
	sim_front = &sim_view;

	if (!sys.set_game_dir())
		return 1;
	locale_res.init();
	sys.set_config_dir();

	//try to read from CONFIG.DAT, moved to AM.CPP

	if( !config.load("CONFIG.DAT") )
	{
		new_config_dat_flag = 1;
		config.init();
	}
	config_adv.init();
	if( !language_menu.load_choice() && config_adv.locale[0] )
		locale_res.set_language(config_adv.locale);

	//----- read command line arguments -----//

	if( !cmd_line.init(argc, argv) )
		return 1;

#ifdef ENABLE_INTRO_VIDEO
	//----------- play movie ---------------//

	if( cmd_line.startup_mode == STARTUP_NORMAL )
	{
		String movieFileStr;
		movieFileStr = DIR_MOVIE;
		movieFileStr += "INTRO.AVI";

		video.set_skip_on_fail();

		// ###### begin Gilbert 29/10 #####//
		if( !misc.is_file_exist("SKIPAVI.SYS") && misc.is_file_exist(movieFileStr) )
		// ###### end Gilbert 29/10 #####//
		{
			//---------- play the movie now ---------//

			video.init();

			if( video.init_success )
			{
				video.play_until_end( movieFileStr, hInstance, 60 );
			}
			else
			{
				// display a message box (note:sys.main_hwnd is not valid)
				// MessageBox( NULL, "Cannot initialize ActiveMovie",
				//   "Seven Kingdoms", MB_OK | MB_ICONWARNING | MB_DEFBUTTON1 | MB_TASKMODAL );
			}

			video.deinit();
		}
	}
#endif // ENABLE_INTRO_VIDEO

	if( !sys.init() )
	{
		vga.save_status_report();
		return 1;
	}

	err.set_extra_handler( extra_error_handler );   // set extra error handler, save the game when a error happens

	switch( cmd_line.startup_mode )
	{
	case STARTUP_NORMAL:
		game.main_menu();
		break;
#ifndef DISABLE_MULTI_PLAYER
	case STARTUP_MULTI_PLAYER:
		game.multi_player_menu(1, cmd_line.join_host);
		break;
#endif
	case STARTUP_TEST:
		game.init();
		battle.run_test();
		game.deinit();
		break;
	case STARTUP_DEMO:
		mouse_cursor.set_icon(CURSOR_NORMAL);
		sys.disp_fps_flag = 1;
		config.help_mode = NO_HELP;
		game.init();
		game.game_mode = GAME_DEMO;
		info.init_random_seed(cmd_line.rnd);
		battle.run(0);
		game.deinit();
		break;
	case STARTUP_NEW_GAME:
		mouse_cursor.set_icon(CURSOR_NORMAL);
		game.game_mode = GAME_SINGLE_PLAYER;
		game.init();
		info.init_random_seed(cmd_line.rnd);
		battle.run(0);
		game.deinit();
		break;
	case STARTUP_TEST_LOAD:
		mouse_cursor.set_icon(CURSOR_NORMAL);
		if( game_file.load_game(sys.dir_config, cmd_line.test_load) != 1 )
		{
			sys.deinit();
			return 1;
		}
		sys.set_speed(cmd_line.game_speed >= 0 ? cmd_line.game_speed : config_adv.game_load_default_frame_speed, COMMAND_AUTO);
		battle.run_loaded();
		game.deinit();
		break;
	case STARTUP_HAND_OVER:
		mouse_cursor.set_icon(CURSOR_NORMAL);
		if( hand_over.has_game() )
		{
			if( !hand_over.load_game() )
			{
				sys.deinit();
				return 1;
			}
			hand_over.set_opened();
			battle.run_loaded();
			game.deinit();
			if( sys.signal_exit_flag != 1 )
				config.restore_player_config();
		}
		else
			hand_over.set_opened();
		if( sys.signal_exit_flag != 1 && cmd_line.enable_if )		// the player has left the game, not the program
			game.main_menu();
		hand_over.end_program();
		break;
	case STARTUP_CHECK_LOAD:
		run_load_check(cmd_line.check_load);
		break;
	case STARTUP_TEST_REPLAY:
		mouse_cursor.set_icon(CURSOR_NORMAL);
		battle.run_replay();
		break;
	case STARTUP_TEST_LABELS:
		if( !run_label_test(cmd_line.test_labels, cmd_line.test_report) )
		{
			sys.deinit();
			return 1;
		}
		break;
	case STARTUP_TEST_HELPS:
		run_help_test();
		break;
	default:
		game.main_menu();
		break;
	}

	sys.deinit();

	return 0;
}
//---------- End of function main ----------//


//------- Begin of function extra_error_handler -----------//

static void extra_error_handler()
{
	if( game.game_mode != GAME_SINGLE_PLAYER )
		return;

	game_file_array.save_new_game("ERROR.SAV");  // save a new game immediately without prompting menu

	box.msg( _("Error encountered. The game has been saved to ERROR.SAV") );
}
//----------- End of function extra_error_handler -------------//


//------- Begin of function report_error -----------//
//
// Show an error, and close the screen and the sound.
//
static void report_error(const char* errMsg)
{
	if( sys.init_flag && cmd_line.enable_if )
		box.msg( errMsg, 0 );
	else
		sys.show_error_dialog( "%s\n", errMsg );

	sys.deinit_directx();
}
//----------- End of function report_error -------------//
