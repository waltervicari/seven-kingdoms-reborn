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

//Filename    : LanguageMenu.h
//Description : List to choose the language of the game

#ifndef __LANGUAGEMENU_H
#define __LANGUAGEMENU_H

class LanguageMenu
{
public:
	enum { LANGUAGE_COUNT=9 };

	// place of the button in the option menu, see disp_option(): the size of MENU-DWN
	enum { OPTION_BUTTON_X1=392, OPTION_BUTTON_Y1=32, OPTION_BUTTON_X2=563, OPTION_BUTTON_Y2=65 };

private:
	int	active_flag;
	int	refresh_flag;
	int	pressed_id;		// the language on which the mouse is being pressed, -1 = none
	int	is_button_lit;
	int	list_y1;		// top of the list

public:
	LanguageMenu();

	// The choice is kept in a file of its own in the configuration directory. Both
	// return 1 if done. load_choice() also sets the language, and ignores a file
	// that is not valid.
	int	load_choice();
	int	save_choice();

	// The languages of the list, "es" or "pt_BR", from 0 to LANGUAGE_COUNT-1.
	static const char* code(int i);

	// The list. It can be used while the game goes on: call disp() and detect() until
	// is_active() returns 0, and then repaint everything, because both screen buffers
	// are used. detect() returns 1 when the player has chosen a language, which is
	// already set but not saved.
	int	is_active()		{ return active_flag; }
	void	enter();
	void	close()			{ active_flag = 0; }
	void	disp(int needRepaint=0);
	int	detect();

	// The button of the main menu: call disp_button() after painting the menu, and
	// repaint it when detect_button() returns 1.
	void	disp_button(int isLit=0);
	int	detect_button();

	// Add the panel with the current language to the image of the option menu, which
	// has to be in the back buffer.
	void	disp_option();
};

extern LanguageMenu language_menu;

//--- also used by HandOverMenu ---//

class ImageRes;

// The plate of the main menu, in the back buffer: the one of the language is the number 0, and
// the others are above it. The place is returned in the last ones
void put_menu_plate(int plateId, int isLit, int *x1, int *y1, int *x2, int *y2);
void get_menu_plate(int plateId, int *x1, int *y1, int *x2, int *y2);

enum { STONE_BUTTON_WIDTH=170, STONE_BUTTON_HEIGHT=34 };

void put_stone_button(int x, int y);
void put_piece(ImageRes& imageRes, const char* imageName, int srcX1, int srcY1, int srcX2, int srcY2, int x, int y);		// a part of a large image, in the back buffer

#endif
