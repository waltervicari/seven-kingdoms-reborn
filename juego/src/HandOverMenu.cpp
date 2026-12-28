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

//Filename    : HandOverMenu.cpp
//Description : The buttons to go back to the 3D front, see HandOver.h

#include <ALL.h>
#include <HandOver.h>
#include <HandOverMenu.h>
#include <KEY.h>
#include <LabelText.h>
#include <LanguageMenu.h>
#include <OBOX.h>
#include <OIMGRES.h>
#include <OINGMENU.h>
#include <OMOUSE.h>
#include <OOPTMENU.h>
#include <OREMOTE.h>
#include <OSTR.h>
#include <OSYS.h>
#include <OVGA.h>
#include <OWORLDMT.h>
#include <vga_util.h>
#include "gettext.h"

enum { PANEL_WIDTH=194, PANEL_HEIGHT=52,
       PANEL_X1=ZOOM_X1+(ZOOM_X2-ZOOM_X1+1-PANEL_WIDTH)/2,
       PANEL_Y1=536,
       PANEL_X2=PANEL_X1+PANEL_WIDTH-1,
       PANEL_Y2=PANEL_Y1+PANEL_HEIGHT-1 };

enum { BUTTON_X1=PANEL_X1+(PANEL_WIDTH-STONE_BUTTON_WIDTH)/2,
       BUTTON_Y1=PANEL_Y1+(PANEL_HEIGHT-STONE_BUTTON_HEIGHT)/2,
       BUTTON_X2=BUTTON_X1+STONE_BUTTON_WIDTH-1,
       BUTTON_Y2=BUTTON_Y1+STONE_BUTTON_HEIGHT-1 };

HandOverMenu hand_over_menu;


int HandOverMenu::is_enabled()
{
	return hand_over.active_flag && !remote.is_enable();
}


void HandOverMenu::disp_plate(int isLit)
{
	if( !is_enabled() )
		return;

	char useBackBuf = vga.use_back_buf;
	int x1, y1, x2, y2;

	vga.use_back();
	put_menu_plate(1, isLit, &x1, &y1, &x2, &y2);
	label_text.put(x1+8, y1+4, x2-8, y2-4, _("Modern View"), LabelFormat(LABEL_GOLD, 2, 16));
	if( !useBackBuf )
		vga.use_front();

	vga_util.blt_buf(x1, y1, x2, y2, 0);
	is_plate_lit = isLit;
}


int HandOverMenu::detect_plate()
{
	if( !is_enabled() )
		return 0;

	int x1, y1, x2, y2;
	get_menu_plate(1, &x1, &y1, &x2, &y2);

	int isLit = mouse.in_area(x1, y1, x2, y2);
	if( isLit != is_plate_lit )
		disp_plate(isLit);

	return mouse.single_click(x1, y1, x2, y2) || mouse.key_code == KEY_F12;
}


void HandOverMenu::disp_button()
{
	if( !is_enabled() )
		return;

	char useBackBuf = vga.use_back_buf;

	vga.use_back();
	put_piece(image_interface, "MAINSCR", 584, 300, 584+PANEL_WIDTH-1, 300+PANEL_HEIGHT-1, PANEL_X1, PANEL_Y1);
	vga_util.d3_panel2_up(PANEL_X1, PANEL_Y1, PANEL_X2, PANEL_Y2, 0, 1);		// 1-border only
	put_stone_button(BUTTON_X1, BUTTON_Y1);

	String str;
	str  = _("Modern View");
	str += " (F12)";
	label_text.put(BUTTON_X1+4, BUTTON_Y1+4, BUTTON_X2-5, BUTTON_Y2-5, str, LabelFormat(LABEL_BUTTON));

	if( !useBackBuf )
	{
		vga.use_front();
		vga_util.blt_buf(PANEL_X1, PANEL_Y1, PANEL_X2, PANEL_Y2, 0);
	}
}


int HandOverMenu::detect_button()
{
	return is_enabled() && (mouse.single_click(BUTTON_X1, BUTTON_Y1, BUTTON_X2, BUTTON_Y2) || mouse.key_code == KEY_F12);
}


void HandOverMenu::disp_not_saved()
{
	if( option_menu.is_active() )
		option_menu.abort();
	if( in_game_menu.is_active() )
		in_game_menu.abort();

	sys.need_redraw_flag = 1;
	sys.disp_frame();

	// it waits for the player: if it goes away without being read, the button seems to do nothing

	box.msg( _("The game could not be saved, so it goes on here. There may be no space left on the disk. Free some space and try again."), 0 );
	sys.need_redraw_flag = 1;
}
