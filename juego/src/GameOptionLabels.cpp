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

//Filename    : GameOptionLabels.cpp
//Description : Texts of the screens to start a game, single player and multiplayer
//
// The images of these screens (I_MENU.RES and I_MENU2.RES) have no text. The ones of a
// multiplayer game have the same as the ones of a single player game, in another place.
//
// The texts are written on the back buffer right after the image. The buttons copy their
// area from there, so nothing else has to be done when they are pressed.

#include <GameOptionLabels.h>
#include <ALL.h>
#include <OBUTT3D.h>
#include <OMOUSE.h>
#include <OVGA.h>
#include <vga_util.h>
#include <stdio.h>
#include <string.h>
#include <locale.h>
#include "gettext.h"

// For the texts of the table with a context. xgettext knows it, see po/Makevars.
#define NC_(context, text)	context, text
#define NO_CONTEXT		NULL

#define YEAR_LIMIT_TEXT		"The Goal must be achieved within %d Year"	// its plural is in translate_label()

//------- Parts of a screen -------//

enum
{
	PART_TITLE_SINGLE,
	PART_TITLE_MULTI,
	PART_TITLE_LOAD,
	PART_TAB,
	PART_BASIC,
	PART_ADVANCED,
	PART_ADVANCE2,
	PART_GOAL,
	PART_MESSAGE,
	PART_SERVICE,
	PART_SESSION,
	PART_NEW_WORLD,
	PART_COUNT,
};

// distance from the place in a single player game to the one in a multiplayer game

static const short multi_shift[PART_COUNT][2] =
{
	{ 0, 0 }, { 0, 0 }, { 0, 0 },
	{   0, 88 },		// PART_TAB
	{  -2, 77 },		// PART_BASIC
	{   0, 59 },		// PART_ADVANCED
	{ -10, 60 },		// PART_ADVANCE2
	{  -5, 52 },		// PART_GOAL
};

//------- Kinds of text -------//

enum { MAX_ROW=10, ROW_PLAYER_NAME=3, MAX_LABEL_LEN=400 };

enum
{
	KIND_TITLE,
	KIND_TAB,
	KIND_BUTTON,
	KIND_LINE,			// a button or heading that looks better smaller than in two lines
	KIND_HEADING,
	KIND_LEFT_HEADING,
	KIND_GOAL_HEADING,
	KIND_FIELD,			// before a field of text
	KIND_LARGE,
	KIND_LARGE_LEFT,
	KIND_COUNT,
};

static const struct
{
	char	style_id;
	char	max_line;
	char	size;
	char	align;
}
kind_array[KIND_COUNT] =
{
	{ LABEL_TITLE,  1, 25, LABEL_CENTER },
	{ LABEL_BUTTON, 2, 18, LABEL_CENTER },
	{ LABEL_BUTTON, 2, 15, LABEL_CENTER },
	{ LABEL_BUTTON, 1, 15, LABEL_CENTER },
	{ LABEL_BUTTON, 3, 15, LABEL_CENTER },
	{ LABEL_BUTTON, 2, 15, LABEL_LEFT },
	{ LABEL_BUTTON, 1, 21, LABEL_LEFT },
	{ LABEL_BUTTON, 1, 16, LABEL_LEFT },
	{ LABEL_BUTTON, 3, 28, LABEL_CENTER },
	{ LABEL_BUTTON, 1, 28, LABEL_LEFT },
};

//------- The texts, with the place of a single player game -------//

// The space of a button is the inside of the frame that it has when it is pressed (BAS_DOWN):
// from 6 to 70 pixels from the left and from 4 to 26 from the top of the button. In a
// multiplayer game the frame of the difficulty and the land mass falls 2 pixels to the right.

struct LabelRow
{
	char		part_id;
	short		x1, y1, x2, y2;
	char		kind;
	char		row;			// the ones of the same kind and row have the same size
	char		number_part;
	const char*	context;
	const char*	text;
};

static const LabelRow label_table[] =
{
	//------ titles ------//

	{ PART_TITLE_SINGLE, 236,  11, 558,  42, KIND_TITLE, 0, 0, NO_CONTEXT, N_("New Single Player Game") },
	{ PART_TITLE_MULTI,  236,  11, 558,  42, KIND_TITLE, 0, 0, NO_CONTEXT, N_("New Multi-Player Game") },
	{ PART_TITLE_LOAD,   236,  11, 558,  42, KIND_TITLE, 0, 0, NO_CONTEXT, N_("Load Multi-Player Game") },

	//------ tabs ------//

	{ PART_TAB, 110, 133, 205, 176, KIND_TAB, 0, 0, NO_CONTEXT, N_("Basic Options") },
	{ PART_TAB, 247, 133, 342, 176, KIND_TAB, 0, 0, NO_CONTEXT, N_("Advanced Options I") },
	{ PART_TAB, 389, 133, 484, 176, KIND_TAB, 0, 0, NO_CONTEXT, N_("Advanced Options II") },
	{ PART_TAB, 534, 133, 629, 176, KIND_TAB, 0, 0, NO_CONTEXT, N_("Goals") },

	{ PART_TAB, 716, 184, 781, 205, KIND_LINE, 0, 0, NO_CONTEXT, N_("Difficulty") },

	//------ basic options ------//

	{ PART_BASIC,  90, 218, 216, 249, KIND_HEADING, 0, 0, NO_CONTEXT, N_("Your Nationality") },
	{ PART_BASIC, 112, 287, 193, 317, KIND_HEADING, 0, 0, NO_CONTEXT, N_("Your Color") },
	{ PART_BASIC, 104, 335, 202, 365, KIND_HEADING, 0, 0, NO_CONTEXT, N_("Difficulty") },
	{ PART_BASIC, 168, 373, 401, 397, KIND_HEADING, 1, 0, NO_CONTEXT, N_("Terrain") },
	// TRANSLATORS: How much land the map has. The options are Small, Medium and Large
	{ PART_BASIC, 439, 373, 672, 397, KIND_HEADING, 1, 0, NO_CONTEXT, N_("Land Mass") },
	{ PART_BASIC, 470, 280, 555, 327, KIND_HEADING, 2, 0, NO_CONTEXT, N_("Computer Controlled Kingdoms") },
	{ PART_BASIC, 236, 446, 313, 471, KIND_HEADING, ROW_PLAYER_NAME, 0, NO_CONTEXT, N_("Your Name") },

	{ PART_BASIC, 228, 209, 292, 231, KIND_BUTTON, 0, 0, NO_CONTEXT, N_("Chinese") },
	{ PART_BASIC, 306, 209, 370, 231, KIND_BUTTON, 0, 0, NO_CONTEXT, N_("Egyptian") },
	{ PART_BASIC, 384, 209, 448, 231, KIND_BUTTON, 0, 0, NO_CONTEXT, N_("Greek") },
	{ PART_BASIC, 462, 209, 526, 231, KIND_BUTTON, 0, 0, NO_CONTEXT, N_("Japanese") },
	{ PART_BASIC, 540, 209, 604, 231, KIND_BUTTON, 0, 0, NO_CONTEXT, N_("Maya") },
	{ PART_BASIC, 228, 241, 292, 263, KIND_BUTTON, 0, 0, NO_CONTEXT, N_("Mughul") },
	{ PART_BASIC, 306, 241, 370, 263, KIND_BUTTON, 0, 0, NO_CONTEXT, N_("Norman") },
	{ PART_BASIC, 384, 241, 448, 263, KIND_BUTTON, 0, 0, NO_CONTEXT, N_("Persian") },
	{ PART_BASIC, 462, 241, 526, 263, KIND_BUTTON, 0, 0, NO_CONTEXT, N_("Viking") },
	{ PART_BASIC, 540, 241, 604, 263, KIND_BUTTON, 0, 0, NO_CONTEXT, N_("Zulu") },

	{ PART_BASIC, 213, 339, 273, 361, KIND_LINE, 2, 0, NO_CONTEXT, N_("Level I") },
	{ PART_BASIC, 291, 339, 351, 361, KIND_LINE, 2, 0, NO_CONTEXT, N_("Level II") },
	{ PART_BASIC, 369, 339, 429, 361, KIND_LINE, 2, 0, NO_CONTEXT, N_("Level III") },
	{ PART_BASIC, 447, 339, 507, 361, KIND_LINE, 2, 0, NO_CONTEXT, N_("Level IV") },
	{ PART_BASIC, 525, 339, 585, 361, KIND_LINE, 2, 0, NO_CONTEXT, N_("Level V") },
	// TRANSLATORS: The sixth option of Difficulty, after Level V: the player has changed something
	{ PART_BASIC, 603, 339, 663, 361, KIND_LINE, 2, 0, NC_("New Game|Difficulty", "Custom") },

	{ PART_BASIC, 174, 403, 238, 425, KIND_BUTTON, 2, 0, NC_("New Game|Terrain", "Standard") },
	{ PART_BASIC, 252, 403, 316, 425, KIND_BUTTON, 2, 0, NC_("New Game|Terrain", "Snow") },
	// TRANSLATORS: Dry and rocky land
	{ PART_BASIC, 330, 403, 394, 425, KIND_BUTTON, 2, 0, NC_("New Game|Terrain", "Badlands") },
	{ PART_BASIC, 447, 403, 507, 425, KIND_BUTTON, 2, 0, NO_CONTEXT, N_("Small") },
	{ PART_BASIC, 525, 403, 585, 425, KIND_BUTTON, 2, 0, NO_CONTEXT, N_("Medium") },
	{ PART_BASIC, 603, 403, 663, 425, KIND_BUTTON, 2, 0, NO_CONTEXT, N_("Large") },

	//------ first page of advanced options ------//

	// TRANSLATORS: The options are Explored and Unexplored
	{ PART_ADVANCED, 156, 228, 331, 257, KIND_LEFT_HEADING, 0, 0, NO_CONTEXT, N_("World Map") },
	{ PART_ADVANCED, 156, 260, 331, 289, KIND_LEFT_HEADING, 0, 0, NO_CONTEXT, N_("Fog of War") },
	// TRANSLATORS: What the human players have at the start. The options go from Small to Very Large
	{ PART_ADVANCED, 156, 292, 331, 321, KIND_LEFT_HEADING, 0, 0, NO_CONTEXT, N_("Human's Treasure") },
	{ PART_ADVANCED, 156, 324, 331, 353, KIND_LEFT_HEADING, 0, 0, NO_CONTEXT, N_("Computer's Treasure") },
	// TRANSLATORS: The options go from Low to Very High
	{ PART_ADVANCED, 156, 356, 331, 385, KIND_LEFT_HEADING, 0, 0, NO_CONTEXT, N_("Computer's Aggressiveness") },
	{ PART_ADVANCED, 156, 388, 331, 417, KIND_LEFT_HEADING, 0, 0, NO_CONTEXT, N_("Fryhtans") },
	// TRANSLATORS: Yes = each kingdom starts with a random population and some units, and two can have the same nationality
	{ PART_ADVANCED, 156, 420, 331, 449, KIND_LEFT_HEADING, 0, 0, NO_CONTEXT, N_("Random Kingdoms") },
	{ PART_ADVANCED, 494, 228, 559, 257, KIND_LINE,         1, 0, NO_CONTEXT, N_("Map I.D.") },

	{ PART_ADVANCED, 341, 231, 405, 253, KIND_BUTTON, 0, 0, NC_("New Game|World Map", "Explored") },
	{ PART_ADVANCED, 419, 231, 483, 253, KIND_BUTTON, 0, 0, NC_("New Game|World Map", "Unexplored") },

	{ PART_ADVANCED, 341, 263, 405, 285, KIND_BUTTON, 1, 0, NC_("New Game|Fog of War", "On") },
	{ PART_ADVANCED, 419, 263, 483, 285, KIND_BUTTON, 1, 0, NC_("New Game|Fog of War", "Off") },

	{ PART_ADVANCED, 341, 295, 405, 317, KIND_BUTTON, 2, 0, NC_("New Game|Treasure", "Small") },
	{ PART_ADVANCED, 419, 295, 483, 317, KIND_BUTTON, 2, 0, NC_("New Game|Treasure", "Medium") },
	{ PART_ADVANCED, 497, 295, 561, 317, KIND_BUTTON, 2, 0, NC_("New Game|Treasure", "Large") },
	{ PART_ADVANCED, 575, 295, 639, 317, KIND_BUTTON, 2, 0, NC_("New Game|Treasure", "Very Large") },

	{ PART_ADVANCED, 341, 327, 405, 349, KIND_BUTTON, 2, 0, NC_("New Game|Treasure", "Small") },
	{ PART_ADVANCED, 419, 327, 483, 349, KIND_BUTTON, 2, 0, NC_("New Game|Treasure", "Medium") },
	{ PART_ADVANCED, 497, 327, 561, 349, KIND_BUTTON, 2, 0, NC_("New Game|Treasure", "Large") },
	{ PART_ADVANCED, 575, 327, 639, 349, KIND_BUTTON, 2, 0, NC_("New Game|Treasure", "Very Large") },

	{ PART_ADVANCED, 341, 359, 405, 381, KIND_BUTTON, 3, 0, NC_("New Game|Aggressiveness", "Low") },
	{ PART_ADVANCED, 419, 359, 483, 381, KIND_BUTTON, 3, 0, NC_("New Game|Aggressiveness", "Medium") },
	{ PART_ADVANCED, 497, 359, 561, 381, KIND_BUTTON, 3, 0, NC_("New Game|Aggressiveness", "High") },
	{ PART_ADVANCED, 575, 359, 639, 381, KIND_BUTTON, 3, 0, NC_("New Game|Aggressiveness", "Very High") },

	{ PART_ADVANCED, 341, 391, 405, 413, KIND_BUTTON, 4, 0, NC_("New Game|Fryhtans", "None") },
	{ PART_ADVANCED, 419, 391, 483, 413, KIND_BUTTON, 4, 0, NC_("New Game|Fryhtans", "Defensive") },
	{ PART_ADVANCED, 497, 391, 561, 413, KIND_BUTTON, 4, 0, NC_("New Game|Fryhtans", "Offensive") },

	{ PART_ADVANCED, 341, 423, 405, 445, KIND_BUTTON, 5, 0, NO_CONTEXT, N_("Yes") },
	{ PART_ADVANCED, 419, 423, 483, 445, KIND_BUTTON, 5, 0, NO_CONTEXT, N_("No") },

	//------ second page of advanced options ------//

	// TRANSLATORS: A number comes after it: how many deposits of clay, copper and iron the map has
	{ PART_ADVANCE2, 138, 225, 328, 254, KIND_LEFT_HEADING, 0, 0, NO_CONTEXT, N_("Natural Resources at Start") },
	// TRANSLATORS: Whether there is a deposit near the first village of each kingdom
	{ PART_ADVANCE2, 138, 257, 328, 286, KIND_LEFT_HEADING, 0, 0, NO_CONTEXT, N_("Natural Resources Nearby?") },
	// TRANSLATORS: The options are Few, More and Many
	{ PART_ADVANCE2, 138, 289, 328, 318, KIND_LEFT_HEADING, 0, 0, NO_CONTEXT, N_("Independent Villages") },
	// TRANSLATORS: The options are Low, Medium and High
	{ PART_ADVANCE2, 138, 321, 328, 350, KIND_LEFT_HEADING, 0, 0, NO_CONTEXT, N_("Independent Village Resistance") },
	{ PART_ADVANCE2, 138, 353, 328, 382, KIND_LEFT_HEADING, 0, 0, NO_CONTEXT, N_("New Villages Emerge?") },
	{ PART_ADVANCE2, 138, 385, 328, 414, KIND_LEFT_HEADING, 0, 0, NO_CONTEXT, N_("New Kingdoms Emerge?") },
	// TRANSLATORS: Earthquakes, plagues... The options go from Never to Frequent
	{ PART_ADVANCE2, 138, 417, 328, 446, KIND_LEFT_HEADING, 0, 0, NO_CONTEXT, N_("Random Events") },

	{ PART_ADVANCE2, 338, 260, 402, 282, KIND_BUTTON, 0, 0, NO_CONTEXT, N_("Yes") },
	{ PART_ADVANCE2, 416, 260, 480, 282, KIND_BUTTON, 0, 0, NO_CONTEXT, N_("No") },

	{ PART_ADVANCE2, 338, 292, 402, 314, KIND_BUTTON, 1, 0, NC_("New Game|Villages", "Few") },
	{ PART_ADVANCE2, 416, 292, 480, 314, KIND_BUTTON, 1, 0, NC_("New Game|Villages", "More") },
	{ PART_ADVANCE2, 494, 292, 558, 314, KIND_BUTTON, 1, 0, NC_("New Game|Villages", "Many") },

	{ PART_ADVANCE2, 338, 324, 402, 346, KIND_BUTTON, 2, 0, NC_("New Game|Resistance", "Low") },
	{ PART_ADVANCE2, 416, 324, 480, 346, KIND_BUTTON, 2, 0, NC_("New Game|Resistance", "Medium") },
	{ PART_ADVANCE2, 494, 324, 558, 346, KIND_BUTTON, 2, 0, NC_("New Game|Resistance", "High") },

	{ PART_ADVANCE2, 338, 356, 402, 378, KIND_BUTTON, 0, 0, NO_CONTEXT, N_("Yes") },
	{ PART_ADVANCE2, 416, 356, 480, 378, KIND_BUTTON, 0, 0, NO_CONTEXT, N_("No") },

	{ PART_ADVANCE2, 338, 388, 402, 410, KIND_BUTTON, 0, 0, NO_CONTEXT, N_("Yes") },
	{ PART_ADVANCE2, 416, 388, 480, 410, KIND_BUTTON, 0, 0, NO_CONTEXT, N_("No") },

	{ PART_ADVANCE2, 338, 420, 402, 442, KIND_BUTTON, 3, 0, NC_("New Game|Random Events", "Never") },
	{ PART_ADVANCE2, 416, 420, 480, 442, KIND_BUTTON, 3, 0, NC_("New Game|Random Events", "Seldom") },
	{ PART_ADVANCE2, 494, 420, 558, 442, KIND_BUTTON, 3, 0, NC_("New Game|Random Events", "Occasional") },
	{ PART_ADVANCE2, 572, 420, 636, 442, KIND_BUTTON, 3, 0, NC_("New Game|Random Events", "Frequent") },

	//------ goals ------//

	// TRANSLATORS: The start of a sentence, each one of the goals under it is the end
	{ PART_GOAL, 213, 229, 699, 258, KIND_GOAL_HEADING, 0, 0, NO_CONTEXT, N_("A Kingdom will achieve Victory when:") },

	{ PART_GOAL, 243, 266, 699, 290, KIND_LEFT_HEADING, 0, 0, NO_CONTEXT, N_("It Defeats all other Kingdoms") },
	{ PART_GOAL, 243, 294, 612, 328, KIND_LEFT_HEADING, 0, 0, NO_CONTEXT,
		N_("All Fryhtans have been Destroyed and it achieves the highest Fryhtan Battling Score") },

	// TRANSLATORS: %s is the number that the player sets. There is space before it, and some after it if needed
	{ PART_GOAL, 243, 330, 448, 360, KIND_LEFT_HEADING, 0, LABEL_BEFORE_NUMBER, NO_CONTEXT, N_("It achieves a Population of %s") },
	{ PART_GOAL, 604, 330, 699, 360, KIND_LEFT_HEADING, 0, LABEL_AFTER_NUMBER,  NO_CONTEXT, N_("It achieves a Population of %s") },
	{ PART_GOAL, 243, 363, 448, 393, KIND_LEFT_HEADING, 0, LABEL_BEFORE_NUMBER, NO_CONTEXT, N_("It reaches an Economic Score of %s") },
	{ PART_GOAL, 604, 363, 699, 393, KIND_LEFT_HEADING, 0, LABEL_AFTER_NUMBER,  NO_CONTEXT, N_("It reaches an Economic Score of %s") },
	{ PART_GOAL, 243, 396, 448, 426, KIND_LEFT_HEADING, 0, LABEL_BEFORE_NUMBER, NO_CONTEXT, N_("It reaches a Total Score of %s") },
	{ PART_GOAL, 604, 396, 699, 426, KIND_LEFT_HEADING, 0, LABEL_AFTER_NUMBER,  NO_CONTEXT, N_("It reaches a Total Score of %s") },

	{ PART_GOAL, 243, 428, 448, 458, KIND_LEFT_HEADING, 0, LABEL_BEFORE_YEAR,   NO_CONTEXT, YEAR_LIMIT_TEXT },
	{ PART_GOAL, 490, 430, 522, 452, KIND_HEADING,      0, LABEL_AFTER_YEAR,    NO_CONTEXT, YEAR_LIMIT_TEXT },

	//------ multiplayer screens ------//

	{ PART_MESSAGE,  98, 112, 187, 134, KIND_LEFT_HEADING, 1, 0, NO_CONTEXT, N_("Messages:") },

	{ PART_SERVICE, 234, 418, 316, 439, KIND_FIELD, 0, 0, NO_CONTEXT, N_("Your Name:") },
	{ PART_SERVICE, 234, 443, 391, 464, KIND_FIELD, 0, 0, NO_CONTEXT, N_("Saved Game File Name:") },

	{ PART_SESSION, 60, 110, 739, 145, KIND_LARGE_LEFT, 0, 0, NO_CONTEXT, N_("Available Games") },

	//------ sign while the map is being made ------//

	{ PART_NEW_WORLD, 14, 18, 251, 99, KIND_LARGE, 0, 0, NO_CONTEXT, N_("A New World is being Created ...") },
};

enum { LABEL_TABLE_SIZE = sizeof(label_table)/sizeof(label_table[0]) };


//--------- Begin of static function is_part_of ---------//
//
static int is_part_of(int partId, int pageId, int gameMode)
{
	if( pageId == GAME_PAGE_NEW_WORLD )
		return partId == PART_NEW_WORLD;

	switch( partId )
	{
	case PART_TITLE_SINGLE:
		return gameMode == GAME_MODE_SINGLE;
	case PART_TITLE_MULTI:
		return gameMode == GAME_MODE_MULTI;
	case PART_TITLE_LOAD:
		return gameMode == GAME_MODE_LOAD_MULTI;
	case PART_TAB:
		return pageId <= GAME_PAGE_GOAL;
	case PART_MESSAGE:
		return pageId <= GAME_PAGE_GOAL && gameMode != GAME_MODE_SINGLE;
	case PART_BASIC:
		return pageId == GAME_PAGE_BASIC;
	case PART_ADVANCED:
		return pageId == GAME_PAGE_ADVANCED;
	case PART_ADVANCE2:
		return pageId == GAME_PAGE_ADVANCE2;
	case PART_GOAL:
		return pageId == GAME_PAGE_GOAL;
	case PART_SERVICE:
		return pageId == GAME_PAGE_SERVICE;
	case PART_SESSION:
		return pageId == GAME_PAGE_SESSION;
	}
	return 0;
}
//---------- End of static function is_part_of ----------//


//--------- Begin of function get_game_label ---------//
//
int get_game_label(int pageId, int gameMode, GameLabel* labelArray)
{
	int count=0;

	for( int i=0 ; i<LABEL_TABLE_SIZE ; i++ )
	{
		const LabelRow* row = label_table+i;

		if( !is_part_of(row->part_id, pageId, gameMode) )
			continue;

		// the name of the player is not in the images of a multiplayer game
		if( gameMode != GAME_MODE_SINGLE && row->part_id == PART_BASIC && row->kind == KIND_HEADING && row->row == ROW_PLAYER_NAME )
			continue;

		err_when( count >= MAX_GAME_LABEL );

		GameLabel* label = labelArray + count++;
		int dx = gameMode == GAME_MODE_SINGLE ? 0 : multi_shift[(int)row->part_id][0];
		int dy = gameMode == GAME_MODE_SINGLE ? 0 : multi_shift[(int)row->part_id][1];

		label->x1 = row->x1 + dx;
		label->y1 = row->y1 + dy;
		label->x2 = row->x2 + dx;
		label->y2 = row->y2 + dy;
		label->format = LabelFormat( kind_array[(int)row->kind].style_id, kind_array[(int)row->kind].max_line,
			kind_array[(int)row->kind].size, kind_array[(int)row->kind].align );
		label->group = row->kind*MAX_ROW + row->row + 1;
		label->part = row->number_part;
		label->context = row->context;
		label->text = row->text;
	}
	return count;
}
//---------- End of function get_game_label ----------//


//--------- Begin of static function translate_label ---------//
//
static const char* translate_label(const GameLabel* label, int yearLimit)
{
	if( label->part == LABEL_BEFORE_YEAR || label->part == LABEL_AFTER_YEAR )
	{
		// TRANSLATORS: %d is the number that the player sets. There is space for a long text before it,
		// but for only one short word after it: 34 pixels, as "Years"
		return ngettext("The Goal must be achieved within %d Year",
			"The Goal must be achieved within %d Years", yearLimit);
	}
	if( label->context )
		return pgettext_expr(label->context, label->text);

	return _(label->text);
}
//---------- End of static function translate_label ----------//


//--------- Begin of function get_label_part ---------//
//
void get_label_part(char* dest, int destSize, const char* text, int part)
{
	snprintf( dest, destSize, "%s", text );

	if( part == LABEL_WHOLE )
		return;

	char* number = strchr(dest, '%');		// %d or %s

	if( part == LABEL_BEFORE_NUMBER || part == LABEL_BEFORE_YEAR )
	{
		if( number )
			*number = '\0';
	}
	else if( number && number[1] )
		memmove( dest, number+2, strlen(number+2)+1 );
	else
		*dest = '\0';
}
//---------- End of function get_label_part ----------//


//--------- Begin of static function put_label_array ---------//
//
// Write the texts on the active buffer. The ones around the year limit are written only
// if isYear is 1, and the others only if it is 0, but all of them count for the size of
// the letters.
//
static void put_label_array(GameLabel* labelArray, int count, int yearLimit, int isYear)
{
	char textArray[MAX_GAME_LABEL][MAX_LABEL_LEN+1];
	int i, j;

	for( i=0 ; i<count ; i++ )
	{
		GameLabel* label = labelArray+i;

		get_label_part( textArray[i], MAX_LABEL_LEN+1, translate_label(label, yearLimit), label->part );
		label_text.fit( label->x2-label->x1+1, label->y2-label->y1+1, textArray[i], &label->format );
	}

	for( i=0 ; i<count ; i++ )
	{
		GameLabel* label = labelArray+i;

		if( isYear != (label->part == LABEL_BEFORE_YEAR || label->part == LABEL_AFTER_YEAR) )
			continue;

		LabelFormat format = label->format;

		for( j=0 ; j<count ; j++ )		// all the labels of a group have the letter of the tightest one
		{
			if( labelArray[j].group == label->group )
				format.tight = MAX(format.tight, labelArray[j].format.tight);
		}
		label_text.put( label->x1, label->y1, label->x2, label->y2, textArray[i], format );
	}
}
//---------- End of static function put_label_array ----------//


//--------- Begin of function put_game_label ---------//
//
void put_game_label(int pageId, int gameMode, int yearLimit)
{
	GameLabel labelArray[MAX_GAME_LABEL];
	int count = get_game_label(pageId, gameMode, labelArray);

	char useBack = vga.use_back_buf;
	vga.use_back();
	put_label_array( labelArray, count, yearLimit, 0 );
	if( !useBack )
		vga.use_front();
}
//---------- End of function put_game_label ----------//


//--------- Begin of function put_year_limit_label ---------//
//
void put_year_limit_label(int gameMode, int yearLimit)
{
	GameLabel labelArray[MAX_GAME_LABEL];
	int count = get_game_label(GAME_PAGE_GOAL, gameMode, labelArray);

	for( int i=0 ; i<count ; i++ )
	{
		GameLabel* label = labelArray+i;

		if( label->part == LABEL_BEFORE_YEAR || label->part == LABEL_AFTER_YEAR )
			vga_util.blt_buf( label->x1, label->y1, label->x2, label->y2, 0 );
	}
	put_label_array( labelArray, count, yearLimit, 1 );
}
//---------- End of function put_year_limit_label ----------//


//--------- Begin of function put_new_world_label ---------//
//
void put_new_world_label(int x, int y)
{
	GameLabel label;

	get_game_label( GAME_PAGE_NEW_WORLD, GAME_MODE_SINGLE, &label );
	label.x1 += x;
	label.y1 += y;
	label.x2 += x;
	label.y2 += y;
	put_label_array( &label, 1, 0, 0 );
}
//---------- End of function put_new_world_label ----------//


//--------- Begin of function set_gold_label ---------//
//
void set_gold_label(Button3D* button1, const char* text1, Button3D* button2, const char* text2, Button3D* button3, const char* text3)
{
	LabelFormat format(LABEL_GOLD);

	Button3D::fit_label( text1, &format );
	Button3D::fit_label( text2, &format );
	if( button3 )
		Button3D::fit_label( text3, &format );

	button1->set_label( text1, format );
	button2->set_label( text2, format );
	if( button3 )
		button3->set_label( text3, format );
}
//---------- End of function set_gold_label ----------//
