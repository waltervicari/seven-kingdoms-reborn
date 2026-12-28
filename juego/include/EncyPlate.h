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

//Filename    : LabelText.h
//Filename    : EncyPlate.h
//Description : Draw the texts of the encyclopedia over its pictures

#ifndef __ENCYPLATE_H
#define __ENCYPLATE_H

#include <stdio.h>

// The plates and the frame have no text painted: it is drawn here, from the messages of
// OENCYTXT, on the active buffer (see Vga::use_front) and with the palette of the plate,
// that has to be the active one.
//
// The classes are ENCY_???. In ENCY_FRYHTANS, the buttons after the last Fryhtan are the
// plates of the lairs, as in Game::view_encyclopedia().

enum { ENCY_PLATE_X=174, ENCY_PLATE_Y=12 };		// where the plates are drawn

void ency_draw_plate(int classId, int buttonId);
void ency_draw_frame();						// the classes and RETURN
void ency_draw_list(int classId, int firstButton);	// the plates of a class, firstButton is the one at the top

// For the automatic tests: write what is drawn from now on, one JSON per line. NULL to stop.

void ency_report(FILE* reportFile, const char* languageName);

#endif
