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

//Filename    : TextFit.h
//Description : Place translated texts according to what they measure

#ifndef __TEXTFIT_H
#define __TEXTFIT_H

#include <initializer_list>
#include <stddef.h>

class Font;

// The coordinates of the original are for the English texts. These functions start from
// them and move things only as much as the longer texts of a language need: what fits as
// it was stays where it was. All of them measure with font_san.

// The largest width of several texts, already translated.
int widest_text(std::initializer_list<const char*> textArray);

// The same for a table of texts that are not translated yet.
int widest_text(const char* const* textArray, int count);

// Where the value of a field starts (x2 of Font::field), so that the widest of the labels
// of a panel fits before it. It is x2 unless they need more, and never more than maxX2,
// that is what the value needs.
int field_x2(int x1, int x2, int maxX2, std::initializer_list<const char*> labelArray);

// Move the texts of a line that touch each other. x1Array is where each one starts, and
// they can't go beyond x2. If there is no room for all of them they stay where they were.
// They are in font_san if there is no other font.
void spread_texts(int count, int* x1Array, const char* const* textArray, int x2, Font* font=NULL);

// Where the title of a column starts: x1, where it is in the original, unless its middle would be
// more than maxOffset pixels away from the middle of what is under it. Then it is centered there.
int title_x1(int x1, int width, int centerX, int maxOffset);

// The totals at the foot of a report: writes them on a line, spread. x is the left of the
// table and x1Array is where each one is from there in the original.
void put_totals(int x, int y, std::initializer_list<int> x1Array, std::initializer_list<const char*> textArray);

// Two buttons side by side, from x1 to lastX2. In the original the first one ends at x2: moves
// it if one of the texts needs it. The other one starts 4 pixels after it.
int button_x2(int x1, int x2, int lastX2, const char* leftText, const char* rightText);

// The titles of the columns of a list in the info panel, x1Array is where they are in the original.
void put_panel_titles(int y, std::initializer_list<int> x1Array, std::initializer_list<const char*> textArray);

// The name of something that can be built, with its version (or NULL), in a button of
// a menu. If it doesn't fit before x2, the version goes on the line below. The one that is
// selected goes between arrows, or underlined if there is no room for them.
void put_build_name(int x1, int y1, int x2, const char* name, const char* version, int isSelected);

// Width of the same in one line.
int build_name_width(const char* name, const char* version);

// The name of a person in `width` pixels: "Thambarsk Thambarsksson" is "Thambarsk T." if
// it doesn't fit. The result can be in a static buffer.
const char* fit_name(const char* name, int width);

//------- Define class ReportTable -------//
//
// The columns of a report. Each time it is displayed:
//
//	table.init(2);						// lines of the titles
//	table.add(0, 185, Font::LEFT_JUSTIFY, _("Kingdom"), 0, nameWidth);
//	table.add(185, 275, Font::CENTER_JUSTIFY, _("Reputation"), 220, 30);
//	table.fit();
//	table.put_titles(x, y, -1);
//
// and, in each record, the contents of a column at their usual place plus table.shift(n).
//
class ReportTable
{
public:
	enum { MAX_COLUMN=8 };

	// the last pixels that the contents of the lists and the titles can take, from the left of the table
	enum { DATA_X2=530, TITLE_X2=548 };

private:
	struct Column
	{
		const char*	title;
		int		x1, x2;			// space of the title in the original
		int		justify;
		int		title_x1, title_x2;	// pixels it takes there, more than that space if it needs them
		int		is_tight;		// 1 = it is written in the least width it can have, not in x1-x2
		int		is_inset;		// 1 = in the original the title starts before the contents, so that they are centered
		int		title_offset;		// how much the title was moved to be over the contents
		int		data_offset;		// how much the contents were moved to be under a long title
		int		data_x1, data_x2;	// pixels that the contents take
		int		shift;
	};

	Column		column_array[MAX_COLUMN];
	int		column_count;
	int		line_count;

public:
	void		init(int lineCount);

	// x1, x2, justify: where the title is in the original, from the left of the table
	// dataX, dataWidth: where the contents start and the largest width they can have
	void		add(int x1, int x2, int justify, const char* title, int dataX, int dataWidth);

	void		fit();

	void		put_titles(int x, int y, int lineSpace);
	int		shift(int columnId)	{ return column_array[columnId].shift+column_array[columnId].data_offset; }

	// width left for the contents of the first column: less than what was asked only if
	// there is no room for everything
	int		room()			{ return column_array[0].data_x2-column_array[0].data_x1+1; }

private:
	void		measure_title(Column* column, int isTight);
	int		fit_columns(int titleGap);
	int		min_distance(int columnId, int gap, int titleGap=0);
};

#endif
