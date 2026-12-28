/*
 * Seven Kingdoms: Ancient Adversaries - 7k-moderno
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
 */

//Filename    : HandOver.cpp
//Description : A game which goes from the 3D front to this program, and back

#include <string>
#include <stdio.h>
#include <string.h>
#ifdef USE_WINDOWS
#include <process.h>
#define getpid _getpid
#else
#include <unistd.h>
#endif
#include <SDL.h>

#include <CmdLine.h>
#include <ConfigAdv.h>
#include <HandOver.h>
#include <LocaleRes.h>
#include <OCONFIG.h>
#include <OF_HARB.h>
#include <OFILE.h>
#include <OFIRM.h>
#include <OGFILE.h>
#include <OINFO.h>
#include <OMISC.h>
#include <OREMOTE.h>
#include <OSYS.h>
#include <OTOWN.h>
#include <OTownNetwork.h>

enum { HAND_OVER_MARK = 0x314b3756 };		// it changes with what is written

extern short last_frame_speed;		// SysGame.cpp

HandOver hand_over;

HandOver::HandOver()
{
	memset(this, 0, sizeof(*this));
}

//------------ The state next to a saved game -----------//

// X.TRASPASO, for X.SAV
static std::string state_path(const char *gamePath)
{
	std::string path = gamePath;
	size_t dotPos = path.rfind('.');

	if( dotPos != std::string::npos && path.find('/', dotPos) == std::string::npos )
		path.resize(dotPos);
	return path + ".TRASPASO";
}

// Which game it is, to not mix it with another one
static void get_game_id(int32_t *idArray)
{
	idArray[0] = HAND_OVER_MARK;
	idArray[1] = info.random_seed;
	idArray[2] = sys.frame_count;
	idArray[3] = info.game_date;
	idArray[4] = misc.get_random_seed();
	idArray[5] = firm_array.size();
	idArray[6] = town_array.size();
}

enum { GAME_ID_COUNT = 7 };

typedef int (File::*TransferFP)(void*, unsigned);

// The same for writing and reading, so that one cannot have something that the other doesn't
static int transfer_links(File *filePtr, TransferFP transfer)
{
	#define TRANSFER(field)		if( !(filePtr->*transfer)(&(field), sizeof(field)) ) return 0

	int i;

	TRANSFER(misc2.random_seed);		// what the spies risk when a secret report is closed

	for( i=1 ; i<=firm_array.size() ; i++ )
	{
		if( firm_array.is_deleted(i) )
			continue;

		Firm *firmPtr = firm_array[i];

		TRANSFER(firmPtr->ai_link_checked);
		TRANSFER(firmPtr->linked_firm_count);
		TRANSFER(firmPtr->linked_town_count);
		TRANSFER(firmPtr->linked_firm_array);
		TRANSFER(firmPtr->linked_town_array);
		TRANSFER(firmPtr->linked_firm_enable_array);
		TRANSFER(firmPtr->linked_town_enable_array);

		if( firmPtr->firm_id == FIRM_HARBOR )
			TRANSFER(((FirmHarbor*) firmPtr)->link_checked);
	}

	for( i=1 ; i<=town_array.size() ; i++ )
	{
		if( town_array.is_deleted(i) )
			continue;

		Town *townPtr = town_array[i];

		TRANSFER(townPtr->ai_link_checked);
		TRANSFER(townPtr->linked_firm_count);
		TRANSFER(townPtr->linked_town_count);
		TRANSFER(townPtr->linked_firm_array);
		TRANSFER(townPtr->linked_town_array);
		TRANSFER(townPtr->linked_firm_enable_array);
		TRANSFER(townPtr->linked_town_enable_array);
	}

	#undef TRANSFER
	return 1;
}

int HandOver::write_state(const char *gamePath)
{
	std::string statePath = state_path(gamePath);
	const char *filePath = statePath.c_str();
	File file;
	int32_t idArray[GAME_ID_COUNT];

	if( !file.file_create(filePath, 0) )
		return 0;

	get_game_id(idArray);
	int rc = file.file_write(idArray, sizeof(idArray))
		&& transfer_links(&file, &File::file_write)
		&& town_network_array.write_file(&file)
		&& file.file_put_long(HAND_OVER_MARK);
	if( !file.file_close() )
		rc = 0;

	if( !rc )
		remove(filePath);
	return rc;
}

int HandOver::read_state(const char *gamePath)
{
	std::string statePath = state_path(gamePath);
	const char *filePath = statePath.c_str();
	File file;
	int32_t idArray[GAME_ID_COUNT], savedArray[GAME_ID_COUNT];

	if( !misc.is_file_exist(filePath) || !file.file_open(filePath, 0) )
		return 0;

	get_game_id(idArray);
	if( !file.file_read(savedArray, sizeof(savedArray)) || memcmp(idArray, savedArray, sizeof(idArray)) )
		return 0;

	// the mark at the end tells that nothing is missing

	long startPos = file.file_pos();
	file.file_seek(-(long) sizeof(int32_t), SEEK_END);
	if( file.file_get_long() != HAND_OVER_MARK )
		return 0;
	file.file_seek(startPos);

	return transfer_links(&file, &File::file_read) && town_network_array.read_file(&file);
}

//------------ This program, started by the front -----------//

int HandOver::path(FilePath &filePath, const char *fileName)
{
	filePath += fileName;
	return !filePath.error_flag;
}

// IDA.TXT has a word and its values in each line
int HandOver::init(const char *folderPath)
{
	if( strlen(folderPath) + 2 > sizeof(folder) )
		return 0;
	strcpy(folder, folderPath);
	if( folder[0] && folder[strlen(folder)-1] != '/' )
		strcat(folder, "/");

	FilePath filePath(folder);
	FILE *file = path(filePath, "IDA.TXT") ? fopen(filePath, "r") : NULL;
	if( !file )
		return 0;

	char line[200], language[32];

	speed = -1;
	while( fgets(line, sizeof(line), file) )
	{
		if( sscanf(line, "idioma %31s", language) == 1 )
			locale_res.set_language(language);
		else if( sscanf(line, "ventana %d %d %d %d", window_area, window_area+1, window_area+2, window_area+3) == 4 )
			has_window = 1;
		else if( !strncmp(line, "entera", 6) )
			full_screen = 1;
		else
			sscanf(line, "velocidad %d %d", &speed, &speed_before_pause);
	}
	fclose(file);

	active_flag = 1;
	if( has_window )		// as the front is
	{
		config_adv.vga_full_screen = full_screen;
		if( full_screen )
			config_adv.vga_full_screen_desktop = 1;
	}
	return 1;
}

int HandOver::window_pos(int isY, int size)
{
	return has_window ? window_area[isY] + (window_area[isY+2] - size) / 2 : SDL_WINDOWPOS_UNDEFINED;
}

int HandOver::has_game()
{
	FilePath filePath(folder);
	return path(filePath, "IDA.SAV") && misc.is_file_exist(filePath);
}

int HandOver::load_game()
{
	FilePath filePath(folder);
	if( !path(filePath, "IDA.SAV") || game_file.load_game(folder, "IDA.SAV") != 1 )
		return 0;

	read_state(filePath);

	if( speed > 0 )
		sys.set_speed(speed, COMMAND_AUTO);
	else if( speed == 0 )		// paused
	{
		config.frame_speed = 0;
		last_frame_speed = speed_before_pause;
	}
	return 1;
}

void HandOver::set_opened()
{
	write_text("ABIERTA.TXT", has_game(), info.random_seed, config.frame_speed, last_frame_speed);
}

void HandOver::go_back()
{
	going_back_flag = 1;
	sys.signal_exit_flag = 1;
}

// It is written with another name and renamed, so that there is always a whole one
int HandOver::save_game(const char *fileName)
{
	FilePath newPath(folder), filePath(folder);
	if( !path(newPath, "NUEVA.SAV") || !path(filePath, fileName) )
		return 0;

	// another object, and not game_file: that one remembers the last file of the player
	static GameFile gameFile;
	char dirConfig[sizeof(sys.dir_config)];

	strcpy(dirConfig, sys.dir_config);
	strcpy(sys.dir_config, folder);
	int rc = gameFile.save_game("NUEVA.SAV");
	strcpy(sys.dir_config, dirConfig);

	if( !rc )
		fprintf(stderr, "-handover: %s\n", gameFile.status_str());
	else if( write_state(newPath) )
	{
		// without the old state in between: it is of another game, and then it is not read

		std::string newState = state_path(newPath), filePathState = state_path(filePath);
		remove(filePathState.c_str());
		rc = File::file_move(newPath, filePath) && File::file_move(newState.c_str(), filePathState.c_str());
	}
	else
		rc = 0;

	if( !rc )
		remove_game("NUEVA.SAV");
	return rc;
}

void HandOver::remove_game(const char *fileName)
{
	FilePath filePath(folder);
	if( !path(filePath, fileName) )
		return;
	remove(filePath);
	remove(state_path(filePath).c_str());
}

void HandOver::auto_save()
{
	save_game("SOLA.SAV");
}

// If the player closes the program in the middle of a game, it goes on in the front. Not if
// the player has left the game (2). If it cannot be saved, the program doesn't end: the
// caller has to tell it, see HandOverMenu::disp_not_saved()
int HandOver::end_game()
{
	int savedFlag = 0;

	if( sys.signal_exit_flag == 1 && !game_left_flag && !remote.is_enable() && !remote.is_replay() )
		savedFlag = !game_broken_flag && save_game("VUELTA.SAV") ? 1 : -1;

	if( savedFlag != 1 )
		remove_game("VUELTA.SAV");

	if( savedFlag == -1 && !game_broken_flag && cmd_line.enable_if )
	{
		sys.signal_exit_flag = 0;
		going_back_flag = 0;
		return 0;
	}

	game_saved = savedFlag;
	game_left_flag = 0;
	end_seed = info.random_seed;
	end_speed = config.frame_speed;
	end_speed_before_pause = last_frame_speed;
	return 1;
}

// The last thing: the front looks at VUELTA.TXT to know that everything went well
void HandOver::end_program()
{
	write_text("VUELTA.TXT", game_saved, end_seed, end_speed, end_speed_before_pause);
}

int HandOver::write_text(const char *fileName, int gameSaved, int seed, int frameSpeed, int speedBeforePause)
{
	FilePath newPath(folder), filePath(folder);
	FILE *file = path(newPath, "NUEVA.TXT") && path(filePath, fileName) ? fopen(newPath, "w") : NULL;
	if( !file )
		return 0;

	fprintf(file, "partida %d\nsemilla %d\nidioma %s\nvelocidad %d %d\nproceso %d\nfin\n", gameSaved, seed,
		locale_res.language, frameSpeed, speedBeforePause, (int) getpid());
	int rc = !ferror(file);
	if( fclose(file) )
		rc = 0;
	if( rc )
		rc = File::file_move(newPath, filePath);
	if( !rc )
		remove(newPath);
	return rc;
}
