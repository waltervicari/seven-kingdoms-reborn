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


//Filename    : SimFront.cpp
//Description : What the simulation asks for while a game is created, loaded or saved

#include <string.h>
#include <ALL.h>
#include <SimFront.h>

//----- Until somebody shows the game, nobody does anything -----//

static SimFront no_front;

SimFront* sim_front = &no_front;

SavedView saved_view;


//--------- Begin of function SavedView::init ---------//
//
void SavedView::init()
{
	memset( this, 0, sizeof(SavedView) );

	vibration = -1;		// the ground is not shaking
}
//---------- End of function SavedView::init ----------//
