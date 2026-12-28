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
//Description : Translated text inside a rectangle, in the style of the original artwork

#ifndef __LABELTEXT_H
#define __LABELTEXT_H

#include <stdint.h>
#include <SDL.h>

//------- Styles, one for each kind of lettering painted in the images -------//

enum
{
	LABEL_SWORD,		// sword menus: thin black capitals
	LABEL_SCROLL,		// report scrolls of the top bar: small and brown
	LABEL_GOLD,		// START, CANCEL...: golden capitals in relief on stone
	LABEL_MENU,		// MENU, in the top bar: the same with a harder relief
	LABEL_BUTTON,		// white stone buttons, tabs and headings: black
	LABEL_PROSE,		// text over a photo: black with a white glow
	LABEL_PROSE_WHITE,	// the same over a dark photo: white with a black glow
	LABEL_BRONZE,		// names over the pictures of the lairs: brown on black
	LABEL_BANNER,		// titles of the scenarios: upright and golden, with a soft shadow
	LABEL_BANNER_LIT,	// titles of the tutorials: the same in yellow
	LABEL_CREDIT,		// names in the credits: yellow with a black shadow
	LABEL_CREDIT_JOB,	// jobs and headings in the credits: the same in capitals
	LABEL_FANS,		// title of the last page of the credits: green gold in relief
	LABEL_HALL,		// title of the hall of fame: upright, thick and golden
	LABEL_TITLE,		// titles of the screens to start a game: old gold in relief, capitals close together
	LABEL_ENCY_GOLD,	// RETURN in the encyclopedia: as LABEL_GOLD, with the pale gold of its frame
	LABEL_INITIAL,		// one or two letters over an icon: golden with a dark outline
	LABEL_STYLE_COUNT,
};

//------- How to write a label -------//

enum
{
	LABEL_CENTER,
	LABEL_LEFT,
	LABEL_RIGHT,
};

enum
{
	LABEL_MIDDLE,
	LABEL_TOP,
	LABEL_BOTTOM,
};

enum { LABEL_LAST_COLOR=0xDF };		// the ones after it are replaced by the color of a nation, or transparent

struct LabelFormat
{
	int	style_id;
	int	max_line;		// up to how many lines the text can be split into
	double	size;			// size of the letter in pixels, 0 = the one of the style
	int	align;
	int	valign;
	double	tight;			// see LabelText::fit()
	int	is_balanced;		// 1 = lines of about the same width, instead of a last one with a single word
	double	next_indent;		// indent of the lines that continue a paragraph / size, 0 = as its first line
	int	first_color;		// colors of the palette that can be used
	int	last_color;

	LabelFormat(int styleId, int maxLine=1, double letterSize=0, int alignMode=LABEL_CENTER) :
		style_id(styleId), max_line(maxLine), size(letterSize), align(alignMode), valign(LABEL_MIDDLE), tight(0), is_balanced(0),
		next_indent(0), first_color(0), last_color(LABEL_LAST_COLOR) {}
};

//------- What was drawn -------//

struct LabelResult
{
	int	x1, y1, x2, y2;		// pixels taken by the text with its relief, x2 < x1 if there is none
	double	size;			// size of the letter used, in pixels
	double	narrow;			// how much it was narrowed, 1 = nothing
	int	line_count;
	int	is_cut;			// 1 if the text had to be cut and ends in "..."
	int	missing_count;		// characters that the font doesn't have, shown as "?"
	int	outside_count;		// pixels that fell out of the rectangle and were not drawn, always 0
};

//------- Define class LabelText -------//

struct LabelStyle;
struct LabelGlyph;
struct LabelKern;
struct LabelLine;
struct LabelLayout;

class LabelText
{
private:
	enum { MAX_BLEND_COLOR=16 };

	const char*	file_name;
	unsigned char*	file_buf;
	int		em, cap_height, x_height;
	int		glyph_count, kern_count;
	LabelGlyph*	glyph_array;
	LabelKern*	kern_array;

	// memory of the blended colors, valid while the palette is the same
	SDL_Color	blend_pal[256];
	short*		blend_table;
	int		blend_color_count;
	uint32_t	blend_color[MAX_BLEND_COLOR];
	int		blend_first, blend_last;	// range of colors they were chosen from
	short*		near_table;			// closest color for each RGB with 5 bits per channel

public:
	LabelText(const char* fileName);
	~LabelText();

	void	init();
	void	deinit();

	// Draw the text, already translated, inside x1,y1-x2,y2 of the active buffer (see
	// Vga::use_front). It never goes out of there: if there is little space the letters
	// become smaller, narrower and closer, and in the end the text is cut. The background
	// has to be painted again before drawing twice on the same place.
	//
	// The text can have several paragraphs, separated by line feeds. A paragraph that starts
	// with a tab is indented.
	//
	//	label_text.put(x1, y1, x2, y2, _("Cancel"), LABEL_GOLD);
	//
	LabelResult	put(int x1, int y1, int x2, int y2, const char* text, const LabelFormat& format);

	// The same on a bitmap in memory (width, height, pixels), for example one from
	// image_interface. It must not be compressed.
	LabelResult	put_bitmap(char* bitmapPtr, int x1, int y1, int x2, int y2, const char* text,
				const LabelFormat& format);

	// For several labels to have the same letter, call this for each one with its width
	// and height, and then put() all of them with the format it leaves.
	// Return: how many lines the text takes.
	int		fit(int width, int height, const char* text, LabelFormat* format);

private:
	LabelResult	draw(char* buf, int pitch, int bufWidth, int bufHeight,
				int x1, int y1, int x2, int y2, const char* text, const LabelFormat& format);
	double		find_layout(LabelLayout* layout, int width, int height, const LabelFormat& format);
	int		try_layout(LabelLayout* layout, int width, int height, const LabelFormat& format);
	void		measure_line(LabelLayout* layout, LabelLine* line, int to);
	void		add_glyph(int* mask, int width, int height, const LabelGlyph* glyph,
				double x, double baseY, const LabelLayout* layout, int* outsideCount);
	void		put_layers(char* buf, int pitch, int width, int height, const int* mask,
				const LabelStyle* style, double size, LabelResult* result);
	void		put_glow(char* buf, int pitch, int width, int height, const int* mask,
				const LabelStyle* style, double size, LabelResult* result);
	void		balance_lines(LabelLayout* layout, int width, int height, const LabelFormat& format);
	int		load_text(LabelLayout* layout, const char* text, int isUpper);
	const LabelGlyph* find_glyph(int code);
	int		find_kern(int first, int second);
	int		blend(int backColor, uint32_t color, int alpha);
	int		closest_color(int r, int g, int b);
};

extern LabelText label_text;

#endif
