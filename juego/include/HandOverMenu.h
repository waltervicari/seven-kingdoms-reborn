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

//Filename    : HandOverMenu.h
//Description : The buttons to go back to the 3D front, see HandOver.h

#ifndef __HANDOVERMENU_H
#define __HANDOVERMENU_H

// They are only there when the 3D front has started this program. All the detect functions
// return 1 when the player asks for it.
class HandOverMenu
{
public:
	HandOverMenu()		{ is_plate_lit = 0; }

	int	is_enabled();		// not in a multiplayer game

	//--- in the main menu, above the one of the language ---//

	void	disp_plate(int isLit=0);
	int	detect_plate();

	//--- under the menu of the game. disp_button() draws on the buffer that is being used ---//

	void	disp_button();
	int	detect_button();

	void	disp_not_saved();	// the game could not be saved to go back, and it goes on here

private:
	int	is_plate_lit;
};

extern HandOverMenu hand_over_menu;

#endif
