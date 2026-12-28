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

//Filename    : GameOptionLabels.h
//Description : Texts of the screens to start a game, single player and multiplayer

#ifndef __GAMEOPTIONLABELS_H
#define __GAMEOPTIONLABELS_H

#include <LabelText.h>

class Button3D;

//------- Screens, and what they are used for -------//

enum
{
	GAME_PAGE_BASIC,		// the four tabs: SPG-BSC, SPG-O1..., or MPG-BSC, MPG-O1...
	GAME_PAGE_ADVANCED,
	GAME_PAGE_ADVANCE2,
	GAME_PAGE_GOAL,
	GAME_PAGE_SERVICE,		// MPG-PG1
	GAME_PAGE_SESSION,		// MPG-PG2
	GAME_PAGE_NEW_WORLD,		// NEWWORLD, from its top left corner
	GAME_PAGE_COUNT,
};

enum
{
	GAME_MODE_SINGLE,
	GAME_MODE_MULTI,
	GAME_MODE_LOAD_MULTI,
};

//------- One text of a screen -------//

enum
{
	LABEL_WHOLE,
	LABEL_BEFORE_NUMBER,		// what the text has before its %d or %s
	LABEL_AFTER_NUMBER,
	LABEL_BEFORE_YEAR,		// the same, and the text changes with the number: it is the year limit
	LABEL_AFTER_YEAR,
};

enum { MAX_GAME_LABEL=50 };

struct GameLabel
{
	int		x1, y1, x2, y2;
	LabelFormat	format;
	int		group;			// the ones of the same group have letters of the same size
	int		part;
	const char*	context;		// NULL if none
	const char*	text;			// in English

	GameLabel() : format(LABEL_BUTTON) {}
};

//------- Functions -------//

// Write the texts of a screen on its image, which must be already in the back buffer.
void put_game_label(int pageId, int gameMode, int yearLimit=0);

// Write again the text around the year limit of the goals, on the front buffer: it
// changes with the number.
void put_year_limit_label(int gameMode, int yearLimit);

// Write the text of NEWWORLD, whose top left corner is in x, y of the front buffer.
void put_new_world_label(int x, int y);

// Set the texts, already translated, of the golden buttons that are seen together.
void set_gold_label(Button3D* button1, const char* text1, Button3D* button2, const char* text2,
			  Button3D* button3=NULL, const char* text3=NULL);

// The texts of a screen, not translated yet. Return how many. For the functions above and LabelTest.
int get_game_label(int pageId, int gameMode, GameLabel* labelArray);

// Copy the part of a text, already translated, that has to be written.
void get_label_part(char* dest, int destSize, const char* text, int part);

#endif
