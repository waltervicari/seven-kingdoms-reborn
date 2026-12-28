/*
 * Seven Kingdoms: Ancient Adversaries
 *
 * Copyright 2026 The 7k-moderno contributors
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
 *
 */

//Filename    : TextFit.cpp
//Description : Place translated texts according to what they measure

#include <TextFit.h>
#include <ALL.h>
#include <OFONT.h>
#include <OINFO.h>
#include <OVGA.h>
#include <stdio.h>
#include <string.h>
#include "gettext.h"

#define KEEP_GAP	7	// pixels between two texts for the original layout to be good as it is
#define BEST_GAP	10	// pixels to leave when they have to be moved, if there is room
#define WORST_GAP	3
#define WORST_TITLE_GAP	8	// two titles closer than this look like only one
#define MAX_TITLE_OFFSET 13	// from the middle of a title to the one of the contents: what "Villagers" has in the original


int widest_text(std::initializer_list<const char*> textArray)
{
	int width = 0;

	for( const char* text : textArray )
		width = MAX(width, font_san.text_width(text));
	return width;
}


int widest_text(const char* const* textArray, int count)
{
	int width = 0;

	for( int i=0 ; i<count ; i++ )
		width = MAX(width, font_san.text_width(_(textArray[i])));
	return width;
}


int field_x2(int x1, int x2, int maxX2, std::initializer_list<const char*> labelArray)
{
	// Font::field() writes the label 2 pixels after x1, and x2 is the border of the panel
	return MIN(MAX(x2, x1+2+widest_text(labelArray)+2), maxX2);
}


int button_x2(int x1, int x2, int lastX2, const char* leftText, const char* rightText)
{
	enum { BUTTON_MARGIN=8 };		// what Button::paint() leaves on the sides of the text

	x2 = MAX(x2, x1+font_san.text_width(leftText)+BUTTON_MARGIN);
	return MIN(x2, lastX2-font_san.text_width(rightText)-BUTTON_MARGIN-4);
}


int title_x1(int x1, int width, int centerX, int maxOffset)
{
	int offset = centerX-(x1+width/2);

	return abs(offset) > maxOffset ? x1+offset : x1;
}


// Move the starts as little as possible so that each one is at least distanceArray[i] pixels after the previous one. The
// first one doesn't move, and the last one can't be after maxLast.
//
// Return: how many pixels are missing, 0 if it was possible
//
static int spread(int count, int* xArray, const int* distanceArray, int maxLast)
{
	int i, first = xArray[0];

	for( i=1 ; i<count ; i++ )
		xArray[i] = MAX(xArray[i], xArray[i-1]+distanceArray[i]);

	xArray[count-1] = MIN(xArray[count-1], maxLast);
	for( i=count-2 ; i>=0 ; i-- )
		xArray[i] = MIN(xArray[i], xArray[i+1]-distanceArray[i+1]);

	if( xArray[0] >= first )
		return 0;

	// there is not enough room: the ones on the right are the ones that will touch
	int missing = first-xArray[0];
	xArray[0] = first;
	for( i=1 ; i<count ; i++ )
		xArray[i] = MAX(xArray[i], xArray[i-1]+distanceArray[i]);
	return missing;
}


void spread_texts(int count, int* x1Array, const char* const* textArray, int x2, Font* font)
{
	enum { MAX_TEXT=8 };
	int i, isGood=1, widthArray[MAX_TEXT];

	err_when( count > MAX_TEXT );

	for( i=0 ; i<count ; i++ )
	{
		widthArray[i] = (font ? font : &font_san)->text_width(textArray[i]);
		if( x1Array[i]+widthArray[i]+KEEP_GAP > (i<count-1 ? x1Array[i+1] : x2+KEEP_GAP) )
			isGood = 0;
	}

	for( int gap=BEST_GAP ; !isGood && gap>=WORST_GAP ; gap-- )
	{
		int xArray[MAX_TEXT], distanceArray[MAX_TEXT];

		for( i=0 ; i<count ; i++ )
		{
			xArray[i] = x1Array[i];
			distanceArray[i] = i ? widthArray[i-1]+gap : 0;
		}
		isGood = !spread(count, xArray, distanceArray, x2-widthArray[count-1]);
		if( isGood )
			memcpy(x1Array, xArray, sizeof(int)*count);
	}
}


static void put_row(int x, int y, int x2, std::initializer_list<int> x1Array, std::initializer_list<const char*> textArray)
{
	enum { MAX_TEXT=4 };
	int i=0, xArray[MAX_TEXT];

	err_when( x1Array.size() > MAX_TEXT || x1Array.size() != textArray.size() );

	for( int x1 : x1Array )
		xArray[i++] = x+x1;
	spread_texts(i, xArray, textArray.begin(), x2);

	int count = i;

	i = 0;
	for( const char* text : textArray )
	{
		font_san.put(xArray[i], y, text, 0, i<count-1 ? xArray[i+1]-2 : x2);		// cut only if there was no room for all
		i++;
	}
}


void put_totals(int x, int y, std::initializer_list<int> x1Array, std::initializer_list<const char*> textArray)
{
	put_row(x, y, x+ReportTable::TITLE_X2, x1Array, textArray);
}


void put_panel_titles(int y, std::initializer_list<int> x1Array, std::initializer_list<const char*> textArray)
{
	put_row(INFO_X1, y, INFO_X2-2, x1Array, textArray);
}


int build_name_width(const char* name, const char* version)
{
	return font_bible.text_width(name) + (version ? font_bible.text_width(" ")+font_bible.text_width(version) : 0);
}


void put_build_name(int x1, int y1, int x2, const char* name, const char* version, int isSelected)
{
	char str[100];
	int width = build_name_width(name, version);

	snprintf(str, sizeof(str), "%s%s%s%s%s", isSelected ? ">" : "", name, version ? " " : "", version ? version : "",
		isSelected ? "<" : "");

	if( x1+font_bible.text_width(str)-1 <= x2 )
	{
		font_bible.put(x1, y1, str);
		return;
	}

	//--- the version goes on the line below, or there is no room only for the arrows ---//

	if( version && x1+width-1 > x2 )
	{
		snprintf(str, sizeof(str), isSelected ? ">%s<" : "%s", version);
		font_bible.put(x1, y1-9, name);
		font_bible.put(x1, y1+9, str);
		return;
	}

	snprintf(str, sizeof(str), "%s%s%s", name, version ? " " : "", version ? version : "");
	font_bible.put(x1, y1, str);

	if( isSelected )
		Vga::active_buf->bar(x1, y1+font_bible.height()+3, x1+width-1, y1+font_bible.height()+4, V_BLACK);
}


const char* fit_name(const char* name, int width)
{
	static char str[100];
	const char* p = strrchr(name, ' ');

	if( font_san.text_width(name) <= width || !p )
		return name;

	//--- "Theophylaktos III": the number is not a name ---//

	const char* number = "";

	if( strspn(p+1, "IVX") == strlen(p+1) )
	{
		number = p;
		do
			p--;
		while( p > name && *p != ' ' );

		if( p == name )
			return name;
	}

	//--- the names of the game are in ASCII, but the one of the player can be in UTF-8 ---//

	int len = 1;
	while( (p[1+len] & 0xC0) == 0x80 )
		len++;

	snprintf(str, sizeof(str), "%.*s.%s", (int) (p-name)+1+len, name, number);
	return str;
}

//------- Begin of class ReportTable -------//

void ReportTable::init(int lineCount)
{
	column_count = 0;
	line_count = lineCount;
}


void ReportTable::add(int x1, int x2, int justify, const char* title, int dataX, int dataWidth)
{
	err_when( column_count >= MAX_COLUMN );

	Column* column = column_array+column_count++;

	column->title = title;
	column->x1 = x1;
	column->x2 = x2;
	column->justify = justify;
	column->is_inset = column_count > 1 && justify == Font::LEFT_JUSTIFY && dataX > x1;
	column->data_offset = 0;
	column->data_x1 = dataX;
	column->data_x2 = dataX+dataWidth-1;
	column->shift = 0;
	measure_title(column, 0);
}


// The width of the widest line of a title that put_paragraph() splits to fit in maxWidth.
static int split_width(const char* title, int maxWidth)
{
	char str[100];
	int width=0, lineWidth=0;
	const char* line = title;		// where the current line starts

	for( const char* p=title ; ; p++ )
	{
		if( *p && *p != ' ' )
			continue;

		snprintf(str, sizeof(str), "%.*s", (int) (p-line), line);
		int newWidth = font_san.text_width(str);

		if( newWidth > maxWidth && lineWidth > 0 )		// this word goes on the next line
		{
			while( p[-1] != ' ' )
				p--;
			line = p;
			lineWidth = 0;
			continue;
		}
		lineWidth = newWidth;
		width = MAX(width, lineWidth);
		if( !*p )
			return width;
	}
}


// Set the pixels that a title takes: in one line if it fits in the space of the original, or in two.
//
// <int> isTight = 1 - in two lines anyway, to take as few pixels as possible
//
void ReportTable::measure_title(Column* column, int isTight)
{
	int boxWidth = column->x2-column->x1;
	int width = font_san.text_width(column->title);

	column->is_tight = 0;
	if( line_count > 1 && (isTight || width > boxWidth) )
	{
		//--- split it at the space that makes the widest line narrower ---//

		int bestWidth = width;
		char str[100];

		for( const char* p=strchr(column->title, ' ') ; p ; p=strchr(p+1, ' ') )
		{
			snprintf(str, sizeof(str), "%.*s", (int) (p-column->title), column->title);
			bestWidth = MIN(bestWidth, MAX(font_san.text_width(str), font_san.text_width(p+1)));
		}
		column->is_tight = isTight || bestWidth > boxWidth;
		width = column->is_tight ? bestWidth : split_width(column->title, boxWidth);
	}

	switch( column->justify )
	{
		case Font::CENTER_JUSTIFY:
			column->title_x1 = column->x1+(boxWidth-width)/2;
			break;

		case Font::RIGHT_JUSTIFY:
			column->title_x1 = column->x2-width;
			break;

		default:
			column->title_x1 = column->x1;
	}

	//--- keep the title over the contents: a short one moves, and the contents move under a long one ---//

	column->data_x1 -= column->data_offset;
	column->data_x2 -= column->data_offset;
	column->title_offset = column->data_offset = 0;

	if( column->is_inset )
	{
		int centerX = (column->data_x1+column->data_x2+1)/2;
		int offset = title_x1(column->title_x1, width, centerX, MAX_TITLE_OFFSET)-column->title_x1;

		if( offset > 0 )
			column->title_offset = offset;
		else
			column->data_offset = -offset;
	}
	column->title_x1 += column->title_offset;
	column->data_x1 += column->data_offset;
	column->data_x2 += column->data_offset;
	column->title_x2 = column->title_x1+width-1;
}


// How far the shift of a column has to be from the one of the column before it.
int ReportTable::min_distance(int columnId, int gap, int titleGap)
{
	const Column* left = column_array+columnId-1;
	const Column* right = left+1;

	return MAX(left->title_x2+1+MAX(gap, titleGap)-right->title_x1, left->data_x2+1+gap-right->data_x1);
}


// If there is not enough room for everything, it is taken from the contents of the first column. See room().
void ReportTable::fit()
{
	int nameX2 = column_array[0].data_x2;

	if( fit_columns(WORST_TITLE_GAP) )
		return;

	column_array[0].data_x2 = nameX2;
	fit_columns(0);
}


// <int> titleGap = pixels that there has to be between two titles, whatever is between the contents
//
// Return: whether there is room for everything
//
int ReportTable::fit_columns(int titleGap)
{
	int i, isGood=1, missing=0;
	Column* last = column_array+column_count-1;

	for( i=0 ; i<column_count ; i++ )
	{
		measure_title(column_array+i, 0);
		column_array[i].shift = 0;
	}

	for( i=1 ; i<column_count ; i++ )
	{
		if( min_distance(i, KEEP_GAP) > 0 )
			isGood = 0;
	}
	if( last->data_x2 > DATA_X2 || last->title_x2 > TITLE_X2 )
		isGood = 0;

	for( int isTight=0 ; !isGood && isTight<=1 ; isTight++ )
	{
		for( i=0 ; isTight && i<column_count ; i++ )
			measure_title(column_array+i, 1);

		for( int gap=BEST_GAP ; !isGood && gap>=(isTight ? WORST_GAP : KEEP_GAP) ; gap-- )
		{
			int shiftArray[MAX_COLUMN], distanceArray[MAX_COLUMN];

			for( i=0 ; i<column_count ; i++ )
			{
				shiftArray[i] = 0;
				distanceArray[i] = i ? min_distance(i, gap, titleGap) : 0;
			}
			missing = spread(column_count, shiftArray, distanceArray, MIN(DATA_X2-last->data_x2, TITLE_X2-last->title_x2));
			isGood = !missing;
			for( i=0 ; i<column_count ; i++ )
				column_array[i].shift = shiftArray[i];
		}
	}

	//--- the names have to be shortened anyway: take enough for the other columns not to be tight ---//

	Column* first = column_array;

	missing += (BEST_GAP-WORST_GAP)*(column_count-1);

	if( !isGood && first->data_x2-missing > first->data_x1+100 )
	{
		first->data_x2 -= missing;
		return fit_columns(titleGap);
	}
	return isGood;
}


void ReportTable::put_titles(int x, int y, int lineSpace)
{
	for( int i=0 ; i<column_count ; i++ )
	{
		const Column* column = column_array+i;
		int x1 = x+column->shift+column->title_offset+column->x1;
		int x2 = x1+column->x2-column->x1;

		if( line_count == 1 )
		{
			font_san.put(x1, y, column->title);
			continue;
		}

		if( column->is_tight )
		{
			x1 = x+column->shift+column->title_x1;
			x2 = x+column->shift+column->title_x2+1;
		}

		//--- the only line of a title goes at the middle ---//

		int dispLines=0, totalLines=0;

		font_san.count_line(x1, y, x2, y+29, column->title, 0, dispLines, totalLines);
		font_san.put_paragraph(x1, dispLines>1 ? y : y+7, x2, y+29, column->title, lineSpace, 1, 1, column->justify);
	}
}
