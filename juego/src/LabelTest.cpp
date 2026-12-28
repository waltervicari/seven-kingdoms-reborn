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

//Filename    : LabelTest.cpp
//Description : Test screen of the labels drawn by LabelText
//
// It is opened with -testlabels <file> and it is only for development. It rebuilds
// the menus with their images, erases the English lettering by repeating a clean
// piece of the same image, and writes on them the labels of <file> (see
// pruebas/etiquetas.tsv): one column per language, the first one is the key.
//
// Pages: 0 = the longest labels of all the languages, together with the originals;
// 1 = the menus; 2 = game menu, buttons and tabs; 3 = option menu; from 4, the screens to start
// a game, with the table of GameOptionLabels; the last one = texts that are too long.
// Right and left change the page, up and down the language, r shows the rectangles.
//
// With -testreport every label is written there with its rectangle and what
// LabelText says it did, one JSON per line.

#include <LabelTest.h>
#include <LabelText.h>
#include <GameOptionLabels.h>
#include <EncyPlate.h>
#include <IconInitial.h>
#include <LocaleRes.h>
#include <OENCYTXT.h>
#include <ArtLabel.h>
#include <CreditText.h>
#include <ALL.h>
#include <COLOR.h>
#include <KEY.h>
#include <OCONFIG.h>
#include <OFILE.h>
#include <OFILETXT.h>
#include <OFIRMID.h>
#include <OFONT.h>
#include <OGAMESET.h>
#include <OHELP.h>
#include <OIMGRES.h>
#include <OMISC.h>
#include <OMOUSE.h>
#include <OMOUSECR.h>
#include <ORACERES.h>
#include <ORAWRES.h>
#include <OSYS.h>
#include <OTUTOR.h>
#include <OUNITRES.h>
#include <OVGA.h>
#include <TextCheck.h>
#include <vga_util.h>
#include <stdio.h>
#include <string.h>
#include <locale.h>
#include <gettext.h>

#define MAX_TEST_LABEL	300
#define MAX_TEST_LANG	8
#define MAX_TEST_SLOT	100
#define MAX_TEST_FILE	1000000

//------- Screens of GameOptionLabels -------//

static const struct
{
	char		page_id;
	char		game_mode;
	const char*	image_name;
	const char*	title_name;
	const char*	page_name;
}
game_page_array[] =
{
	{ GAME_PAGE_BASIC,    GAME_MODE_SINGLE,     "SPG-BSC",  "TOP-NSPG", "basic options" },
	{ GAME_PAGE_ADVANCED, GAME_MODE_SINGLE,     "SPG-O1",   "TOP-NSPG", "advanced options I" },
	{ GAME_PAGE_ADVANCE2, GAME_MODE_SINGLE,     "SPG-O2",   "TOP-NSPG", "advanced options II" },
	{ GAME_PAGE_GOAL,     GAME_MODE_SINGLE,     "SPG-GOAL", "TOP-NSPG", "goals" },
	{ GAME_PAGE_BASIC,    GAME_MODE_MULTI,      "MPG-BSC",  "TOP-NMPG", "basic options, multiplayer" },
	{ GAME_PAGE_ADVANCED, GAME_MODE_LOAD_MULTI, "MPG-O1",   "TOP-LMPG", "advanced options I, multiplayer" },
	{ GAME_PAGE_ADVANCE2, GAME_MODE_MULTI,      "MPG-O2",   "TOP-NMPG", "advanced options II, multiplayer" },
	{ GAME_PAGE_GOAL,     GAME_MODE_MULTI,      "MPG-GOAL", "TOP-NMPG", "goals, multiplayer" },
	{ GAME_PAGE_SERVICE,  GAME_MODE_MULTI,      "MPG-PG1",  "TOP-NMPG", "service" },
	{ GAME_PAGE_SESSION,  GAME_MODE_LOAD_MULTI, "MPG-PG2",  "TOP-LMPG", "sessions" },
	{ GAME_PAGE_NEW_WORLD, GAME_MODE_SINGLE,    "NEWWORLD", NULL,       "new world" },
};

enum
{
	GAME_TEST_COUNT = sizeof(game_page_array)/sizeof(game_page_array[0]),
	PAGE_GAME = 4,
	PAGE_LIMITS = PAGE_GAME+GAME_TEST_COUNT,		// always the last one, see revisar_etiquetas() in sk
	PAGE_COUNT,
};

//------- What there is on a page -------//

struct TestSlot
{
	int		x1, y1, x2, y2;		// rectangle of the text
	LabelFormat	format;
	int		group;			// labels of the same group use the same size, 0 = none
	const char*	text;
	int		px, py, pw, ph;		// clean area to cover the original text with

	TestSlot() : format(LABEL_BUTTON) {}
};

static char*	file_text;
static char*	label_array[MAX_TEST_LABEL][MAX_TEST_LANG];
static int	label_count;
static TestSlot	slot_array[MAX_TEST_SLOT];
static int	slot_count;
static int	show_rect;

static int	test_help(const char* title, const char* detail);


// Some labels have their lines separated by "\\n".

static void break_lines(char* text)
{
	char* p;

	while( (p = strstr(text, "\\n")) != NULL )
	{
		*p = '\n';
		memmove(p+1, p+2, strlen(p+2)+1);
	}
}


//--------- Begin of static function load_labels ---------//
//
static int load_labels(const char* fileName)
{
	FILE* f = fopen(fileName, "rb");
	if( !f )
		return 0;

	fseek(f, 0, SEEK_END);
	long size = ftell(f);
	fseek(f, 0, SEEK_SET);

	if( size <= 0 || size > MAX_TEST_FILE )		// a directory says that it is huge
	{
		fclose(f);
		return 0;
	}

	file_text = mem_add(size+1);
	size = (long) fread(file_text, 1, size, f);
	file_text[size] = 0;
	fclose(f);

	for( char* line=strtok(file_text, "\n") ; line ; line=strtok(NULL, "\n") )
	{
		if( *line == '#' )
			continue;
		if( label_count == MAX_TEST_LABEL )		// the ones left would not be tested
			return 0;
		for( int i=0 ; i<MAX_TEST_LANG ; i++ )
		{
			char* end = strchr(line, '\t');
			label_array[label_count][i] = line;
			if( end )
				*end++ = 0;
			else if( i < MAX_TEST_LANG-1 )
				return 0;
			line = end;
		}
		for( int i=1 ; i<MAX_TEST_LANG ; i++ )
			break_lines(label_array[label_count][i]);
		label_count++;
	}
	return label_count > 1;
}
//---------- End of static function load_labels ----------//


// The label in a language, or through the catalogs of the game if it is -1. The key may
// have a context: "Options|Speed|Low" is pgettext("Options|Speed", "Low").

static const char* find_label(const char* key, int lang)
{
	const char* bar = strrchr(key, '|');
	const char* text = bar ? bar+1 : key;

	for( int i=1 ; i<label_count ; i++ )
	{
		if( strcmp(label_array[i][0], key) )
			continue;
		if( lang > 0 )
			return label_array[i][lang];
		if( lang == 0 )
			return text;
		if( !bar )
			return _(text);

		char context[100];
		snprintf(context, sizeof(context), "%.*s", (int)(bar-key), key);
		return pgettext_expr(context, text);
	}
	return text;
}


// The longest of several labels. If they can be split, the one with the longest word.

static const char* longest_label(const char* const* keyArray, int keyCount, int lang, int maxLine)
{
	const char* best = "";
	int bestLen = -1;

	for( int i=0 ; i<keyCount ; i++ )
	{
		const char* text = find_label(keyArray[i], lang);
		int len=0, wordLen=0;

		for( const char* p=text ; *p ; p++ )
		{
			if( (*p & 0xC0) == 0x80 )		// not the first byte of a character
				continue;
			len = (*p==' ' || *p=='\n') && maxLine>1 ? 0 : len+1;
			wordLen = MAX(wordLen, len);
		}
		if( wordLen > bestLen )
		{
			bestLen = wordLen;
			best = text;
		}
	}
	return best;
}


// Put a part of an image that is kept in a resource of large images.

static void put_piece(ImageRes& imageRes, const char* name, int x, int y, int srcX1, int srcY1, int srcX2, int srcY2)
{
	int size;
	File* file = imageRes.get_file(name, size);
	char* bitmap = mem_add(size);

	file->file_read(bitmap, size);
	vga_back.put_bitmap_area(x-srcX1, y-srcY1, bitmap, srcX1, srcY1, srcX2, srcY2);
	mem_del(bitmap);
}


static void add_slot(int x1, int y1, int x2, int y2, const char* text, int styleId,
			  int px, int py, int pw, int ph, int maxLine=1, double size=0, int group=0, int align=LABEL_CENTER)
{
	static TestSlot unused;
	TestSlot* slot = slot_count < MAX_TEST_SLOT ? slot_array+slot_count++ : &unused;

	slot->x1 = x1;
	slot->y1 = y1;
	slot->x2 = x2;
	slot->y2 = y2;
	slot->text = text;
	slot->format = LabelFormat(styleId, maxLine, size, align);
	slot->group = group;
	slot->px = px;
	slot->py = py;
	slot->pw = pw;
	slot->ph = ph;
}


// A construction button, as in put_build_label().

static void add_firm_slot(int x, int y, int firmId, const char* text)
{
	const ArtLabel* place = build_label_place(firmId, 1);

	add_slot(x+place->x1, y+place->y1, x+place->x2, y+place->y2, text, LABEL_BUTTON, 0, 0, 0, 0, 3, 13, 0, place->align);
	slot_array[slot_count-1].format.valign = LABEL_TOP;
}


//--------- Begin of static function erase_text ---------//
//
// Cover the rectangle with its clean area, mirrored as many times as needed.
//
static void erase_text(const TestSlot* slot)
{
	if( !slot->pw )
		return;

	char* patch = mem_add(slot->pw * slot->ph);
	int x, y;

	for( y=0 ; y<slot->ph ; y++ )
		memcpy( patch + y*slot->pw, vga_back.buf_ptr(slot->px, slot->py+y), slot->pw );

	for( y=slot->y1 ; y<=slot->y2 ; y++ )
	{
		int sy = (y-slot->y1) % (slot->ph*2);
		sy = MIN(sy, slot->ph*2-1-sy);

		for( x=slot->x1 ; x<=slot->x2 ; x++ )
		{
			int sx = (x-slot->x1) % (slot->pw*2);
			sx = MIN(sx, slot->pw*2-1-sx);
			*vga_back.buf_ptr(x, y) = patch[sy*slot->pw+sx];
		}
	}
	mem_del(patch);
}
//---------- End of static function erase_text ----------//


static const char* sword_1[] = { "Single Player", "Multi-Player", "Encyclopedia", "Hall of Fame", "Credits", "Quit" };
static const char* sword_2[] = { "Training", "New Game", "Load Game", "Scenario", "Cancel" };
static const char* sword_all[] = { "Single Player", "Multi-Player", "Encyclopedia", "Hall of Fame", "Credits",
	"Training", "New Game", "Load Game", "Scenario" };
static const char* scroll_all[] = { "Kingdoms", "Villages", "Economy", "Trade", "Military", "Technology", "Espionage", "Ranking" };
static const char* gold_all[] = { "Start", "Cancel", "Create", "Join", "Ready", "Return" };
static const char* save_all[] = { "Save", "Save New", "Delete", "Load", "Cancel" };
static const char* menu_all[] = { "Options", "Save Game", "Load Game", "Training", "Retire",
	"Quit to Main Menu", "Quit to Windows", "Continue Game" };
static const char* firm_all[] = { "Build button|Factory", "Build button|Inn", "Build button|Market", "Build button|Fort",
	"Build button|Mine", "Build button|Tower of Science", "Build button|War Factory", "Build button|Harbor",
	"Build button|Seat of Power" };
static const char* race_all[] = { "Chinese", "Egyptian", "Greek", "Japanese", "Maya", "Mughul", "Norman", "Persian",
	"Viking", "Zulu" };
static const char* tab_all[] = { "Basic Options", "Advanced Options I", "Advanced Options II", "Goals" };

#define COUNT_OF(a)	((int)(sizeof(a)/sizeof(a[0])))


//--------- Begin of static function build_all_languages ---------//
//
static void build_all_languages()
{
	enum { ROW_HEIGHT=62, TOP=20, SCROLL_X=50, SWORD_X=131, GOLD_X=384, SAVE_X=562, FIRM_X=680 };

	for( int row=0 ; row<=MAX_TEST_LANG ; row++ )
	{
		int y = TOP + row*ROW_HEIGHT + (row > 0 ? 6 : 0);
		int lang = row-1;		// the first row has the originals, blank if their text is not painted any more

		image_button.put_back(SAVE_X, y+17, "SAVE-NEW");
		image_button.put_back(FIRM_X, y, "F-7", 1);
		image_button.put_back(GOLD_X, y+7, "CANCEL-U");
		put_piece(image_interface, "SWRD-1", SWORD_X, y+12, 45, 19, 284, 55);
		{
			char* bitmap = image_button.get_ptr("SCROLL-B");
			vga_back.put_bitmap_area(SCROLL_X-68, y+14, bitmap, 68, 0, 138, 27);
		}

		if( row == 0 )
			continue;

		int scrollX1 = SCROLL_X+76-68, scrollY1 = y+14+8;
		int swordX1 = SWORD_X+72-45, swordY1 = y+12+25-19;

		add_slot(scrollX1, scrollY1, scrollX1+42, scrollY1+15, longest_label(scroll_all, COUNT_OF(scroll_all), lang, 1),
			LABEL_SCROLL, scrollX1, scrollY1, 43, 2);
		add_slot(swordX1, swordY1, swordX1+186, swordY1+23, longest_label(sword_all, COUNT_OF(sword_all), lang, 1),
			LABEL_SWORD, swordX1, swordY1, 18, 24);
		add_slot(GOLD_X+13, y+7+9, GOLD_X+152, y+7+35, longest_label(gold_all, COUNT_OF(gold_all), lang, 1),
			LABEL_GOLD, GOLD_X+13, y+7+9, 10, 27);
		add_slot(SAVE_X+5, y+17+3, SAVE_X+93, y+17+22, longest_label(save_all, COUNT_OF(save_all), lang, 1),
			LABEL_BUTTON, SAVE_X+5, y+17+3, 11, 20);
		add_firm_slot(FIRM_X, y, FIRM_RESEARCH, longest_label(firm_all, COUNT_OF(firm_all), lang, 3));
	}
}
//---------- End of static function build_all_languages ----------//


//--------- Begin of static function build_menus ---------//
//
static void build_menus(int lang)
{
	int i;

	//------- report scrolls and MENU -------//

	image_button.put_back(0, 0, "SCROLL-B");
	image_button.put_back(124, 0, "SCROLL-3");		// the selected one is yellow

	for( i=0 ; i<8 ; i++ )
	{
		static short scrollX[] = { 14, 76, 139, 202, 20, 82, 145, 208 };
		int y1 = i<4 ? 8 : 29;

		add_slot(scrollX[i], y1, scrollX[i]+42, y1+15, find_label(scroll_all[i], lang), LABEL_SCROLL,
			scrollX[i], y1, 43, 2, 1, 0, 1);
	}

	image_button.put_back(280, 6, "MENU-U");

	//------- swords -------//

	put_piece(image_interface, "SWRD-1", 0, 60, 0, 0, 294, 343);
	put_piece(image_interface, "SWRD-2", 296, 60, 0, 0, 286, 293);

	static short sword1Y1[] = { 23, 77, 135, 190, 247, 308 };
	static short sword1Y2[] = { 50, 104, 161, 217, 273, 325 };
	static short sword2Y1[] = { 22, 77, 134, 190, 250 };
	static short sword2Y2[] = { 51, 104, 160, 216, 268 };

	for( i=0 ; i<6 ; i++ )
	{
		int x1 = i==5 ? 98 : 72, x2 = i==5 ? 236 : 258;
		add_slot(x1, 60+sword1Y1[i], x2, 60+sword1Y2[i], find_label(sword_1[i], lang), LABEL_SWORD,
			x1, 60+sword1Y1[i], 18, sword1Y2[i]-sword1Y1[i]+1, 1, i==5 ? 20 : 0, 2);
	}
	for( i=0 ; i<5 ; i++ )
	{
		int x1 = 296 + (i==4 ? 98 : 72), x2 = 296 + (i==4 ? 234 : 254);
		add_slot(x1, 60+sword2Y1[i], x2, 60+sword2Y2[i], find_label(sword_2[i], lang), LABEL_SWORD,
			x1, 60+sword2Y1[i], 18, sword2Y2[i]-sword2Y1[i]+1, 1, i==4 ? 20 : 0, 3);
	}

	//------- START, CANCEL... -------//

	for( i=0 ; i<6 ; i++ )
	{
		static const char* bitmapName[] = { "START-U", "CANCEL-U", "CREATE-U", "JOIN-U", "READY-U", "RETURN-U" };
		int y = 62+i*52;

		image_button.put_back(610, y, bitmapName[i]);
		add_slot(610+13, y+9, 610+152, y+35, find_label(gold_all[i], lang), LABEL_GOLD, 610+13, y+9, 10, 27,
			1, 0, 5+i/2);		// the ones that are seen together
	}
	add_slot(280+7, 6+7, 280+63, 6+34, find_label("Menu", lang), LABEL_MENU, 610+13, 62+11, 10, 24);

	//------- construction -------//

	for( i=0 ; i<9 ; i++ )
	{
		static const char* bitmapName[] = { "F-2", "F-3", "F-4", "F-5", "F-6", "F-7", "F-8", "F-9", "F-1-1" };
		int x = i<8 ? i*100 : 300, y = i<8 ? 470 : 408;

		image_button.put_back(x, y, bitmapName[i], 1);
		add_firm_slot(x, y, i<8 ? FIRM_FACTORY+i : FIRM_BASE, find_label(firm_all[i], lang));
	}

	//------- save and load -------//

	for( i=0 ; i<5 ; i++ )
	{
		image_button.put_back(i*110, 540, "SAVE-NEW");
		add_slot(i*110+5, 540+3, i*110+93, 540+22, find_label(save_all[i], lang), LABEL_BUTTON,
			i*110+5, 540+3, 11, 20, 1, 0, 4);
	}
}
//---------- End of static function build_menus ----------//


//--------- Begin of static function build_options ---------//
//
static void build_options(int lang)
{
	int i;

	put_piece(image_interface, "GAMEMENU", 0, 0, 0, 0, 349, 399);
	image_button.put_back(700, 570, "SAVE-NEW");

	for( i=0 ; i<8 ; i++ )
	{
		static char menuText[8][100];
		static const char* keyArray[8] = { " (O)", " (S)", " (L)", "", "", "", "", "" };
		int y1 = 97+i*34;

		snprintf(menuText[i], sizeof(menuText[i]), "%s%s", find_label(menu_all[i], lang), keyArray[i]);
		add_slot(94, y1, 253, y1+24, menuText[i], LABEL_BUTTON, 94, y1, 14, 25, 1, 0, 1);
	}

	//------- races -------//

	put_piece(image_menu_plus, "SPG-BSC", 370, 20, 221, 205, 612, 268);

	for( i=0 ; i<10 ; i++ )
	{
		int x1 = 370+4+(i%5)*78, y1 = 20+4+(i/5)*33;
		add_slot(x1, y1, x1+70, y1+23, find_label(race_all[i], lang), LABEL_BUTTON, 705, 574, 11, 14, 1, 15, 2);
	}

	//------- tabs, in two lines -------//

	put_piece(image_menu_plus, "SPG-BSC", 200, 410, 88, 126, 656, 185);

	for( i=0 ; i<4 ; i++ )
	{
		static short tabX[] = { 100, 243, 384, 528 };
		int x1 = 200-88+tabX[i];
		add_slot(x1, 410+10, x1+112, 410+53, find_label(tab_all[i], lang), LABEL_BUTTON, 705, 574, 11, 14, 2, 17, 3);
	}

	//------- language: heading of the list, option menu, button of the list and of the main menu -------//

	static const char longestName[] = "Portugu\303\252s (Brasil)";

	add_slot(400, 120, 569, 151, find_label("Language", lang), LABEL_BUTTON, 705, 574, 11, 14, 1, 22);
	add_slot(400, 160, 510, 194, find_label("Language", lang), LABEL_BUTTON, 705, 574, 11, 14, 1, 20, 0, LABEL_LEFT);
	add_slot(400, 200, 557, 224, find_label(longestName, lang), LABEL_BUTTON, 705, 574, 11, 14);
	add_slot(400, 230, 508, 260, find_label(longestName, lang), LABEL_GOLD, 705, 574, 11, 14, 1, 16);
}
//---------- End of static function build_options ----------//


//--------- Begin of static function build_option_menu ---------//
//
// The same rectangles and sizes as disp_label() in OOPTMENU.cpp.
//
static void build_option_menu(int lang)
{
	enum { HEADING=1, SLIDE, MUSIC_BUTTON, HELP_BUTTON, REPORT_BUTTON, NEWS_BUTTON, ICON_BUTTON, PATH_BUTTON };

	static const struct
	{
		short		x1, y1, x2, y2;
		const char*	key;
		int		group;
	}
	labelArray[] =
	{
		{  63, 116, 255, 149, "Sound Effects Volume", HEADING },
		{ 429, 116, 557, 149, "Music Volume", HEADING },
		{  63, 162, 173, 195, "Play Music", HEADING },
		{  63, 244, 113, 277, "Help", HEADING },
		{ 389, 244, 563, 277, "Reports Background", HEADING },
		{  63, 320, 189, 353, "Display News", HEADING },
		{ 389, 320, 563, 353, "Show Unit Identities", HEADING },
		{  63, 402, 188, 435, "Game Speed", HEADING },
		{  63, 448, 188, 481, "Scrolling Speed", HEADING },
		{ 389, 422, 563, 455, "Show Unit Paths", HEADING },

		{ 264, 104, 314, 120, "Options|Volume|Silent", SLIDE },
		{ 316, 104, 356, 120, "Options|Volume|Low", SLIDE },
		{ 372, 104, 420, 120, "Options|Volume|High", SLIDE },
		{ 566, 104, 616, 120, "Options|Volume|Silent", SLIDE },
		{ 618, 104, 658, 120, "Options|Volume|Low", SLIDE },
		{ 674, 104, 722, 120, "Options|Volume|High", SLIDE },
		{ 194, 391, 234, 407, "Options|Speed|Paused", SLIDE },
		{ 236, 391, 292, 407, "Options|Speed|Low", SLIDE },
		{ 304, 391, 352, 407, "Options|Speed|High", SLIDE },
		{ 198, 434, 252, 450, "Options|Speed|Low", SLIDE },
		{ 304, 434, 352, 450, "Options|Speed|High", SLIDE },

		{ 187, 166, 251, 189, "Chinese", MUSIC_BUTTON },
		{ 265, 166, 329, 189, "Greek", MUSIC_BUTTON },
		{ 343, 166, 407, 189, "Japanese", MUSIC_BUTTON },
		{ 421, 166, 485, 189, "Maya", MUSIC_BUTTON },
		{ 499, 166, 563, 189, "Persian", MUSIC_BUTTON },
		{ 577, 166, 641, 189, "Norman", MUSIC_BUTTON },
		{ 655, 166, 719, 189, "Viking", MUSIC_BUTTON },
		{ 126, 248, 190, 271, "Options|Help|None", HELP_BUTTON },
		{ 204, 248, 268, 271, "Options|Help|Brief", HELP_BUTTON },
		{ 282, 248, 346, 271, "Options|Help|Detailed", HELP_BUTTON },
		{ 578, 248, 642, 271, "Options|Reports|Opaque", REPORT_BUTTON },
		{ 656, 248, 720, 271, "Options|Reports|Transparent", REPORT_BUTTON },
		{ 204, 324, 268, 347, "Options|News|All", NEWS_BUTTON },
		{ 282, 324, 346, 347, "Options|News|Major", NEWS_BUTTON },
		{ 578, 324, 642, 347, "Options|Identities|Always", ICON_BUTTON },
		{ 656, 324, 720, 347, "Options|Identities|Under Cursor", ICON_BUTTON },
		{ 578, 412, 642, 435, "No", PATH_BUTTON },
		{ 656, 412, 720, 435, "Options|Paths|World Map", PATH_BUTTON },
		{ 578, 444, 642, 467, "Options|Paths|Main Map", PATH_BUTTON },
		{ 656, 444, 720, 467, "Options|Paths|Both", PATH_BUTTON },
	};

	put_piece(image_interface, "OPTIONS", 0, 0, 0, 0, VGA_WIDTH-1, VGA_HEIGHT-1);

	for( int i=0 ; i<COUNT_OF(labelArray) ; i++ )
	{
		int group = labelArray[i].group;

		add_slot(labelArray[i].x1, labelArray[i].y1, labelArray[i].x2, labelArray[i].y2, find_label(labelArray[i].key, lang),
			LABEL_BUTTON, 0, 0, 0, 0, group==SLIDE ? 1 : 2, group==HEADING ? 20 : group==SLIDE ? 13 : 15, group,
			group==HEADING ? LABEL_LEFT : LABEL_CENTER);
	}
}
//---------- End of static function build_option_menu ----------//


//--------- Begin of static function build_game_page ---------//
//
static void build_game_page(int gamePage, int lang)
{
	static char textArray[MAX_GAME_LABEL][400];
	GameLabel labelArray[MAX_GAME_LABEL];
	const char* imageName = game_page_array[gamePage].image_name;
	const char* titleName = game_page_array[gamePage].title_name;

	if( !titleName )
		image_menu.put_back(0, 0, imageName);
	else
	{
		image_menu.put_to_buf(&vga_back, imageName);
		if( strstr(imageName, "BSC") || strstr(imageName, "PG") == imageName+4 )		// see OGAMSING.cpp
			image_menu_plus.put_to_buf(&vga_back, imageName);
		image_menu.put_back(234, 15, titleName);
	}

	int count = get_game_label(game_page_array[gamePage].page_id, game_page_array[gamePage].game_mode, labelArray);

	for( int i=0 ; i<count ; i++ )
	{
		GameLabel* label = labelArray+i;
		char key[200];

		snprintf(key, sizeof(key), "%s%s%s", label->context ? label->context : "", label->context ? "|" : "", label->text);
		get_label_part(textArray[i], sizeof(textArray[i]), find_label(key, lang), label->part);

		if( textArray[i][0] )		// there may be nothing after the number
			add_slot(label->x1, label->y1, label->x2, label->y2, textArray[i], label->format.style_id, 0, 0, 0, 0,
				label->format.max_line, label->format.size, label->group, label->format.align);
	}
}
//---------- End of static function build_game_page ----------//


//--------- Begin of static function build_limits ---------//
//
// The same button with longer and longer texts, until they have to be cut.
//
static void build_limits()
{
	static const char* textArray[] =
	{
		"Ñandú ¿Sí?",
		"Große Straße",
		"Żółć gęślą jaźń",
		"Ĝuĵaĥo ŝaŭmĉa",
		"Щёголь съел ёжика",
		"Œuvre çà et là, Noël",
		"Reichsschatzkanzlei öffnen",
		"Государственная сокровищница",
		"Donaudampfschifffahrtsgesellschaft",
		"Pneumonoultramicroscopicsilicovolcanoconiosis",
		"Превысокомногорассмотрительствующий",
	};

	for( int i=0 ; i<COUNT_OF(textArray) ; i++ )
	{
		int y = 22+i*52;

		{
			char* bitmap = image_button.get_ptr("SCROLL-B");
			vga_back.put_bitmap_area(10-68, y+10, bitmap, 68, 0, 138, 27);
		}
		put_piece(image_interface, "SWRD-1", 90, y+5, 45, 19, 284, 55);
		image_button.put_back(345, y, "START-U");
		image_button.put_back(530, y+10, "SAVE-NEW");

		add_slot(18, y+18, 60, y+33, textArray[i], LABEL_SCROLL, 18, y+18, 43, 2);
		add_slot(117, y+11, 303, y+34, textArray[i], LABEL_SWORD, 117, y+11, 18, 24);
		add_slot(358, y+9, 497, y+35, textArray[i], LABEL_GOLD, 358, y+9, 10, 27);
		add_slot(535, y+13, 623, y+32, textArray[i], LABEL_BUTTON, 535, y+13, 11, 20);
		add_slot(645, y+2, 790, y+46, textArray[i], LABEL_BUTTON, 535, y+14, 11, 14, 2);
	}
}
//---------- End of static function build_limits ----------//


// The text without line feeds, for the report.

static const char* one_line(const char* text)
{
	static char buf[500];

	snprintf(buf, sizeof(buf), "%s", text);
	for( char* p=buf ; *p ; p++ )
	{
		if( *p == '\n' )
			*p = '/';
	}
	return buf;
}


//--------- Begin of static function disp_page ---------//
//
static void disp_page(int page, int lang, FILE* report)
{
	static const char* pageName[PAGE_GAME] = { "all languages", "menus", "options", "option menu" };
	int i, j;

	vga_back.bar(0, 0, VGA_WIDTH-1, VGA_HEIGHT-1, V_BLACK);
	slot_count = 0;

	switch( page )
	{
	case 0:
		build_all_languages();
		break;
	case 1:
		build_menus(lang);
		break;
	case 2:
		build_options(lang);
		break;
	case 3:
		build_option_menu(lang);
		break;
	case PAGE_LIMITS:
		build_limits();
		break;
	default:
		build_game_page(page-PAGE_GAME, lang);
		break;
	}

	for( i=0 ; i<slot_count ; i++ )
		erase_text(slot_array+i);

	//------- the labels take turns: back buffer, front buffer, bitmap in memory -------//

	enum { ON_BACK, ON_FRONT, ON_BITMAP, WAY_COUNT };
	LabelResult resultArray[MAX_TEST_SLOT];

	for( int useBack=1 ; useBack>=0 ; useBack-- )
	{
		if( useBack )
			vga.use_back();
		else
		{
			vga_util.blt_buf(0, 0, VGA_WIDTH-1, VGA_HEIGHT-1);
			vga.use_front();
		}

		for( i=0 ; i<slot_count ; i++ )
		{
			TestSlot* slot = slot_array+i;
			LabelFormat format = slot->format;

			int way = i % WAY_COUNT;

			if( useBack == (way==ON_FRONT) )
				continue;

			for( j=0 ; slot->group && j<slot_count ; j++ )
			{
				TestSlot* other = slot_array+j;
				if( other->group == slot->group )
				{
					LabelFormat otherFormat = other->format;		// its size may be another one
					label_text.fit(other->x2-other->x1+1, other->y2-other->y1+1, other->text, &otherFormat);
					format.tight = MAX(format.tight, otherFormat.tight);
				}
			}

			if( way == ON_BITMAP )
			{
				int width = slot->x2-slot->x1+1, height = slot->y2-slot->y1+1;
				char* bitmap = mem_add(4 + width*height);
				LabelResult* result = resultArray+i;

				vga_back.read_bitmap(slot->x1, slot->y1, slot->x2, slot->y2, bitmap);
				*result = label_text.put_bitmap(bitmap, 0, 0, width-1, height-1, slot->text, format);
				vga_back.put_bitmap(slot->x1, slot->y1, bitmap);
				mem_del(bitmap);

				result->x1 += slot->x1;
				result->y1 += slot->y1;
				result->x2 += slot->x1;
				result->y2 += slot->y1;
			}
			else
				resultArray[i] = label_text.put(slot->x1, slot->y1, slot->x2, slot->y2, slot->text, format);
		}
	}

	for( i=0 ; i<slot_count ; i++ )
	{
		TestSlot* slot = slot_array+i;
		LabelResult* result = resultArray+i;

		if( show_rect )
			vga_front.rect(slot->x1-1, slot->y1-1, slot->x2+1, slot->y2+1, 1, V_RED);

		if( report )		// whole numbers only, some locales write a comma in the decimals
			fprintf(report, "{\"pagina\": %d, \"idioma\": \"%s\", \"estilo\": %d, \"texto\": \"%s\", "
				"\"rect\": [%d, %d, %d, %d], \"tinta\": [%d, %d, %d, %d], \"letra_x10\": %d, \"ancho_pct\": %d, "
				"\"lineas\": %d, \"cortada\": %d, \"faltan\": %d, \"afuera\": %d}\n",
				page, page>0 && page<PAGE_LIMITS ? (lang<0 ? "catalogo" : label_array[0][lang]) : "todos",
				slot->format.style_id, one_line(slot->text), slot->x1, slot->y1, slot->x2, slot->y2,
				result->x1, result->y1, result->x2, result->y2, (int)(result->size*10+0.5), (int)(result->narrow*100+0.5),
				result->line_count, result->is_cut, result->missing_count, result->outside_count);
	}

	//------- what this is, in a corner -------//

	if( page == 0 )
	{
		for( i=0 ; i<MAX_TEST_LANG ; i++ )
			font_san.put(2, 20+(i+1)*62+6+24, label_array[0][i]);
	}
	else if( page == PAGE_LIMITS )
		font_san.put(400, 2, "limits");
	else
	{
		int x = font_san.put(380, 2, page<PAGE_GAME ? pageName[page] : game_page_array[page-PAGE_GAME].page_name);
		font_san.put(x+10, 2, lang<0 ? "gettext" : label_array[0][lang]);
	}
}
//---------- End of static function disp_page ----------//


//--------- Begin of static function report_encyclopedia ---------//
//
// All the texts of the encyclopedia in all the languages, without the pictures.
//
static void report_encyclopedia(FILE* report)
{
	char oldLanguage[LocaleRes::LANGUAGE_LEN+1];
	strcpy( oldLanguage, locale_res.language );

	vga.use_back();

	for( int i=0 ; i<MAX_TEST_LANG ; i++ )
	{
		if( !locale_res.set_language(label_array[0][i]) )
			continue;

		ency_report(report, label_array[0][i]);
		ency_draw_frame();

		for( int classId=1 ; classId<=ENCY_FRYHTANS ; classId++ )
		{
			int count = ency_text_count(classId);

			if( classId == ENCY_FRYHTANS )
				count += ency_text_count(ENCY_LAIRS);

			ency_draw_list(classId, 1);

			for( int j=1 ; j<=count ; j++ )
				ency_draw_plate(classId, j);
		}
		ency_draw_list(ENCY_FRYHTANS, ency_text_count(ENCY_FRYHTANS));		// the other pages
		ency_draw_list(ENCY_FRYHTANS, ency_text_count(ENCY_FRYHTANS)+1);
	}

	ency_report(NULL, NULL);
	vga.use_front();
	locale_res.set_language(oldLanguage);
}
//---------- End of static function report_encyclopedia ----------//


//--------- Begin of static function report_images ---------//
//
// The texts of the construction buttons, the banners, the credits and the initials of the
// icons in all the languages, from the catalogs and without the pictures.
//
static void report_images(FILE* report)
{
	char oldLanguage[LocaleRes::LANGUAGE_LEN+1];
	strcpy( oldLanguage, locale_res.language );

	vga.use_back();

	for( int i=0 ; i<MAX_TEST_LANG ; i++ )
	{
		if( !locale_res.set_language(label_array[0][i]) )
			continue;

		int j;
		art_label_report(report, label_array[0][i]);

		for( j=FIRM_FACTORY ; j<=FIRM_HARBOR ; j++ )
			put_build_label(0, 0, j, 0);
		for( j=1 ; j<=MAX_RACE ; j++ )
			put_build_label(0, 0, FIRM_BASE, j);

		for( j=1 ; j<=tutor.tutor_count ; j++ )
			put_banner_label(21, 19, tutor[j]->code, _(tutor[j]->des), LABEL_BANNER_LIT);

		for( j=0 ; j<BANNER_COUNT ; j++ )
		{
			for( int dirId=0 ; dirId<MAX_SCENARIO_PATH ; dirId++ )
			{
				char title[100];
				String str;

				str  = DIR_SCENARIO_PATH(dirId);
				str += banner_label_array[j].image_name;
				str += ".SCT";

				if( !DIR_SCENARIO_PATH(dirId)[0] || !misc.is_file_exist(str) )
					continue;

				FileTxt fileTxt(str);
				fileTxt.read_line(title, sizeof(title)-1);
				put_banner_label(21, 19, banner_label_array[j].image_name, _(title), LABEL_BANNER);
			}
		}

		for( j=1 ; j<=6 ; j++ )
			disp_credit_text(j);

		put_name_label(0, 0);
		put_hall_label();
		write_icon_initials();

		art_label_report(NULL, NULL);		// set_language() writes the initials too
	}

	vga.use_front();
	locale_res.set_language(oldLanguage);
}
//---------- End of static function report_images ----------//


//--------- Begin of function run_label_test ---------//
//
int run_label_test(const char* fileName, const char* reportName)
{
	int page=0, lang=0;

	if( !load_labels(fileName) )
	{
		fprintf(stderr, "Unable to read the labels from %s\n", fileName);		// no dialog, there may be nobody to close it
		return 0;
	}

	mouse_cursor.set_icon(CURSOR_NORMAL);

	if( reportName )
	{
		FILE* report = fopen(reportName, "w");

		if( report )
		{
			uint32_t startTime = misc.get_time();
			disp_page(0, 0, report);
			for( int i=-1 ; i<MAX_TEST_LANG ; i++ )
			{
				for( int j=1 ; j<PAGE_LIMITS ; j++ )
					disp_page(j, i, report);
			}
			disp_page(PAGE_LIMITS, 0, report);
			report_encyclopedia(report);
			report_images(report);
			fprintf(report, "{\"fin\": true, \"ms\": %u}\n", (unsigned) (misc.get_time()-startTime));
			fclose(report);
		}
	}

	if( text_check.is_on )		// the test of the test that looks for texts that are cut
	{
		vga_front.bar(0, 0, VGA_WIDTH-1, VGA_HEIGHT-1, VGA_GRAY+10);
		text_check.draw_samples();
	}
	else
		disp_page(page, lang, NULL);

	while( !sys.signal_exit_flag )
	{
		sys.yield();
		vga.flip();
		mouse.get_event();

		if( !mouse.is_key_event() )
			continue;

		switch( mouse.key_code )
		{
		case KEY_RIGHT:
			page = (page+1) % PAGE_COUNT;
			break;
		case KEY_LEFT:
			page = (page+PAGE_COUNT-1) % PAGE_COUNT;
			break;
		case KEY_DOWN:		// after the last language comes the one of the session, through gettext
			lang = lang == MAX_TEST_LANG-1 ? -1 : lang+1;
			break;
		case KEY_UP:
			lang = lang == -1 ? MAX_TEST_LANG-1 : lang-1;
			break;
		case 'r':
			show_rect = !show_rect;
			break;
		case KEY_ESC:
			sys.signal_exit_flag = 1;
			break;
		default:
			continue;
		}
		disp_page(page, lang, NULL);
	}

	mem_del(file_text);
	return 1;
}
//---------- End of function run_label_test ----------//


//--------- Begin of function run_help_test ---------//
//
// Draw all the help messages in the language of the session, the ones of HELP.RES and the
// names that the game shows as such, and report the texts that don't fit in their box.
//
void run_help_test()
{
	if( !text_check.is_on )
	{
		fprintf(stderr, "-testhelps needs -testtexts\n");
		return;
	}

	int i, textCount=0;

	vga.use_front();
	vga_front.bar(0, 0, VGA_WIDTH-1, VGA_HEIGHT-1, VGA_GRAY+10);

	for( i=0 ; i<help.help_info_count ; i++ )
	{
		const HelpInfo* helpInfo = help.help_info_array+i;

		textCount += test_help( _(helpInfo->help_title), *helpInfo->help_text_ptr ? _(helpInfo->help_text_ptr) : "" );
	}

	for( i=0 ; i<MAX_UNIT_TYPE ; i++ )
	{
		textCount += test_help( _(unit_help_general[i]), "" );
		textCount += test_help( _(unit_help_king[i]), "" );
	}

	game_set.open_set(1);
	unit_res.init();
	raw_res.init();

	for( i=1 ; i<=MAX_UNIT_TYPE ; i++ )
		textCount += test_help( _(unit_res[i]->name), "" );
	for( i=1 ; i<=MAX_RAW ; i++ )
	{
		textCount += test_help( _(raw_res[i]->name), "" );
		textCount += test_help( raw_res.product_name(i), "" );
	}

	raw_res.deinit();
	unit_res.deinit();
	game_set.close_set();

	text_check.end_report(textCount, 0);
}
//---------- End of function run_help_test ----------//


// Return: how many texts were looked at
//
static int test_help(const char* title, const char* detail)
{
	int textCount=0;

	for( int helpMode=BRIEF_HELP ; helpMode<=DETAIL_HELP ; helpMode++ )
	{
		config.help_mode = helpMode;
		mouse.hide();
		help.draw_help( VGA_WIDTH/2, VGA_HEIGHT/2, title, detail );
		textCount += text_check.report();
		help.rest_scr();
	}
	return textCount;
}
