/*
 * Seven Kingdoms: Ancient Adversaries
 *
 * Copyright 2018 Jesse Allen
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

//Filename    : CmdLine.cpp
//Description : Command line processing

#include <CmdLine.h>
#include <CharConv.h>
#include <ConfigAdv.h>
#include <HandOver.h>
#include <OCONFIG.h>
#include <OSYS.h>
#include <TextCheck.h>
#include <gettext.h>

CmdLine::CmdLine()
{
	enable_audio = 1;
	enable_if = 1;
	rnd = 0;
	game_speed = -1;
	startup_mode = STARTUP_NORMAL;
	join_host = NULL;
	test_frames = 0;
	test_report = NULL;
	test_labels = NULL;
	test_language = NULL;
	test_state = NULL;
	test_interval = 10;
	test_save = NULL;
	test_load = NULL;
	check_load = NULL;
}

CmdLine::~CmdLine()
{
}

static int have_arg(int i, int argc, const char *option)
{
	if( i >= argc - 1 )
	{
		sys.show_error_dialog(_("The command line option %s requires an argument."), option);
		return 0;
	}
	return 1;
}

// The number of kingdoms counts the one of the player
static int set_test_game(const char *option, const char *value)
{
	int difficulty, nationCount;
	if( sscanf(value, "%d:%d", &difficulty, &nationCount) != 2
		|| difficulty < OPTION_VERY_EASY || difficulty > OPTION_VERY_HARD
		|| nationCount < 1 || nationCount > MAX_NATION )
	{
		sys.show_error_dialog(_("The command line option %s requires an argument."), option);
		return 0;
	}
	config.change_difficulty(difficulty);
	config.ai_nation_count = nationCount-1;
	return 1;
}

static int set_startup_mode(StartupMode mode)
{
	if( cmd_line.startup_mode != STARTUP_NORMAL )
	{
		sys.show_error_dialog(_("Multiple startup mode options present on the command line."));
		return 0;
	}
	cmd_line.startup_mode = mode;
	return 1;
}

// Command line paramters:
// -demo
//   Start a new game in observer mode
// -host
//   Begin the program by hosting a multiplayer match
// -join <named or ip address>
//   Begin the program by attempting to connect to the specified address.
// -name <player name>
//   Set the name you wish to be known as.
// -speed <game speed>
//   Set the initial game speed (not for multiplayer)
// -newgame
//   Start a single player game right away with the saved settings
// -handover <folder>
//   The 3D front gives its game to this program, and waits to go on with it
//   when it ends (see HandOver.h)
// -checkload <file>
//   Only try if that saved game can be loaded, without screen nor sound. This
//   program runs itself with it before loading a game (see LoadCheck.h)
// -testframes <number of frames>
//   Quit after processing this many frames (see AutoTest.cpp)
// -testreport <file>
//   Write the state of the simulation periodically to a file, one JSON per line
// -testlabels <file>
//   Open the test screen of the translated labels (see LabelTest.cpp)
// -testlanguage <frame>:<language>[,<frame>:<language>...]
//   Change the language in the middle of the game, after processing those frames
// -teststate <file>
//   Write a checksum of each part of the state of the game (see StateHash.cpp)
//   periodically to a file, one line each time. The first one is before any frame
// -testinterval <number of frames>
//   How often -teststate writes
// -testgame <difficulty 0-4>:<number of kingdoms>
//   Settings of the game that starts with -demo or -newgame
// -testsave <frame>:<file>
//   Save the game in the config folder after processing that many frames
// -testload <file>
//   Continue right away a saved game of the config folder
// -testreplay
//   Watch the replay in NONAME.RPL of the config folder, as the R key of the main
//   menu, and quit when it ends
// -testtexts <file>
//   Report the texts that are cut or that run over something else (see TextCheck.h)
// -testhelps
//   With -testtexts, report the ones of all the help messages and quit
int CmdLine::init(int argc, char **argv)
{
	const char *lobbyJoinOption = "-join";
	const char *lobbyHostOption = "-host";
	const char *lobbyNameOption = "-name";
	const char *demoOption = "-demo";
	const char *noAudioOption = "-noaudio";
	const char *noIfOption = "-noif";
	const char *rndOption = "-rnd";
	const char *speedOption = "-speed";
	const char *windowOption = "-win";
	const char *newGameOption = "-newgame";
	const char *handOverOption = "-handover";
	const char *checkLoadOption = "-checkload";
	const char *testFramesOption = "-testframes";
	const char *testReportOption = "-testreport";
	const char *testLabelsOption = "-testlabels";
	const char *testLanguageOption = "-testlanguage";
	const char *testStateOption = "-teststate";
	const char *testIntervalOption = "-testinterval";
	const char *testGameOption = "-testgame";
	const char *testSaveOption = "-testsave";
	const char *testLoadOption = "-testload";
	const char *testReplayOption = "-testreplay";
	const char *testTextsOption = "-testtexts";
	const char *testHelpsOption = "-testhelps";
	for( int i = 1; i < argc; i++ )
	{
		if( !strcmp(argv[i], lobbyJoinOption) )
		{
			if( !have_arg(i, argc, lobbyJoinOption) )
				return 0;
			set_startup_mode(STARTUP_MULTI_PLAYER);
			join_host = argv[++i];
		}
		else if( !strcmp(argv[i], lobbyHostOption) )
		{
			set_startup_mode(STARTUP_MULTI_PLAYER);
		}
		else if( !strcmp(argv[i], lobbyNameOption) )
		{
			if( !have_arg(i, argc, lobbyNameOption) )
				return 0;
			copy_utf8(config.player_name, argv[++i], HUMAN_NAME_LEN);
		}
		else if( !strcmp(argv[i], demoOption) )
		{
			set_startup_mode(STARTUP_DEMO);
		}
		else if( !strcmp(argv[i], noAudioOption) )
		{
			enable_audio = 0;
		}
		else if( !strcmp(argv[i], noIfOption) )
		{
			if( cmd_line.startup_mode == STARTUP_DEMO
				|| cmd_line.startup_mode == STARTUP_NEW_GAME
				|| cmd_line.startup_mode == STARTUP_TEST_LOAD
				|| cmd_line.startup_mode == STARTUP_HAND_OVER
				|| cmd_line.startup_mode == STARTUP_TEST_REPLAY )
			{
				enable_audio = 0;
				enable_if = 0;
			}
		}
		else if( !strcmp(argv[i], rndOption) )
		{
			if( !have_arg(i, argc, rndOption) )
				return 0;
			rnd = atoi(argv[++i]);
		}
		else if( !strcmp(argv[i], speedOption) )
		{
			if( !have_arg(i, argc, speedOption) )
				return 0;
			game_speed = atoi(argv[++i]);
		}
		else if( !strcmp(argv[i], windowOption) )
		{
			config_adv.vga_full_screen = 0;
		}
		else if( !strcmp(argv[i], newGameOption) )
		{
			set_startup_mode(STARTUP_NEW_GAME);
		}
		else if( !strcmp(argv[i], handOverOption) )
		{
			if( !have_arg(i, argc, handOverOption) || !set_startup_mode(STARTUP_HAND_OVER) || !hand_over.init(argv[++i]) )
				return 0;
		}
		else if( !strcmp(argv[i], checkLoadOption) )
		{
			if( !have_arg(i, argc, checkLoadOption) || !set_startup_mode(STARTUP_CHECK_LOAD) )
				return 0;
			check_load = argv[++i];
			enable_audio = 0;
			enable_if = 0;
		}
		else if( !strcmp(argv[i], testFramesOption) )
		{
			if( !have_arg(i, argc, testFramesOption) )
				return 0;
			test_frames = atoi(argv[++i]);
		}
		else if( !strcmp(argv[i], testReportOption) )
		{
			if( !have_arg(i, argc, testReportOption) )
				return 0;
			test_report = argv[++i];
		}
		else if( !strcmp(argv[i], testLabelsOption) )
		{
			if( !have_arg(i, argc, testLabelsOption) )
				return 0;
			set_startup_mode(STARTUP_TEST_LABELS);
			test_labels = argv[++i];
		}
		else if( !strcmp(argv[i], testLanguageOption) )
		{
			if( !have_arg(i, argc, testLanguageOption) )
				return 0;
			test_language = argv[++i];
		}
		else if( !strcmp(argv[i], testStateOption) )
		{
			if( !have_arg(i, argc, testStateOption) )
				return 0;
			test_state = argv[++i];
		}
		else if( !strcmp(argv[i], testIntervalOption) )
		{
			if( !have_arg(i, argc, testIntervalOption) )
				return 0;
			test_interval = atoi(argv[++i]);
			if( test_interval < 1 )
				test_interval = 1;
		}
		else if( !strcmp(argv[i], testGameOption) )
		{
			if( !have_arg(i, argc, testGameOption) || !set_test_game(testGameOption, argv[++i]) )
				return 0;
		}
		else if( !strcmp(argv[i], testSaveOption) )
		{
			if( !have_arg(i, argc, testSaveOption) )
				return 0;
			test_save = argv[++i];
		}
		else if( !strcmp(argv[i], testLoadOption) )
		{
			if( !have_arg(i, argc, testLoadOption) )
				return 0;
			set_startup_mode(STARTUP_TEST_LOAD);
			test_load = argv[++i];
		}
		else if( !strcmp(argv[i], testReplayOption) )
		{
			set_startup_mode(STARTUP_TEST_REPLAY);
		}
		else if( !strcmp(argv[i], testTextsOption) )
		{
			if( !have_arg(i, argc, testTextsOption) )
				return 0;
			text_check.init(argv[++i]);
		}
		else if( !strcmp(argv[i], testHelpsOption) )
		{
			set_startup_mode(STARTUP_TEST_HELPS);
		}
	}
	return 1;
}
