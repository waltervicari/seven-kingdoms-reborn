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

//Filename    : HandOver.h
//Description : A game which goes from the 3D front to this program, and back

#ifndef __HANDOVER_H
#define __HANDOVER_H

#include <FilePath.h>

// The 3D front starts this program with -handover <folder>, waits for it to end and goes
// on with the game that it left. There is only one game at a time. In that folder:
//
//   IDA.TXT, IDA.SAV        what the front leaves: a game, unless it was in its main menu
//   ABIERTA.TXT             this program is running, and has loaded the game
//   SOLA.SAV                the game, every two months. If this program ends unexpectedly
//   VUELTA.TXT, VUELTA.SAV  what this program leaves: a game, unless it was in its main menu
//
// Everything is written with another name, NUEVA, and renamed when it is whole. If the game
// cannot be saved when the player leaves, this program tells it and goes on.
//
// The saved games of the player are never written, not even AUTO.SAV.
//
// Next to each game there is another file, .TRASPASO, with what a saved game doesn't keep,
// or what loading it changes, although the rules use it: after loading, the computer checks
// the links of all its firms and towns ahead of time, and the town networks get other
// numbers. A game that is loaded is a good game, but not exactly the one that would have
// been played without saving. The format of the saved games doesn't change.
//
// It never uses misc.random().
class HandOver
{
public:
	char	active_flag;			// the 3D front is waiting
	char	going_back_flag;		// the player has asked to go back to it
	char	game_left_flag;			// the game has ended, or the player has retired: it doesn't go back
	char	game_broken_flag;		// a saved game was not loaded whole over it: it must not be saved

	char	has_window, full_screen;	// how the window of the front is

public:
	HandOver();

	//--- the state next to a saved game, whose path is given ---//

	// After GameFile::save_game(). return: 0 if it could not be written
	int	write_state(const char *gamePath);

	// After GameFile::load_game(). return: 0 if there is no file or it is of another game,
	// and then nothing changes
	int	read_state(const char *gamePath);

	//--- this program, started by the front ---//

	int	init(const char *folder);	// read IDA.TXT. return: 0 if it is not there
	int	window_pos(int isY, int size);	// in the middle of the window of the front, so that it is on the same monitor
	int	has_game();
	int	load_game();			// return: 0 if it could not be loaded
	void	set_opened();
	void	go_back();			// ends the program

	void	auto_save();
	int	end_game();			// the main loop is going to end. return: 0 if it has to go on
	void	end_program();

private:
	int	path(FilePath &filePath, const char *fileName);
	void	remove_game(const char *fileName);
	int	save_game(const char *fileName);
	int	write_text(const char *fileName, int gameSaved, int seed, int frameSpeed, int speedBeforePause);

	char	folder[FilePath::MAX_FILE_PATH+1];
	int	window_area[4];			// x, y, width, height
	int	game_saved;			// 1, 0 if the player has left the game, -1 if it could not be saved
	int	speed, speed_before_pause;
	int	end_seed, end_speed, end_speed_before_pause;	// of the game which has ended
};

extern HandOver hand_over;

#endif
