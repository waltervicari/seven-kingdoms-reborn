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

//Filename    : IconInitial.h
//Description : Initials written on small icons, in the language of the game

#ifndef __ICONINITIAL_H
#define __ICONINITIAL_H

// Write the initials of the current language on the icons kept in memory by
// image_spict and image_icon. The code that draws them doesn't change.
//
void write_icon_initials();
void write_pick_initial(char* bitmapPtr, int isAutomatic);

#endif
