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


//Filename    : SimFront.h
//Description : What the simulation asks for while a game is created, loaded or saved, and when the program starts
//
// During a step the rules leave their events in a queue (SimEvent.h). That is not
// enough here: a progress bar has to be drawn while the map is being generated, and
// the pictures of a game have to be loaded with it. So whoever shows the game derives
// a class from this one and sets sim_front before the first game: before the language is
// chosen and config.txt is read, if they matter to it. For the 2D interface it is SimView,
// see SimViewGame.cpp.
//
// These functions never change the game, and they never use misc.random(). By default
// they do nothing: without a front the game is the same, and in its saved file only
// saved_view and the colors of the outlines are different.

#ifndef __SIMFRONT_H
#define __SIMFRONT_H

#include <stdint.h>
#include <OPOWER.h>		// for MAX_KEY_STR

enum KeyEventType : int;

class File;
class Plasma;
struct SDL_Color;

//--------- Define struct SavedView ----------//
//
// Where the player was looking at and what he was doing: it is in the saved games, in the
// middle of the data of the game, and the rules don't use it. The front fills it before a
// game is saved and looks at it after one is loaded. Without a front it goes from the file
// which was loaded to the one which is saved, or it is as in a new game.

struct SavedView
{
	//------- where the map is -------//

	char  map_mode, power_mode;					// see MapMatrix
	int   cur_x_loc, cur_y_loc;					// the upper left corner of the area which is displayed

	int   init_lightning, vibration;				// see ZoomMatrix
	short lightning_x1, lightning_y1, lightning_x2, lightning_y2;

	//------- the order which is being given, see Power -------//

	int   command_id, command_unit_recno, command_para;
	char  win_opened, enable_flag;
	int   key_str_pos[MAX_KEY_STR];

	//------- the page of the lesson, see Tutor -------//

	short cur_tutor_id, cur_text_block_id;

public:
	SavedView()		{ init(); }

	void  init();

	int   write_map(File* filePtr);
	int   read_map(File* filePtr);
	int   write_power(File* filePtr);
	int   read_power(File* filePtr);
	int   write_tutor(File* filePtr);
	int   read_tutor(File* filePtr);

private:
	void  write_record(PowerGF *r);
	void  read_record(PowerGF *r);
};

extern SavedView saved_view;

//---------- Define class SimFront -----------//

class SimFront
{
public:
	//--- a game begins or ends. isLoading: 1 - the one which is about to be read from a file, or the one which it replaces ---//

	virtual void game_init_begin(int isLoading)		{}
	virtual void game_init_end(int isLoading)			{}
	virtual void game_deinit_begin(int isLoading)	{}
	virtual void game_deinit_end(int isLoading)		{}

	//--- a new game is being created. section: 0 - the map, 1 - the kingdoms ---//

	virtual void create_progress(int curStep, int maxStep, int section)	{}

	virtual void map_heights(const Plasma& heightMap)	{}		// how high each corner of the locations is. The game doesn't keep it

	virtual void map_ready()			{}		// world.loc_matrix is another one. It is also called while a game is being loaded

	//--- a game is being read from a file, or written ---//

	virtual void load_begin()			{}
	virtual void load_end()				{}
	virtual void file_progress()		{}		// before each part of the file

	virtual void store_view()			{}		// fill saved_view, which is going to be saved
	virtual void restore_view()		{}		// the game has been loaded, with saved_view

	//--- which sounds are heard, and how loud (SERes, DsVolume). The rules don't need it ---//

	virtual void view_center(int* xLoc, int* yLoc)	{ *xLoc = *yLoc = 0; }		// the location that the player is looking at

	virtual int  wav_volume()			{ return 100; }		// 0 to 100, the volume of the sound effects

	//--- the texts which are drawn in a picture in memory (LabelText::put_bitmap). The rules don't need it ---//

	virtual const SDL_Color* palette()				{ return NULL; }		// 256 colors. It is needed to draw any

	virtual void label_cut(const char* text)		{}		// it doesn't fit

	//--- the settings of the program ---//

	virtual void language_changed()	{}		// see LocaleRes::set_language()

	virtual int  bind_key(KeyEventType keyEvent, const char* key)	{ return 1; }		// a line of config.txt. Return 0 if there is no such key

	virtual uint64_t text_hash()		{ return 0; }		// for -testreport: how the fonts draw a word
};

extern SimFront* sim_front;		// never NULL

//--------------------------------------------//

#endif
