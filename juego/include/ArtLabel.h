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

//Filename    : ArtLabel.h
//Description : Place of the texts on the images that had them painted

#ifndef __ARTLABEL_H
#define __ARTLABEL_H

#include <stdio.h>
#include <LabelText.h>

struct ArtLabel
{
	const char*	image_name;
	short		x1, y1, x2, y2;		// free space in the image
	int		align;			// as in the original
};

enum { BANNER_COUNT=51 };

extern const ArtLabel banner_label_array[BANNER_COUNT];

// Name of a building on its button of the construction menu, which is at x,y.

const ArtLabel*	build_label_place(int firmId, int raceId);
const char*	build_label_name(int firmId);
void		put_build_label(int x, int y, int firmId, int raceId);

// Title, already translated, on the banner of a tutorial or a scenario, which is at x,y.
// imageName can have the extension of a file. Nothing is written on an unknown banner,
// a scenario made by a player has the title in its image.
// styleId is LABEL_BANNER or LABEL_BANNER_LIT.

void		put_banner_label(int x, int y, const char* imageName, const char* title, int styleId);

void		put_name_label(int x, int y);		// "Your Name:", on the image SCENARIO
void		put_hall_label();			// title of the hall of fame, on the image HALLFAME

// label_text.put() or put_bitmap(), and write it to the report of the automatic tests if there is one: one
// JSON per line. NULL to stop.

void		put_art_label(int x1, int y1, int x2, int y2, const char* text, const LabelFormat& format);
void		put_art_label_bitmap(char* bitmapPtr, int x1, int y1, int x2, int y2, const char* text, const LabelFormat& format);
void		art_label_report(FILE* reportFile, const char* languageName);

#endif
