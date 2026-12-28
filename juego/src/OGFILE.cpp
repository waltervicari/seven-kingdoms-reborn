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

//Filename    : OGFILE.CPP
//Description : Object Game file, save game and restore game

#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <sys/stat.h>

#ifdef USE_WINDOWS
#include <objbase.h>
#endif

#include <OGFILE.h>
#include <OFILE.h>
#include <OSTR.h>
#include <ONATION.h>
#include <OFIRM.h>
#include <OFIRMA.h>
#include <OHILLRES.h>
#include <OPLANT.h>
#include <OREGION.h>
#include <OROCK.h>
#include <OSITE.h>
#include <OTERRAIN.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OWORLD.h>
#include <OGAME.h>
#include <OTownNetwork.h>
#include <OINFO.h>
#include <OMISC.h>
#include <OSYS.h>
#include <CharConv.h>
#include <dbglog.h>
#include "gettext.h"
#include <OGF_REC.h>
#include <SimFront.h>
#include "posix_string_compat.h"

DBGLOG_DEFAULT_CHANNEL(GameFile);

enum { ERROR_NONE = 0,
	ERROR_CREATE,
	ERROR_WRITE_HEADER,
	ERROR_WRITE_DATA,
	ERROR_OPEN,
	ERROR_FILE_HEADER,
	ERROR_FILE_FORMAT,
	ERROR_FILE_CORRUPTED,
};

static int last_status = ERROR_NONE;

#define NEW_FILE_NAME  "SAVING.TMP"		// not *.SAV nor *.SVM: it is not in the list of saved games

static void posix_to_filetime(time_t t, GameFileDate* gameFileDate);
static int  unit_is_there(int unitRecno, int xLoc, int yLoc);
static int  map_is_whole();


//-------- Begin of function GameFile::save_game --------//
//
// Saves the current game under the given filePath.
// On error, returns false.
//
// It is written with another name, which is not one of a saved game, and renamed when
// it is whole. If something fails, the game which was there is still there.
//
// [char*] olderFileName - if there is a game with that name already, it is kept with
//                         this other one, over the one that is there
//
int GameFile::save_game(const char* fileName, const char* olderFileName)
{
	FilePath fullPath(sys.dir_config), newPath(sys.dir_config), olderPath(sys.dir_config);
	File file;
	bool fileOpened = false;

	last_status = ERROR_NONE;

	if( fileName )
		strcpy(file_name, fileName);

	fullPath += file_name;
	newPath += NEW_FILE_NAME;
	if( olderFileName )
		olderPath += olderFileName;
	if( fullPath.error_flag || newPath.error_flag || olderPath.error_flag )
	{
		last_status = ERROR_CREATE;
		return 0;
	}

	int rc = file.file_create(newPath, 0, 1); // 0=tell File don't handle error itself
												// 1=allow the writing size and the read size to be different
	if( !rc )
		last_status = ERROR_CREATE;
	else
		fileOpened = true;

	if( rc )
	{
		save_process();      // process game data before saving the game
		sim_front->store_view();

		rc = write_game_header(&file);    // write saved game header information

		if( !rc )
			last_status = ERROR_WRITE_HEADER;

		if( rc )
		{
			rc = write_file(&file);

			if( !rc )
				last_status = ERROR_WRITE_DATA;
		}
	}

	if( !file.file_close() && rc )
	{
		last_status = ERROR_WRITE_DATA;
		rc = 0;
	}

	//------- it is whole, it can take its place ---------//

	if( rc && olderFileName && misc.is_file_exist(fullPath) )
		rc = File::file_move(fullPath, olderPath);

	if( rc )
		rc = File::file_move(newPath, fullPath);

	if( !rc && last_status == ERROR_NONE )
		last_status = ERROR_CREATE;

	//------- when saving error ---------//

	if( !rc )
	{
		if (fileOpened) remove( newPath );         // delete the file as it is not complete
	}

	return rc != 0;
}
//--------- End of function GameFile::save_game --------//


//-------- Begin of function unit_is_there --------//
//
// The locations of a unit are cleared when it leaves, by its own position. So if it is
// not there, its number stays in the map after the unit no longer exists.
//
static int unit_is_there(int unitRecno, int xLoc, int yLoc)
{
	Unit *unitPtr = (Unit*) unit_array.get_ptr(unitRecno);

	if( !unitPtr )
		return 0;

	int dx = xLoc - unitPtr->next_x_loc(), dy = yLoc - unitPtr->next_y_loc();

	return dx >= 0 && dy >= 0 && dx < unitPtr->sprite_info->loc_width && dy < unitPtr->sprite_info->loc_height;
}
//--------- End of function unit_is_there ---------//


//-------- Begin of function map_is_whole --------//
//
// return: 0 if a location of the map which has just been loaded has something that does
//         not exist. The file is damaged: the game would end when a unit gets there.
//
static int map_is_whole()
{
	for( int i = 0; i < world.max_x_loc*world.max_y_loc; i++ )
	{
		Location *locPtr = world.loc_matrix+i;
		int xLoc = i%world.max_x_loc, yLoc = i/world.max_x_loc;
		int recno = locPtr->cargo_recno, isWhole;
		Town *townPtr;
		Firm *firmPtr;

		switch( locPtr->loc_flag & LOCATE_BLOCK_MASK )
		{
		case 0:
			isWhole = !recno || unit_is_there(recno, xLoc, yLoc);
			break;
		case LOCATE_IS_HILL:
			isWhole = recno >= 0 && recno <= hill_res.hill_block_count && locPtr->extra_para <= hill_res.hill_block_count;
			break;
		case LOCATE_IS_PLANT:
			isWhole = locPtr->extra_para >= 1 && locPtr->extra_para <= plant_res.plant_bitmap_count;
			break;
		case LOCATE_IS_TOWN:
			townPtr = (Town*) town_array.get_ptr(recno);
			isWhole = townPtr && xLoc >= townPtr->loc_x1 && xLoc <= townPtr->loc_x2 && yLoc >= townPtr->loc_y1 && yLoc <= townPtr->loc_y2;
			break;
		case LOCATE_IS_FIRM:
			firmPtr = (Firm*) firm_array.get_ptr(recno);
			isWhole = firmPtr && xLoc >= firmPtr->loc_x1 && xLoc <= firmPtr->loc_x2 && yLoc >= firmPtr->loc_y1 && yLoc <= firmPtr->loc_y2;
			break;
		case LOCATE_IS_WALL:
			isWhole = 1;
			break;
		case LOCATE_IS_ROCK:
			isWhole = recno >= 1 && recno <= rock_array.size();
			break;
		default:
			isWhole = 0;
		}

		// where there is something built or grown nobody walks: seek_path would take its number for one of a unit

		if( !isWhole
			|| (locPtr->loc_flag & LOCATE_BLOCK_MASK) && (locPtr->loc_flag & (LOCATE_WALK_LAND | LOCATE_WALK_SEA))
			|| locPtr->air_cargo_recno && !unit_array.get_ptr(locPtr->air_cargo_recno)
			|| locPtr->terrain_id < 1 || locPtr->terrain_id > terrain_res.terrain_count
			|| locPtr->power_nation_recno < 0 || locPtr->power_nation_recno > MAX_NATION
			|| locPtr->region_id > region_array.region_info_count
			|| locPtr->site_recno() > site_array.size()
			|| locPtr->dirt_recno() > dirt_array.size() )
		{
			ERR("saved game: location %d,%d has something that does not exist\n", xLoc, yLoc);
			return 0;
		}
	}
	return 1;
}
//--------- End of function map_is_whole ---------//


//-------- Begin of function GameFile::load_game --------//
//
// return : <int> 1 - loaded successfully.
//                0 - not loaded.
//               -1 - error and partially loaded
//
int GameFile::load_game(const char* base_path, const char* fileName)
{
	FilePath fullPath(base_path);
	File file;
	int  rc=1;

	last_status = ERROR_NONE;

	if( fileName )
		strcpy(file_name, fileName);

	fullPath += file_name;
	if( fullPath.error_flag )
	{
		last_status = ERROR_OPEN;
		return 0;
	}

	sim_front->load_begin();

	if( rc && !file.file_open(fullPath, 0, 1) ) // 0=tell File don't handle error itself
	{
		rc = 0;
		last_status = ERROR_OPEN;
	}

	//-------- read in the GameFile class --------//

	if( rc )
	{
		if( !file.file_read(&gf_rec, sizeof(GameFileHeader)) )	// read the whole object from the saved game file
		{
			rc = 0;
			last_status = ERROR_FILE_HEADER;
		}

		read_record(&gf_rec.game_file);

		if( !validate_header() )
		{
			rc = 0;
			last_status = ERROR_FILE_FORMAT;
		}
	}

	//--------------------------------------------//
																  // 1=allow the writing size and the read size to be different
	if( rc )
	{
		config.keep_player_config();		// the game is played with the config saved in it

		config.terrain_set = terrain_set;

		game.deinit(1);		// deinit last game first, 1-it is called during loading of a game
		game.init(1);			// init game

		//-------- read in saved game ----------//

		switch( read_file(&file) )
		{
		case 1:
			rc = 1;
			// File::file_read() gives zeros when the file is shorter than it was. And the map is most of the file

			if( feof(file.file_handle) || !map_is_whole() )
			{
				rc = -1;
				last_status = ERROR_FILE_CORRUPTED;
			}
			break;
		case -1:
			rc = -1;		// the last game is no longer there
			last_status = ERROR_FILE_FORMAT;
			break;
		case 0:
		default:
			rc = -1;
			last_status = ERROR_FILE_CORRUPTED;
		}

		config.set_loaded_config();

		if( rc > 0 )
		{
			load_process();           // process game data after loading the game
			
			//------- create the town network --------//
			town_network_array.recreate_after_load();
		}
	}

	file.file_close();

	sim_front->load_end();

	//---------------------------------------//

	if (rc > 0)
	{
		strncpy(scenario_file_name, file_name, FilePath::MAX_FILE_PATH);
		scenario_file_name[FilePath::MAX_FILE_PATH] = 0;
	}

	return rc;
}
//--------- End of function GameFile::load_game --------//


//------- Begin of function GameFile::set_file_name -------//
//
// Set the game file name of current save game, called by
// GameFile::save_game().
//
// e.g. ENLI_001.SAV - the first saved game of the group "Enlight Enterprise"
//
void GameFile::set_file_name()
{
	enum { NAME_PREFIX_LEN = 4,    // Maximum 4 characters in name prefix, e.g. "ENLIG" for "Enlight Enterprise"
			 NAME_NUMBER_LEN = 3  };

	String str, str2;
	int    i;
	char   namePrefix[NAME_PREFIX_LEN+1];
	const char* baseName;        // the long name which the file name is based on

	baseName = nation_array.player_recno ? (~nation_array)->king_name() : config.disp_player_name(config.player_name);		// there is no kingdom of the player in a demo or after losing it

	//--------- add the group name prfix ----------//

	file_name_letters( namePrefix, baseName, NAME_PREFIX_LEN );

	str = namePrefix;

	//----- add tailing characters if prefix len < NAME_PREFIX_LEN+1 ---//

	while( str.len() < NAME_PREFIX_LEN+1 )       // +1 is the "_" between the name and the number
		str += "_";

	//---- find the saved game number for this saved game ----//

	int       curNumber, lastNumber=0;
	GameFile* gameFile;

	for( i=1 ; i<=game_file_array.size() ; i++ )
	{
		gameFile = game_file_array[i];

		// ##### begin Gilbert 3/10 ########//
		// if( memcmp(gameFile->file_name, str, NAME_PREFIX_LEN)==0 )
		if( strnicmp(gameFile->file_name, str, NAME_PREFIX_LEN)==0 )
		// ##### end Gilbert 3/10 ########//
		{
			//------------------------------------------------//
			//
			// if there is a free number in the middle of the list
			// (left by being deleted game), use this number.
			//
			//------------------------------------------------//

			curNumber = atoi( gameFile->file_name+NAME_PREFIX_LEN+1 );      // +1 is to pass the "_" between the name and the number

			if( curNumber > lastNumber+1 )   // normally, curNumber should be lastNumber+1
				break;

			lastNumber = curNumber;
		}
	}

	//------- add saved game number after the prefix --------//

	str2 = misc.num_to_str(lastNumber+1);    // use the next number after the last number, without separators

	for( i=NAME_NUMBER_LEN-str2.len() ; i>0 ; i-- )   // add "0" before the number if the len of the number < NAME_NUMBER_LEN
		str += "0";

	str += str2;
	str += ".SAV";

	//----- copy the string to file_name ------//

	strncpy( file_name, str, FilePath::MAX_FILE_PATH );

	file_name[FilePath::MAX_FILE_PATH] = 0;
}
//--------- End of function GameFile::set_file_name -------//


//-------- Begin of function GameFile::read_game_header --------//
//
// Reads the header of the given file and returns 1 if successful.
//
int GameFile::read_game_header(const char* filePath)
{
	File file;

	if( !file.file_open(filePath, 0, 1) )
		return 0;

	if( !file.file_read(&gf_rec, sizeof(GameFileHeader)) )
	{
		file.file_close();
		return 0;
	}

	read_record(&gf_rec.game_file);

	if( !validate_header() )
	{
		file.file_close();
		return 0;
	}

	file.file_close();

	//--- version 2.15.6 didn't write the date, use the one of the file on the disk ---//

	struct stat fileStat;

	if( !file_date.dwLowDateTime && !file_date.dwHighDateTime && !stat(filePath, &fileStat) )
		posix_to_filetime(fileStat.st_mtime, &file_date);

	return 1;
}
//--------- End of function GameFile::read_game_header --------//


//-------- Begin of function GameFile::save_process -------//
//
// Make the game data ready for saving game
//
// Called before saving the game
//
void GameFile::save_process()
{
	//--------- set the total playing time --------//

	info.total_play_time += misc.get_time()-info.start_play_time;

	info.start_play_time  = misc.get_time();
}
//--------- End of function GameFile::save_process -------//


//-------- Begin of function GameFile::load_process -------//
//
// Make the game data ready after loading game
//
// Called after loading the game
//
void GameFile::load_process()
{
	info.start_play_time = misc.get_time();       // the time player start playing the game
	config.disable_ai_flag = 0;

	sim_front->restore_view();

	firm_array.update_firm_links();
	town_array.update_town_links();
}
//--------- End of function GameFile::load_process -------//


static void posix_to_filetime(time_t t, GameFileDate* gameFileDate)
{
	uint64_t t2 = (uint64_t)t;
	t2 *= 10000000ULL;
	t2 += 11644473600000ULL * 10000;
	gameFileDate->dwLowDateTime = (uint32_t)t2;
	gameFileDate->dwHighDateTime = (uint32_t)(t2 >> 32);
}


//------- Begin of function GameFile::write_game_header -------//
//
// Write saved game header info to the saved game file.
//
// Return : <int> 1 - file written successfully
//                0 - not successful
//
int GameFile::write_game_header(File* filePtr)
{
	class_size = sizeof(GameFileHeader);

	Nation* playerNation = ~nation_array;

	if( playerNation )
	{
		config.store_player_name( player_name, playerNation->king_name() );

		race_id      = playerNation->race_id;
		nation_color = playerNation->nation_color;
	}
	else		// a demo, or the player has lost the kingdom and is just observing
	{
		config.store_player_name( player_name, config.disp_player_name(config.player_name) );

		race_id      = config.race_id ? config.race_id : 1;		// 0-random
		nation_color = game.color_remap_array[config.player_nation_color].main_color;
	}

	terrain_set  = config.terrain_set;

	game_date    = info.game_date;

	//----- set the file date ------//

#ifdef USE_WINDOWS
	SYSTEMTIME sysTime;
	GetSystemTime(&sysTime);
	SystemTimeToFileTime(&sysTime, (FILETIME*)&file_date);
#elif defined USE_POSIX
	posix_to_filetime(time(NULL), &file_date);
#else
	file_date.dwLowDateTime = 0;
	file_date.dwHighDateTime = 0;
#endif

	//------- write GameFile to the saved game file -------//

	write_record(&gf_rec.game_file);
	return filePtr->file_write(&gf_rec, sizeof(GameFileHeader));     // write the whole object to the saved game file
}
//--------- End of function GameFile::write_game_header -------//


//--------- Begin of function GameFile::validate_header -------//
int GameFile::validate_header()
{
	return class_size == sizeof(GameFileHeader) && terrain_set > 0;
}
//--------- End of function GameFile::validate_header -------//


//--------- Begin of function GameFile::status_str -------//
const char *GameFile::status_str()
{
	switch(last_status)
	{
	case ERROR_NONE:
		return _("Success");
	case ERROR_CREATE:
		return _("Error creating saved game file");
	case ERROR_WRITE_HEADER:
		return _("Error creating saved game header");
	case ERROR_WRITE_DATA:
		return _("Error writing saved game data");
	case ERROR_OPEN:
		return _("Cannot open save game file");
	case ERROR_FILE_HEADER:
		return _("Cannot read file header");
	case ERROR_FILE_FORMAT:
		return _("Incompatible save game");
	case ERROR_FILE_CORRUPTED:
		return _("Load game error");
	}
	err_here();
	return "";
}
//--------- End of function GameFile::status_str -------//
