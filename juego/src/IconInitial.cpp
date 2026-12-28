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

//Filename    : IconInitial.cpp
//Description : Initials written on small icons, in the language of the game
//
// The scrolls of power have the initial of a race, and the caravans and ships that pick
// up goods automatically, or nothing, an A or an N. These icons are drawn from several
// places, the map among them, so the letters are written once on the bitmaps that
// image_spict and image_icon have in memory, instead of each time they are drawn.

#include <ALL.h>
#include <OIMGRES.h>
#include <ORESX.h>
#include <string.h>
#include <LabelText.h>
#include <ArtLabel.h>
#include <IconInitial.h>
#include "gettext.h"

#define PICK_ICON_BACKGROUND	0x9C		// light grey, the report draws the icon without transparency
#define TRANSPARENT_COLOR	0xFF

//--------- Begin of static function clean_icon ---------//
//
// Take the bitmap from the file again, without the letters of another language.
//
static char* clean_icon(ImageRes& imageRes, const char* fileName, const char* iconName)
{
	ResourceIdx fileRes;
	fileRes.init(fileName, 0);

	char* bitmapPtr = imageRes.read(iconName);
	char* cleanPtr = fileRes.read(iconName);

	if( !bitmapPtr || !cleanPtr )
		return NULL;

	memcpy( bitmapPtr, cleanPtr, 2*sizeof(short) + ((short*)cleanPtr)[0] * ((short*)cleanPtr)[1] );
	return bitmapPtr;
}
//---------- End of static function clean_icon ----------//


//--------- Begin of function write_icon_initials ---------//
void write_icon_initials()
{
	// Two races can start with the same letter, that is why some have two.

	struct { const char* icon_name; const char* initial; } scroll_array[] =
	{
		// TRANSLATORS: Initial of the name of the race (Chinese, Persian...), over the icon of its scroll
		// of power. If two races start with the same letter, use two letters for both, as in My (Maya)
		// and Mg (Mughul).
		{ "SCROLL-C", pgettext("Scroll initial", "C") },
		{ "SCROLL-P", pgettext("Scroll initial", "P") },
		{ "SCROLL-J", pgettext("Scroll initial", "J") },
		{ "SCROLL-N", pgettext("Scroll initial", "N") },
		{ "SCROLL-V", pgettext("Scroll initial", "V") },
		{ "SCROLL-M", pgettext("Scroll initial", "My") },
		{ "SCROLL-G", pgettext("Scroll initial", "G") },
		{ "SCROLL-Z", pgettext("Scroll initial", "Z") },
		{ "SCROLL-E", pgettext("Scroll initial", "E") },
		{ "SCROLL-I", pgettext("Scroll initial", "Mg") },
	};

	unsigned i;

	for( i=0 ; i<sizeof(scroll_array)/sizeof(scroll_array[0]) ; i++ )
	{
		char* bitmapPtr = clean_icon(image_spict, DIR_RES"I_SPICT.RES", scroll_array[i].icon_name);

		if( !bitmapPtr )
			continue;

		LabelFormat format(LABEL_INITIAL, 1, 0, LABEL_RIGHT);
		format.valign = LABEL_TOP;
		put_art_label_bitmap( bitmapPtr, 4, 0, 31, 17, scroll_array[i].initial, format );
	}

	for( int isAutomatic=1 ; isAutomatic>=0 ; isAutomatic-- )
	{
		char* bitmapPtr = clean_icon(image_icon, DIR_RES"I_ICON.RES", isAutomatic ? "AUTOPICK" : "NOPICK");

		if( bitmapPtr )
			write_pick_initial(bitmapPtr, isAutomatic);
	}
}
//---------- End of function write_icon_initials ----------//


//--------- Begin of function write_pick_initial ---------//
//
// It only writes in memory: the 3D front uses it too, with its own copy of the icon.
//
// <char*> bitmapPtr   - the icon AUTOPICK or NOPICK, as it is in I_ICON.RES
// <int>   isAutomatic - 1 for AUTOPICK, 0 for NOPICK
//
void write_pick_initial(char* bitmapPtr, int isAutomatic)
{
	const char* initial;

	if( isAutomatic )
	{
		// TRANSLATORS: Initial of Automatic, a caravan or ship that picks up all the surplus goods of a stop.
		// It must be different from the one of Nothing.
		initial = pgettext("Pick up initial", "A");
	}
	else
	{
		// TRANSLATORS: Initial of Nothing, a caravan or ship that picks up nothing in a stop
		initial = pgettext("Pick up initial", "N");
	}

	int width = ((short*)bitmapPtr)[0], height = ((short*)bitmapPtr)[1];
	unsigned char* pixel = (unsigned char*) bitmapPtr + 2*sizeof(short);

	for( int j=0 ; j<width*height ; j++ )
	{
		if( pixel[j] == TRANSPARENT_COLOR )
			pixel[j] = PICK_ICON_BACKGROUND;
	}

	put_art_label_bitmap( bitmapPtr, 0, 0, width-1, height-1, initial, LabelFormat(LABEL_BUTTON, 1, 12.5) );
}
//---------- End of function write_pick_initial ----------//
