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

//Filename    : TextCheck.h
//Description : Test mode that finds texts that are cut or that run over something else

#ifndef __TEXTCHECK_H
#define __TEXTCHECK_H

#include <stdio.h>
#include <string>
#include <vector>

// Enabled with -testtexts (see CmdLine.cpp). It is off in the usual game, and then the
// only cost is to look at is_on.
//
// It remembers the pixels of every text and the borders of every panel that is drawn.
// Every time the file is found empty, it writes in it what is wrong with the ones that
// are still on the screen, and a last line that says how many were looked at. To ask
// again, empty the file.
//
// It only reads the screen: it must never call misc.random() nor change any object of
// the simulation.

class Font;

//------- Something transparent that was drawn over a text -------//

struct TextCover
{
	std::vector<unsigned char> color;	// of the text since then, empty = nothing was drawn over it
	int			id;			// see TextCheck::cover()
	int			is_panel;		// a panel, that hides it; if not, as the chosen row of a list, it is still to be read
	int			x1, y1, x2, y2;		// of the panel
};

//------- A text on the screen -------//

struct CheckedText
{
	enum { MAX_STACK=24 };

	const Font*		font;			// NULL for the ones of LabelText
	std::string		text;
	int			ask_x, ask_y;		// where it was asked to be
	int			x1, y1, x2, y2;		// pixels it takes
	int			room, needed;		// if it was cut: pixels it had and pixels it needed
	int			is_split;		// a word was split between two lines
	int			lost_line;		// a paragraph had more lines than the ones that fit
	int			paragraph;		// lines of the same paragraph have the same number, 0 = not a paragraph
	std::vector<int>	pos;			// of every pixel, y*VGA_WIDTH+x
	std::vector<unsigned char> color;
	TextCover		cover[2];		// on the back buffer and on the front one
	std::vector<int>	glyph_end;		// index in pos after each letter
	void*			stack[MAX_STACK];	// who drew it
	int			stack_count;
};

//------- A panel on the screen -------//

struct CheckedBox
{
	int			x1, y1, x2, y2;
	int			up_left, down_right;	// thickness of the borders
	std::vector<unsigned char> left, right, bottom;		// colors of the inner line of the borders
};

//------- A check box, or the square of the color of a nation -------//

struct CheckedMark
{
	int			x1, y1, x2, y2;
	std::vector<unsigned char> color;	// of every pixel
};

//------- Define class TextCheck -------//

class TextCheck
{
public:
	int		is_on;

private:
	FILE*		file;
	std::vector<CheckedText> text_array;		// from the oldest to the newest
	std::vector<CheckedBox>	 box_array;
	std::vector<CheckedMark> mark_array;
	std::vector<CheckedText> hidden_array;		// the ones of which not a single letter was drawn
	CheckedText	cur_text;
	std::vector<unsigned char> area_buf;		// what there was before a label
	int		area_x1, area_y1, area_x2, area_y2;
	int		last_paragraph;
	int		can_scroll;		// see set_scroll()
	int		is_writing;		// between begin_text() and end_text()
	int		last_cover_id;		// since the last box
	int		cover_x1, cover_y1, cover_x2, cover_y2;

public:
	TextCheck();
	~TextCheck();

	void		init(const char* fileName);

	// A line of text of class Font on the active buffer: call add_glyph() for each letter drawn.
	void		begin_text(const Font* font, const char* text, int x, int y, int paragraph=0);
	void		add_glyph(int x, int y, const char* bitmapPtr);
	void		end_text(int x2=0, int cutWidth=0);

	// Around the lines of a paragraph.
	int		begin_paragraph()		{ return ++last_paragraph; }
	void		end_paragraph(const Font* font, const char* text, int x, int y, int isSplit, int isLost);

	// Before drawing a paragraph that has a scroll bar: whether there is still something below that
	// the bar can reach. If there is, the lines that don't fit are not lost.
	void		set_scroll(int canScroll)	{ can_scroll = canScroll; }

	// A label: everything that changes inside the rectangle belongs to it.
	void		begin_label(const char* text, int x1, int y1, int x2, int y2);
	void		end_label(int isCut);

	// A label that was cut on a bitmap in memory: where it goes is not known.
	void		add_cut_label(const char* text);

	// An area is going to be drawn again with the color that the table has for each one: what is written
	// there will still be seen. If the panel of the next add_box() is drawn that way, it is behind the panel.
	void		cover(int isFront, int x1, int y1, int x2, int y2, const unsigned char* colorTable);

	// An area is going to be copied from the back buffer to the front one.
	void		copy_to_front(int x1, int y1, int x2, int y2);

	// A panel that has just been drawn.
	void		add_box(int isFront, int x1, int y1, int x2, int y2, int upLeft, int downRight);

	// A check box or something like it that has just been drawn: no text can be over it or touch it.
	// The colors of nations that are part of a text (@COL) don't count.
	void		add_mark(int isFront, int x1, int y1, int x2, int y2);

	// Called by Vga::flip().
	void		check();

	// Write what is wrong now, without waiting to be asked, and in the end the last line.
	// They return and take how many texts and panels were looked at.
	int		report(int* panelCount=NULL);
	void		end_report(int textCount, int panelCount);

	// For the test of the test: see LabelTest.cpp.
	void		draw_samples();

private:
	void		store(CheckedText& checkedText);
	void		write(const char* kind, const CheckedText& checkedText, const CheckedText* other, const CheckedBox* box);
};

extern TextCheck text_check;

#endif
