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

//Filename    : LanguageMenu.cpp
//Description : List to choose the language of the game
//
// Every language is shown with its own name, so that it can be found by someone who
// doesn't understand the current one. That is why these names are not translated, and
// why they are written with LabelText: the fonts only have the letters of one language.
//
// The images are pieces of the ones that the game already has.

#include <ALL.h>
#include <KEY.h>
#include <OFILE.h>
#include <OIMGRES.h>
#include <OMOUSE.h>
#include <OMOUSECR.h>
#include <OMUSIC.h>
#include <OSYS.h>
#include <OVGA.h>
#include <vga_util.h>
#include <LabelText.h>
#include <LanguageMenu.h>
#include <LocaleRes.h>
#include "gettext.h"

#define CHOICE_FILE_NAME	"language.txt"

//------- Define the languages -------//

struct LanguageInfo
{
	const char*	code;		// as in LocaleRes::language
	const char*	name;		// UTF-8
};

static const LanguageInfo language_array[LanguageMenu::LANGUAGE_COUNT] =
{
	{ "en",    "English" },
	{ "es",    "Espa\303\261ol" },
	{ "de",    "Deutsch" },
	{ "fr",    "Fran\303\247ais" },
	{ "pl",    "Polski" },
	{ "pt_BR", "Portugu\303\252s (Brasil)" },
	{ "ru",    "\320\240\321\203\321\201\321\201\320\272\320\270\320\271" },
	{ "eo",    "Esperanto" },
	{ "it",    "Italiano" },
};

//------- Define constant -------//

enum { LIST_WIDTH=217,
       LIST_HEIGHT=336,
       LIST_X1=(VGA_WIDTH-LIST_WIDTH)/2,
       LIST_Y1=(VGA_HEIGHT-LIST_HEIGHT)/2,
       MAIN_LIST_Y1=188,			// in the main menu, under the title
       LIST_X2=LIST_X1+LIST_WIDTH-1 };

enum { ROW_X1=LIST_X1+(LIST_WIDTH-STONE_BUTTON_WIDTH)/2,
       ROW_TOP=48,				// from the top of the list
       ROW_HEIGHT=(LIST_HEIGHT-ROW_TOP-9)/LanguageMenu::LANGUAGE_COUNT,		// 31: lower than a stone button, so that all of them fit
       ROW_X2=ROW_X1+STONE_BUTTON_WIDTH-1 };

enum { GLOBE_SIZE=35 };

enum { MAIN_BUTTON_X1=10,
       MAIN_BUTTON_Y1=557,
       MAIN_BUTTON_X2=164,
       MAIN_BUTTON_Y2=595 };

enum { SWORD_X1=250, SWORD_Y1=190, SWORD_X2=560, SWORD_Y2=540 };		// all the swords of the main menu

enum { OPTION_PANEL_X1=220, OPTION_PANEL_Y1=17 };

LanguageMenu language_menu;

//------- Define static functions -------//

static const char*	current_name();
static void		copy_back(int srcX1, int srcY1, int srcX2, int srcY2, int x, int y);
static void		put_name(int x, int y, const char* name);
static void		put_row(int x, int y);
static void		put_row_frame(int x, int y);
static void		put_globe(int x, int y);


LanguageMenu::LanguageMenu()
{
	active_flag = 0;
	refresh_flag = 0;
	pressed_id = -1;
	is_button_lit = 0;
	list_y1 = LIST_Y1;
}


//--------- Begin of function LanguageMenu::code ---------//
//
const char* LanguageMenu::code(int i)
{
	return language_array[i].code;
}
//---------- End of function LanguageMenu::code ----------//


//--------- Begin of function LanguageMenu::load_choice ---------//
//
int LanguageMenu::load_choice()
{
	FilePath fullPath(sys.dir_config);
	fullPath += CHOICE_FILE_NAME;

	File file;
	if( fullPath.error_flag || !misc.is_file_exist(fullPath) || !file.file_open(fullPath, 0) )
		return 0;

	char code[32];
	memset( code, 0, sizeof(code) );
	file.file_read(code, sizeof(code)-1);
	file.file_close();

	for( int len=strlen(code) ; len>0 && isspace((unsigned char) code[len-1]) ; len-- )
		code[len-1] = 0;

	for( int i=0 ; i<LANGUAGE_COUNT ; i++ )
	{
		if( !strcmp(code, language_array[i].code) )
			return locale_res.set_language(code);
	}
	return 0;
}
//---------- End of function LanguageMenu::load_choice ----------//


//--------- Begin of function LanguageMenu::save_choice ---------//
//
int LanguageMenu::save_choice()
{
	FilePath fullPath(sys.dir_config);
	fullPath += CHOICE_FILE_NAME;

	File file;
	if( fullPath.error_flag || !file.file_create(fullPath, 0) )
		return 0;

	char line[LocaleRes::LANGUAGE_LEN+2];
	strcpy(line, locale_res.language);
	strcat(line, "\n");
	return file.file_write(line, strlen(line));
}
//---------- End of function LanguageMenu::save_choice ----------//


//--------- Begin of function LanguageMenu::enter ---------//
//
void LanguageMenu::enter()
{
	list_y1 = LIST_Y1;
	active_flag = 1;
	refresh_flag = 1;
	pressed_id = -1;
	mouse_cursor.set_icon(CURSOR_NORMAL);
}
//---------- End of function LanguageMenu::enter ----------//


//--------- Begin of function LanguageMenu::disp ---------//
//
void LanguageMenu::disp(int needRepaint)
{
	if( !active_flag || (!refresh_flag && !needRepaint) )
		return;

	refresh_flag = 0;

	char useBackBuf = vga.use_back_buf;
	vga.use_back();

	//------- the panel is the one of the information area -------//

	put_piece(image_interface, "MAINSCR", 580, 261, 580+LIST_WIDTH-1, 261+LIST_HEIGHT-1, LIST_X1, list_y1);

	label_text.put(ROW_X1, list_y1+10, ROW_X2, list_y1+ROW_TOP-6, _("Language"), LabelFormat(LABEL_BUTTON, 1, 22));

	//------- languages -------//

	for( int i=0 ; i<LANGUAGE_COUNT ; i++ )
	{
		int y1 = list_y1+ROW_TOP+i*ROW_HEIGHT, y2 = y1+ROW_HEIGHT-1;

		put_row(ROW_X1, y1);
		label_text.put(ROW_X1+4, y1+2, ROW_X2-8, y2-4, language_array[i].name, LABEL_BUTTON);

		if( !locale_res.has_language(language_array[i].code) )
			vga_back.adjust_brightness(ROW_X1, y1, ROW_X2, y2, -8);

		else if( pressed_id >= 0 ? i==pressed_id : !strcmp(language_array[i].code, locale_res.language) )
		{
			vga_back.adjust_brightness(ROW_X1, y1, ROW_X2, y2, -2);
			put_row_frame(ROW_X1, y1);
		}
	}

	if( !useBackBuf )
	{
		vga.use_front();
		vga_util.blt_buf(LIST_X1, list_y1, LIST_X2, list_y1+LIST_HEIGHT-1, 0);
	}
}
//---------- End of function LanguageMenu::disp ----------//


//--------- Begin of function LanguageMenu::detect ---------//
//
// Wait for the button of the mouse to be released before doing anything, otherwise
// what there is under the list could take it as its own.
//
int LanguageMenu::detect()
{
	if( !active_flag )
		return 0;

	if( pressed_id >= 0 )
	{
		if( mouse.left_press )
			return 0;

		close();
		return locale_res.set_language(language_array[pressed_id].code);
	}

	for( int i=0 ; i<LANGUAGE_COUNT ; i++ )
	{
		int y1 = list_y1+ROW_TOP+i*ROW_HEIGHT;

		if( mouse.single_click(ROW_X1, y1, ROW_X2, y1+ROW_HEIGHT-1)
			&& locale_res.has_language(language_array[i].code) )
		{
			pressed_id = i;
			refresh_flag = 1;
			return 0;
		}
	}

	if( mouse.key_code==KEY_ESC || mouse.any_click(RIGHT_BUTTON) )
		close();

	return 0;
}
//---------- End of function LanguageMenu::detect ----------//


//--------- Begin of function LanguageMenu::disp_button ---------//
//
void LanguageMenu::disp_button(int isLit)
{
	char useBackBuf = vga.use_back_buf;
	vga.use_back();

	int x1, y1, x2, y2;
	put_menu_plate(0, isLit, &x1, &y1, &x2, &y2);
	put_globe(MAIN_BUTTON_X1+3, MAIN_BUTTON_Y1+2);
	label_text.put(MAIN_BUTTON_X1+41, MAIN_BUTTON_Y1+4, MAIN_BUTTON_X2-5, MAIN_BUTTON_Y2-4, current_name(), LabelFormat(LABEL_GOLD, 1, 16));

	if( !useBackBuf )
		vga.use_front();

	vga_util.blt_buf(MAIN_BUTTON_X1, MAIN_BUTTON_Y1, MAIN_BUTTON_X2, MAIN_BUTTON_Y2, 0);
	is_button_lit = isLit;
}
//---------- End of function LanguageMenu::disp_button ----------//


//--------- Begin of function LanguageMenu::detect_button ---------//
//
int LanguageMenu::detect_button()
{
	//------- light it up while the mouse is on it, like the swords -------//

	int isLit = mouse.in_area(MAIN_BUTTON_X1, MAIN_BUTTON_Y1, MAIN_BUTTON_X2, MAIN_BUTTON_Y2);

	if( isLit != is_button_lit )
		disp_button(isLit);

	if( !mouse.single_click(MAIN_BUTTON_X1, MAIN_BUTTON_Y1, MAIN_BUTTON_X2, MAIN_BUTTON_Y2) )
		return 0;

	//------- without the swords, they would stick out at the sides of the list -------//

	put_piece(image_interface, "M_MAIN", SWORD_X1, SWORD_Y1, SWORD_X2, SWORD_Y2, SWORD_X1, SWORD_Y1);
	vga_util.blt_buf(SWORD_X1, SWORD_Y1, SWORD_X2, SWORD_Y2, 0);

	enter();
	list_y1 = MAIN_LIST_Y1;

	while( is_active() && sys.signal_exit_flag != 1 )
	{
		sys.yield();
		vga.flip();
		mouse.get_event();
		disp();
		sys.blt_virtual_buf();

		if( detect() )
			save_choice();
	}

	close();
	return 1;
}
//---------- End of function LanguageMenu::detect_button ----------//


//--------- Begin of function LanguageMenu::disp_option ---------//
//
void LanguageMenu::disp_option()
{
	enum { X=OPTION_PANEL_X1, Y=OPTION_PANEL_Y1 };

	char useBackBuf = vga.use_back_buf;
	vga.use_back();

	//------- a copy of the panel of "Show Unit Paths", without what there is inside -------//

	copy_back(381, 381, 746, 407, X,     Y);
	copy_back(381, 408, 571, 425, X,     Y+27);
	copy_back(396, 408, 553, 425, X+191, Y+27);
	copy_back(730, 408, 746, 425, X+349, Y+27);
	copy_back(381, 474, 746, 497, X,     Y+45);

	put_globe(X+16, Y+15);
	label_text.put(X+58, Y+15, X+168, Y+49, _("Language"), LabelFormat(LABEL_BUTTON, 1, 20, LABEL_LEFT));

	put_stone_button(OPTION_BUTTON_X1+1, OPTION_BUTTON_Y1);
	vga_back.rect(OPTION_BUTTON_X1, OPTION_BUTTON_Y1-1, OPTION_BUTTON_X2, OPTION_BUTTON_Y2+1, 1, V_BLACK);
	put_name(OPTION_BUTTON_X1+1, OPTION_BUTTON_Y1, current_name());

	if( !useBackBuf )
		vga.use_front();
}
//---------- End of function LanguageMenu::disp_option ----------//


static const char* current_name()
{
	for( int i=0 ; i<LanguageMenu::LANGUAGE_COUNT ; i++ )
	{
		if( !strcmp(language_array[i].code, locale_res.language) )
			return language_array[i].name;
	}
	return locale_res.language;		// one from config.txt that is not in the list
}


void get_menu_plate(int plateId, int *x1, int *y1, int *x2, int *y2)
{
	enum { PLATE_INTERVAL=44 };

	*x1 = MAIN_BUTTON_X1;
	*x2 = MAIN_BUTTON_X2;
	*y1 = MAIN_BUTTON_Y1 - plateId*PLATE_INTERVAL;
	*y2 = MAIN_BUTTON_Y2 - plateId*PLATE_INTERVAL;
}


void put_menu_plate(int plateId, int isLit, int *x1, int *y1, int *x2, int *y2)
{
	get_menu_plate(plateId, x1, y1, x2, y2);

	put_piece(image_interface, "M_MAIN", *x1, *y1, *x2, *y2, *x1, *y1);
	vga_util.d3_panel2_up(*x1, *y1, *x2, *y2, 0, 1);		// 1-border only

	if( isLit )		// only the stone and not the text, that would fade
	{
		vga_back.adjust_brightness(*x1, *y1, *x2, *y2, 3);
		vga_back.rect(*x1, *y1, *x2, *y2, 1, V_YELLOW);
	}
}


// Put a part of a large image on the back buffer.

void put_piece(ImageRes& imageRes, const char* imageName, int srcX1, int srcY1, int srcX2, int srcY2, int x, int y)
{
	int size;
	File* file = imageRes.get_file(imageName, size);
	char* bitmap = mem_add(size);

	file->file_read(bitmap, size);
	vga_back.put_bitmap_area(x-srcX1, y-srcY1, bitmap, srcX1, srcY1, srcX2, srcY2);
	mem_del(bitmap);
}


// Repeat a part of the back buffer in another place.

static void copy_back(int srcX1, int srcY1, int srcX2, int srcY2, int x, int y)
{
	char* bitmap = mem_add(2*sizeof(short) + (srcX2-srcX1+1)*(srcY2-srcY1+1));

	vga_back.read_bitmap(srcX1, srcY1, srcX2, srcY2, bitmap);
	vga_back.put_bitmap(x, y, bitmap);
	mem_del(bitmap);
}


// A button of the game menu, any of them.

void put_stone_button(int x, int y)
{
	put_piece(image_interface, "GAMEMENU", 90, 229, 259, 262, x, y);
}


// The same button without some of the lines of its middle, to be as high as a row of the list.

static void put_row(int x, int y)
{
	enum { TOP=ROW_HEIGHT/2, BOTTOM=ROW_HEIGHT-TOP };

	put_piece(image_interface, "GAMEMENU", 90, 229, 259, 229+TOP-1, x, y);
	put_piece(image_interface, "GAMEMENU", 90, 262-BOTTOM+1, 259, 262, x, y+TOP);
}


// The frame of a button that is pressed, cut in the same way.

static void put_row_frame(int x, int y)
{
	enum { TOP=ROW_HEIGHT/2, BOTTOM=ROW_HEIGHT-TOP };

	char* bitmap = image_interface.get_ptr("MENU-DWN");
	int width = *(short*) bitmap, height = *((short*) bitmap + 1);

	vga_back.put_bitmap_area_trans(x, y, bitmap, 0, 0, width-1, TOP-1);
	vga_back.put_bitmap_area_trans(x, y+ROW_HEIGHT-height, bitmap, 0, height-BOTTOM, width-1, height-1);
}


static void put_name(int x, int y, const char* name)
{
	label_text.put(x+4, y+4, x+STONE_BUTTON_WIDTH-9, y+28, name, LABEL_BUTTON);
}


// The globe of the map buttons, in the top bar. It is round.

static void put_globe(int x, int y)
{
	enum { SRC_X1=9, SRC_Y1=6 };

	char* bitmap = image_button.get_ptr("MAP-2A");
	int width = *(short*) bitmap;

	for( int row=0 ; row<GLOBE_SIZE ; row++ )
	{
		for( int col=0 ; col<GLOBE_SIZE ; col++ )
		{
			int dx = 2*col-GLOBE_SIZE+1, dy = 2*row-GLOBE_SIZE+1;

			if( dx*dx+dy*dy <= GLOBE_SIZE*GLOBE_SIZE )
				*vga_back.buf_ptr(x+col, y+row) = bitmap[2*sizeof(short) + (SRC_Y1+row)*width + SRC_X1+col];
		}
	}
}
