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

//Filename    : LabelText.cpp
//Description : Translated text inside a rectangle, in the style of the original artwork
//
// The labels painted in the images are being replaced by text. The bitmap fonts of
// class Font have only two sizes and look different from the artwork, so this module
// has its own letters: FNT_LABEL.RES, made by herramientas/letras.py. Every letter is
// there once, 128 pixels big and by Unicode value; here it is reduced to the size
// needed and blended with the background using the closest colors of the palette.
// The upright letters of some titles are in FNT_LABU.RES, with the same format.

#include <LabelText.h>
#include <ALL.h>
#include <OFILE.h>
#include <OMOUSE.h>
#include <OVGA.h>
#include <SimFront.h>
#include <TextCheck.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

#define MAX_LABEL_LEN		1200
#define MAX_LABEL_LINE		24
#define MAX_LAYER		7
#define ALPHA_LEVEL		32		// steps between the background and the color of the text
#define FULL_COVER		1024		// value in the mask of a pixel fully covered by a letter
#define TIGHT_STEP		40		// steps from the usual letter to the tightest one
#define NARROW_STEP		0.02
#define TRANSPARENT_COLOR	0xFF		// in the icons
#define ICON_GAIN		1.8
#define TRACKING_STEP		4
#define MAX_BASE_SHIFT		1		// pixels that an accent or a tail can move the text
#define GLOW_COAT		4		// times that the glow is painted, as in the original plates
#define DITHER			0.75		// how much of the error of a color goes to its neighbours

//------- Define struct LabelGlyph -------//

struct LabelGlyph
{
	int			code;
	double			advance;	// in pixels of the big letter, like everything here
	int			left, top;	// from the origin to the left and to the top of the bitmap
	int			width, height;
	const unsigned char*	bits;
};

struct LabelKern
{
	uint32_t	pair;
	double		value;
};

//------- Define struct LabelStyle -------//

enum
{
	LAYER_PLAIN,		// the letter, or its shadow if it is displaced
	LAYER_LIT,		// only the edges that face up and left
	LAYER_SHADE,		// only the edges that face down and right
	LAYER_GLOW,		// the letter blurred, dx is the width of the blur in tenths of a pixel
};

struct LabelLayer
{
	char		mode;
	char		dx, dy;
	uint32_t	color;		// 0xRRGGBB
	double		opacity;
	double		min_size;	// not used with smaller letters, it would only make them dirty
};

struct LabelStyle
{
	double		size;		// size of the letter if there is space enough, in pixels
	double		min_size;	// when there is not
	double		narrow;		// width of the letters, 1 = as designed
	double		min_narrow;
	double		tracking;	// extra space between letters / size
	double		bold;		// extra thickness of the strokes / size
	int		margin;		// pixels left free on both sides if there is space enough
	int		raise;		// pixels to move the text up from the center
	double		line_height;	// distance between lines / size
	char		is_upper;
	int		layer_count;
	LabelLayer	layer[MAX_LAYER];
	char		is_upright;	// its letters are the ones of upright_text
	char		is_over_icon;	// the background can have transparent pixels: they are not blended, only replaced.
					// The strokes are thinner than a pixel at this size: they are made stronger
};

// The colors were taken from the original images.

static const LabelStyle style_array[LABEL_STYLE_COUNT] =
{
	// LABEL_SWORD, as in SWRD-1
	{ 24, 13, 0.82, 0.66, 0.06, 0.015, 4, 0, 1.0, 1, 1,
		{{ LAYER_PLAIN, 0, 0, 0x101018, 1.0, 0 }} },

	// LABEL_SCROLL, as in SCROLL-B
	{ 12.5, 10, 0.80, 0.66, 0.0, 0.04, 1, 2, 1.0, 0, 1,
		{{ LAYER_PLAIN, 0, 0, 0x50300F, 1.0, 0 }} },

	// LABEL_GOLD, as in START-U
	{ 24, 14, 0.98, 0.72, 0.18, 0.03, 4, 0, 1.0, 1, 5,
		{{ LAYER_PLAIN, 2, 2, 0x2F2F23, 0.55, 17 },
		 { LAYER_PLAIN, 1, 1, 0x2F2F23, 0.95, 0 },
		 { LAYER_PLAIN, 0, 0, 0xF8E63C, 1.0, 0 },
		 { LAYER_SHADE, 0, 0, 0xC89C10, 1.0, 17 },
		 { LAYER_LIT,   0, 0, 0xFFFF4F, 1.0, 17 }} },

	// LABEL_MENU, as in MENU-U
	{ 20.5, 12, 0.90, 0.72, 0.01, 0.04, 1, 0, 1.0, 1, 4,
		{{ LAYER_PLAIN, 2, 2, 0x000000, 0.60, 16 },
		 { LAYER_PLAIN, 1, 1, 0x000000, 1.0, 0 },
		 { LAYER_PLAIN, 0, 0, 0xFFFF4F, 1.0, 0 },
		 { LAYER_SHADE, 0, 0, 0xE4CC28, 1.0, 16 }} },

	// LABEL_BUTTON, as in SAVE
	{ 18, 10, 0.90, 0.70, 0.0, 0.035, 3, 0, 1.0, 0, 1,
		{{ LAYER_PLAIN, 0, 0, 0x000000, 1.0, 0 }} },

	// LABEL_PROSE, as in ENCYC/UNIT/VIKING
	{ 19, 13, 0.94, 0.78, 0.0, 0.03, 0, 0, 1.17, 0, 2,
		{{ LAYER_GLOW, 22, 0, 0xFFFFFF, 1.0, 0 },
		 { LAYER_PLAIN, 0, 0, 0x000000, 1.0, 0 }} },

	// LABEL_PROSE_WHITE, as in ENCYC/UNIT/NORMAN
	{ 19, 13, 0.94, 0.78, 0.0, 0.03, 0, 0, 1.17, 0, 2,
		{{ LAYER_GLOW, 22, 0, 0x000000, 1.0, 0 },
		 { LAYER_PLAIN, 0, 0, 0xFFFFFF, 1.0, 0 }} },

	// LABEL_BRONZE, as in ENCYC/MONSTER/STRUCT_1
	{ 23, 14, 0.94, 0.78, 0.0, 0.065, 0, 0, 1.0, 0, 1,
		{{ LAYER_PLAIN, 0, 0, 0x906A30, 1.0, 0 }} },

	// LABEL_BANNER, as in SCENARIO/DESBOW
	{ 45, 20, 0.84, 0.70, 0.01, 0.022, 2, 0, 0.84, 0, 5,
		{{ LAYER_PLAIN, 4, 4, 0x101010, 0.30, 24 },
		 { LAYER_PLAIN, 3, 3, 0x101010, 0.45, 0 },
		 { LAYER_PLAIN, 2, 2, 0x101010, 0.60, 0 },
		 { LAYER_PLAIN, 1, 1, 0x101010, 0.60, 0 },
		 { LAYER_PLAIN, 0, 0, 0xE4CC28, 1.0, 0 }}, 1 },

	// LABEL_BANNER_LIT, as in TUT_PICT/3RESEARC
	{ 45, 20, 0.84, 0.70, 0.01, 0.022, 2, 0, 0.84, 0, 5,
		{{ LAYER_PLAIN, 4, 4, 0x101010, 0.30, 24 },
		 { LAYER_PLAIN, 3, 3, 0x101010, 0.45, 0 },
		 { LAYER_PLAIN, 2, 2, 0x101010, 0.60, 0 },
		 { LAYER_PLAIN, 1, 1, 0x101010, 0.60, 0 },
		 { LAYER_PLAIN, 0, 0, 0xFEFE00, 1.0, 0 }}, 1 },

	// LABEL_CREDIT, as in CREDITS1
	{ 18, 12, 0.84, 0.70, 0.0, 0.03, 2, 0, 1.0, 0, 3,
		{{ LAYER_PLAIN, 2, 2, 0x000000, 0.50, 0 },
		 { LAYER_PLAIN, 1, 1, 0x000000, 0.95, 0 },
		 { LAYER_PLAIN, 0, 0, 0xFCE400, 1.0, 0 }} },

	// LABEL_CREDIT_JOB, the same in capitals
	{ 18, 12, 0.84, 0.70, 0.0, 0.02, 2, 0, 1.0, 1, 3,
		{{ LAYER_PLAIN, 2, 2, 0x000000, 0.50, 0 },
		 { LAYER_PLAIN, 1, 1, 0x000000, 0.95, 0 },
		 { LAYER_PLAIN, 0, 0, 0xFCE400, 1.0, 0 }} },

	// LABEL_FANS, as in CREDITS6
	{ 64, 30, 0.82, 0.70, 0.02, 0.01, 2, 0, 1.0, 0, 3,
		{{ LAYER_PLAIN, 0, 0, 0xA6AF06, 1.0, 0 },
		 { LAYER_LIT,   0, 0, 0x747C10, 1.0, 0 },
		 { LAYER_SHADE, 0, 0, 0xF2FA00, 1.0, 0 }} },

	// LABEL_HALL, as in HALLFAME
	{ 58, 30, 0.95, 0.76, 0.02, 0.065, 2, 0, 1.0, 1, 5,
		{{ LAYER_PLAIN, 3, 3, 0x101828, 0.40, 0 },
		 { LAYER_PLAIN, 2, 2, 0x101828, 0.70, 0 },
		 { LAYER_PLAIN, 0, 0, 0xE0AE20, 1.0, 0 },
		 { LAYER_SHADE, 0, 0, 0xB87810, 1.0, 0 },
		 { LAYER_LIT,   0, 0, 0xFFF8DC, 1.0, 0 }}, 1 },

	// LABEL_TITLE, as in TOP-NSPG
	{ 25, 14, 0.90, 0.72, 0.01, 0.055, 1, 0, 1.0, 1, 5,
		{{ LAYER_PLAIN, 2, 2, 0x101010, 0.60, 16 },
		 { LAYER_PLAIN, 1, 1, 0x101010, 1.0, 0 },
		 { LAYER_PLAIN, 0, 0, 0xB08C1C, 1.0, 0 },
		 { LAYER_SHADE, 0, 0, 0x6B5208, 1.0, 0 },
		 { LAYER_LIT,   0, 0, 0xE4CC28, 1.0, 16 }} },

	// LABEL_ENCY_GOLD, as in I_ENCYC
	{ 24, 14, 0.98, 0.72, 0.18, 0.045, 4, 0, 1.0, 1, 3,
		{{ LAYER_PLAIN, 2, 2, 0x292118, 0.55, 17 },
		 { LAYER_PLAIN, 1, 1, 0x292118, 1.0, 0 },
		 { LAYER_PLAIN, 0, 0, 0xDECE6B, 1.0, 0 }} },

	// LABEL_INITIAL, as in SCROLL-C
	{ 18.3, 14, 0.98, 0.70, 0.02, 0.03, 0, 0, 1.0, 0, 6,
		{{ LAYER_PLAIN, -1,  0, 0x502B2B, 1.0, 0 },
		 { LAYER_PLAIN,  1,  0, 0x502B2B, 1.0, 0 },
		 { LAYER_PLAIN,  0, -1, 0x502B2B, 1.0, 0 },
		 { LAYER_PLAIN,  0,  1, 0x502B2B, 1.0, 0 },
		 { LAYER_PLAIN,  0,  0, 0xF3BA55, 1.0, 0 },
		 { LAYER_LIT,    0,  0, 0xFFFF4F, 1.0, 0 }}, 1, 1 },
};

//------- Define struct LabelLayout -------//

struct LabelLine
{
	int	from, to;	// characters, the last one is not included
	double	x1, x2;		// from the origin of the line to the borders of the ink, in screen pixels
	double	indent;		// in screen pixels
	double	pen_x;		// where the next letter would go
};

struct LabelLayout
{
	int			len;
	const LabelGlyph*	text[MAX_LABEL_LEN];
	int			missing_count;
	int			is_cut;

	double			size;
	double			narrow;
	double			tracking;	// in screen pixels
	double			bold;		// in pixels of the big letter
	double			scale_x, scale_y;

	int			line_count;
	LabelLine		line[MAX_LABEL_LINE];
	int			base_y;		// of the first line, from the top of the rectangle
	int			line_height;

	int			pad_x1, pad_y1, pad_x2, pad_y2;	// space taken by the relief around the letter
};

#define INDENT			1.1		// of the paragraphs that start with a tab / size of the letter

static const LabelGlyph tab_glyph = { '\t', 0, 0, 0, 0, 0, NULL };
static LabelGlyph hard_space = { 0xA0, 0, 0, 0, 0, 0, NULL };		// as wide as the other one, see init()

LabelText label_text(DIR_RES"FNT_LABEL.RES");
static LabelText upright_text(DIR_RES"FNT_LABU.RES");	// label_text calls it for the styles that need it

//------- Reading of little-endian values -------//

static int read_u16(const unsigned char* p)
{
	return p[0] | p[1]<<8;
}

static int read_i16(const unsigned char* p)
{
	return (int16_t) read_u16(p);
}

static int read_u32(const unsigned char* p)
{
	return read_u16(p) | read_u16(p+2)<<16;
}


LabelText::LabelText(const char* fileName)
{
	file_name = fileName;
	file_buf = NULL;
	glyph_array = NULL;
	kern_array = NULL;
	blend_table = NULL;
	near_table = NULL;
	glyph_count = kern_count = 0;
	blend_color_count = 0;
	blend_first = blend_last = 0;
}


LabelText::~LabelText()
{
	deinit();
}


//--------- Begin of function LabelText::init ---------//
//
// It is called by the first label drawn. It doesn't depend on the language.
//
void LabelText::init()
{
	enum { HEADER_SIZE=16, GLYPH_SIZE=16, KERN_SIZE=6 };

	deinit();

	File file;
	file.file_open(file_name);
	int size = file.file_size();
	file_buf = (unsigned char*) mem_add(size);
	file.file_read(file_buf, size);
	file.file_close();

	if( size < HEADER_SIZE || memcmp(file_buf, "7KLB", 4) || read_u16(file_buf+4) != 1 )
		err_now( "LabelText::init, the file of letters is not valid" );

	em          = read_u16(file_buf+6);
	cap_height  = read_u16(file_buf+8);
	x_height    = read_u16(file_buf+10);
	glyph_count = read_u16(file_buf+12);
	kern_count  = read_u16(file_buf+14);

	const unsigned char* p = file_buf + HEADER_SIZE;
	const unsigned char* bits = p + glyph_count*GLYPH_SIZE + kern_count*KERN_SIZE;

	glyph_array = (LabelGlyph*) mem_add(sizeof(LabelGlyph) * glyph_count);
	kern_array  = (LabelKern*) mem_add(sizeof(LabelKern) * (kern_count+1));

	int i;
	for( i=0 ; i<glyph_count ; i++, p+=GLYPH_SIZE )
	{
		LabelGlyph* glyph = glyph_array+i;

		glyph->code    = read_u16(p);
		glyph->advance = read_u16(p+2) / 16.0;
		glyph->left    = read_i16(p+4);
		glyph->top     = read_i16(p+6);
		glyph->width   = read_u16(p+8);
		glyph->height  = read_u16(p+10);
		glyph->bits    = bits + read_u32(p+12);
	}

	for( i=0 ; i<kern_count ; i++, p+=KERN_SIZE )
	{
		kern_array[i].pair  = (uint32_t) read_u16(p)<<16 | read_u16(p+2);
		kern_array[i].value = read_i16(p+4) / 16.0;
	}

	const LabelGlyph* space = find_glyph(' ');
	hard_space.advance = space ? space->advance : 0;

	blend_table = (short*) mem_add(sizeof(short) * MAX_BLEND_COLOR * (ALPHA_LEVEL+1) * 256);
	near_table = (short*) mem_add(sizeof(short) * 0x8000);
	blend_first = blend_last = -1;		// they are cleared before the first use
}
//---------- End of function LabelText::init ----------//


void LabelText::deinit()
{
	if( file_buf )
		mem_del(file_buf);
	if( glyph_array )
		mem_del(glyph_array);
	if( kern_array )
		mem_del(kern_array);
	if( blend_table )
		mem_del(blend_table);
	if( near_table )
		mem_del(near_table);

	file_buf = NULL;
	glyph_array = NULL;
	kern_array = NULL;
	blend_table = NULL;
	near_table = NULL;
}


// Both arrays are sorted in the file.

const LabelGlyph* LabelText::find_glyph(int code)
{
	int low=0, high=glyph_count-1;

	while( low <= high )
	{
		int mid = (low+high)/2;

		if( glyph_array[mid].code == code )
			return glyph_array+mid;
		if( glyph_array[mid].code < code )
			low = mid+1;
		else
			high = mid-1;
	}
	return NULL;
}


int LabelText::find_kern(int first, int second)
{
	uint32_t pair = (uint32_t) first<<16 | second;
	int low=0, high=kern_count-1;

	while( low <= high )
	{
		int mid = (low+high)/2;

		if( kern_array[mid].pair == pair )
			return mid;
		if( kern_array[mid].pair < pair )
			low = mid+1;
		else
			high = mid-1;
	}
	return -1;
}


//--------- Begin of static function read_utf8 ---------//
//
// Read one character and advance. Return -1 if it is not valid UTF-8.
//
static int read_utf8(const unsigned char** textPtr)
{
	const unsigned char* p = *textPtr;
	int code, extra;

	if( p[0] < 0x80 )
	{
		code = p[0];
		extra = 0;
	}
	else if( p[0] >= 0xC2 && p[0] < 0xE0 )
	{
		code = p[0] & 0x1F;
		extra = 1;
	}
	else if( p[0] >= 0xE0 && p[0] < 0xF0 )
	{
		code = p[0] & 0x0F;
		extra = 2;
	}
	else if( p[0] >= 0xF0 && p[0] < 0xF5 )
	{
		code = p[0] & 0x07;
		extra = 3;
	}
	else
		return -1;

	for( int i=1 ; i<=extra ; i++ )
	{
		if( (p[i] & 0xC0) != 0x80 )
			return -1;
		code = code<<6 | (p[i] & 0x3F);
	}

	*textPtr = p+extra+1;
	return code;
}
//---------- End of static function read_utf8 ----------//


//--------- Begin of static function upper_case ---------//
//
// For the letters of FNT_LABEL.RES. towupper() depends on the locale of the system,
// and in "C" it only knows ASCII. The German sharp s is handled by the caller.
//
static int upper_case(int c)
{
	if( (c >= 'a' && c <= 'z') || (c >= 0xE0 && c <= 0xFE && c != 0xF7) )
		return c-0x20;
	if( c == 0xFF )
		return 0x178;
	if( c == 0x131 )
		return 'I';
	if( c == 0x17F )
		return 'S';
	if( (c >= 0x100 && c <= 0x137) || (c >= 0x14A && c <= 0x177) )
		return c & ~1;
	if( (c >= 0x139 && c <= 0x148) || (c >= 0x179 && c <= 0x17E) )
		return c & 1 ? c : c-1;
	if( c >= 0x430 && c <= 0x44F )
		return c-0x20;
	if( c >= 0x450 && c <= 0x45F )
		return c-0x50;
	if( c == 0x491 )
		return 0x490;
	return c;
}
//---------- End of static function upper_case ----------//


//--------- Begin of function LabelText::load_text ---------//
//
// Convert the text to a list of letters. A line feed is a NULL, and a tab at the
// start of a paragraph is tab_glyph.
//
// Translations are always UTF-8. What is not valid UTF-8 is taken as ISO-8859-1, like
// in LocaleRes::conv_str(): it is what the player types and some names of the game.
//
int LabelText::load_text(LabelLayout* layout, const char* text, int isUpper)
{
	const unsigned char* p;
	int isUtf8 = 1;

	for( p = (const unsigned char*) text ; *p && isUtf8 ; )
		isUtf8 = read_utf8(&p) >= 0;

	layout->len = 0;
	layout->missing_count = 0;

	for( p = (const unsigned char*) text ; *p && layout->len < MAX_LABEL_LEN-4 ; )
	{
		int code = isUtf8 ? read_utf8(&p) : *p++;

		if( code == '\n' )
		{
			layout->text[layout->len++] = NULL;
			continue;
		}
		if( code == '\t' && (layout->len == 0 || !layout->text[layout->len-1]) )
		{
			layout->text[layout->len++] = &tab_glyph;
			continue;
		}
		if( code == 0xA0 )		// a line is not broken here
		{
			layout->text[layout->len++] = &hard_space;
			continue;
		}
		if( code == '\t' )
			code = ' ';
		if( isUpper )
		{
			if( code == 0xDF )
			{
				layout->text[layout->len++] = find_glyph('S');
				code = 'S';
			}
			code = upper_case(code);
		}

		const LabelGlyph* glyph = find_glyph(code);

		if( !glyph )
		{
			glyph = find_glyph('?');
			layout->missing_count++;
		}
		layout->text[layout->len++] = glyph;
	}
	return layout->len;
}
//---------- End of function LabelText::load_text ----------//


//--------- Begin of function LabelText::measure_line ---------//
//
// Get where the ink of a line starts and ends, in screen pixels from its origin.
// Slanted letters go beyond their own width, so adding up the widths is not enough.
//
// line->from and line->to say what is already measured, and it goes on up to the letter
// "to": a line grows word by word, and starting again for each one would be slow.
//
void LabelText::measure_line(LabelLayout* layout, LabelLine* line, int to)
{
	if( line->to == line->from )
	{
		line->pen_x = 0;
		line->x1 = 1e9;
		line->x2 = -1e9;
	}

	for( int i=line->to ; i<to ; i++ )
	{
		const LabelGlyph* glyph = layout->text[i];

		if( i > line->from )
		{
			int k = find_kern(layout->text[i-1]->code, glyph->code);
			line->pen_x += layout->tracking + (k >= 0 ? kern_array[k].value * layout->scale_x : 0);
		}
		if( glyph->width )
		{
			line->x1 = MIN(line->x1, line->pen_x + glyph->left * layout->scale_x);
			line->x2 = MAX(line->x2, line->pen_x + (glyph->left + glyph->width + layout->bold) * layout->scale_x);
		}
		line->pen_x += glyph->advance * layout->scale_x;
	}

	line->to = to;
}
//---------- End of function LabelText::measure_line ----------//


//--------- Begin of function LabelText::try_layout ---------//
//
// Split the text in lines with the current size of the letter.
// Return 1 if it fits in width x height.
//
int LabelText::try_layout(LabelLayout* layout, int width, int height, const LabelFormat& format)
{
	const LabelStyle* style = style_array + format.style_id;
	int maxLine = MAX(1, MIN(format.max_line, MAX_LABEL_LINE));
	double freeWidth = width - layout->pad_x1 - layout->pad_x2;
	double indent=0;
	int i, pos=0;

	//------- one height for the letters in whole pixels, to get sharp edges -------//

	int refHeight = style->is_upper ? cap_height : x_height;
	double refPixel = MAX(1.0, floor(layout->size * refHeight / em + 0.5));

	layout->scale_y = refPixel / refHeight;
	layout->scale_x = layout->size / em * layout->narrow;
	layout->bold = style->bold * em;
	layout->line_height = (int) ceil(layout->size * style->line_height);
	layout->line_count = 0;

	//------- split -------//

	while( pos < layout->len )
	{
		if( pos == 0 || !layout->text[pos-1] )		// a new paragraph
		{
			indent = 0;
			if( layout->text[pos] == &tab_glyph )
			{
				indent = layout->size * INDENT;
				pos++;
			}
		}
		else if( format.next_indent > 0 )
			indent = layout->size * format.next_indent;

		while( pos < layout->len && layout->text[pos] && layout->text[pos]->code == ' ' )
			pos++;

		LabelLine best, line;
		best.to = -1;
		line.from = line.to = pos;
		line.indent = indent;

		for( i=pos ; i<=layout->len ; i++ )
		{
			if( i < layout->len && layout->text[i] && layout->text[i]->code != ' ' )
				continue;

			measure_line(layout, &line, i);

			if( line.x2 - line.x1 > freeWidth - indent )
				break;
			best = line;
			if( best.x1 > best.x2 )		// nothing to draw
				best.x1 = best.x2 = 0;

			if( i == layout->len || !layout->text[i] )
				break;
		}

		if( best.to < 0 || layout->line_count >= maxLine )		// a word is too long, or there are too many lines
			return 0;

		layout->line[layout->line_count++] = best;
		pos = best.to;

		while( pos < layout->len && layout->text[pos] && layout->text[pos]->code == ' ' )
			pos++;
		if( pos < layout->len && !layout->text[pos] )
			pos++;
	}

	//------- vertical position: capital letters are centered -------//

	int capPixel = (int) floor(cap_height * layout->scale_y + 0.5);
	int blockHeight = capPixel + (layout->line_count-1) * layout->line_height;

	switch( format.valign )
	{
	case LABEL_TOP:
		layout->base_y = capPixel;		// moved below if there is something higher
		break;
	case LABEL_BOTTOM:
		layout->base_y = height - blockHeight + capPixel;
		break;
	default:
		layout->base_y = (height - blockHeight + 1) / 2 + capPixel - style->raise;
	}

	//------- accents and tails must be inside too -------//

	double top=0, bottom=0;

	for( i=0 ; i<layout->line_count ; i++ )
	{
		for( int j=layout->line[i].from ; j<layout->line[i].to ; j++ )
		{
			const LabelGlyph* glyph = layout->text[j];

			if( !glyph->width )
				continue;
			// balance_lines() will move the words, so any of them may end in the first and in the last line

			int topLine = format.is_balanced ? 0 : i;
			int bottomLine = format.is_balanced ? layout->line_count-1 : i;

			top    = MIN(top,    topLine*layout->line_height - glyph->top * layout->scale_y);
			bottom = MAX(bottom, bottomLine*layout->line_height + (glyph->height - glyph->top) * layout->scale_y);
		}
	}

	int inkTop    = (int) floor(top + 0.001) - layout->pad_y1;
	int inkBottom = (int) ceil(bottom - 0.001) + layout->pad_y2;

	if( inkBottom - inkTop > height )
		return 0;

	int baseY = layout->base_y;

	if( layout->base_y + inkTop < 0 )
		layout->base_y = -inkTop;
	if( layout->base_y + inkBottom > height )
		layout->base_y = height - inkBottom;

	// The baseline of a button must match the ones beside it: rather than moving
	// it more than this, make the letter smaller.

	return layout->line_count > 1 || format.valign != LABEL_MIDDLE || abs(layout->base_y - baseY) <= MAX_BASE_SHIFT;
}
//---------- End of function LabelText::try_layout ----------//


//--------- Begin of function LabelText::balance_lines ---------//
//
// Find the narrowest width with the same number of lines, and split the text for it.
//
void LabelText::balance_lines(LabelLayout* layout, int width, int height, const LabelFormat& format)
{
	int lineCount = layout->line_count;
	int low=1, high=width;		// high is always enough

	while( low < high )
	{
		int mid = (low+high)/2;

		if( try_layout(layout, mid, height, format) && layout->line_count == lineCount )
			high = mid;
		else
			low = mid+1;
	}
	try_layout(layout, high, height, format);
}
//---------- End of function LabelText::balance_lines ----------//


//--------- Begin of function LabelText::find_layout ---------//
//
// Find how the text fits with the least loss. The size of the letter, the margin and
// how much the letters can be packed and narrowed all go together from the usual value
// of the style (0) to the last resort (1), so a text a bit longer is only a bit smaller.
// Return that number.
//
double LabelText::find_layout(LabelLayout* layout, int width, int height, const LabelFormat& format)
{
	const LabelStyle* style = style_array + format.style_id;
	double startSize = format.size > 0 ? format.size : style->size;
	double minSize = MIN(startSize, style->min_size);
	int padX1=0, padY1=0, padX2=0, padY2=0;
	int i;

	for( i=0 ; i<style->layer_count ; i++ )
	{
		if( style->layer[i].mode == LAYER_GLOW )		// beyond this it can't be seen
		{
			padX1 = padY1 = padX2 = padY2 = (int) ceil(style->layer[i].dx * 0.2);
			continue;
		}
		padX1 = MAX(padX1, -style->layer[i].dx);
		padY1 = MAX(padY1, -style->layer[i].dy);
		padX2 = MAX(padX2, style->layer[i].dx);
		padY2 = MAX(padY2, style->layer[i].dy);
	}
	layout->pad_y1 = padY1;
	layout->pad_y2 = padY2;
	layout->is_cut = 0;

	for( i=(int)(format.tight*TIGHT_STEP+0.5) ; i<=TIGHT_STEP ; i++ )
	{
		double tight = (double) i / TIGHT_STEP;
		double minNarrow = style->narrow + (style->min_narrow - style->narrow) * tight - 0.001;
		int minTracking = (int) (TRACKING_STEP * (1-tight) + 0.999);
		int margin = (int) (style->margin * (1-tight) + 0.5);

		layout->size = startSize + (minSize-startSize) * tight;
		layout->narrow = style->narrow;
		layout->pad_x1 = padX1 + margin;
		layout->pad_x2 = padX2 + margin;

		//------- use the space between letters first, and then their width -------//

		for( int step=TRACKING_STEP ; step>=minTracking ; step-- )
		{
			layout->tracking = style->tracking * layout->size * step / TRACKING_STEP;
			if( try_layout(layout, width, height, format) )
				return tight;
		}
		for( layout->narrow -= NARROW_STEP ; layout->narrow >= minNarrow ; layout->narrow -= NARROW_STEP )
		{
			if( try_layout(layout, width, height, format) )
				return tight;
		}
	}

	//------- not even so: cut letters from the end -------//

	const LabelGlyph* dot = find_glyph('.');

	layout->is_cut = 1;
	layout->size = minSize;
	layout->narrow = style->min_narrow;
	layout->tracking = 0;
	layout->pad_x1 = padX1;
	layout->pad_x2 = padX2;

	for( int len=layout->len-1 ; len>0 ; len-- )
	{
		if( !layout->text[len-1] || layout->text[len-1]->code == ' ' )		// don't leave a space before the dots
			continue;
		layout->text[len] = layout->text[len+1] = layout->text[len+2] = dot;
		layout->len = len+3;
		if( try_layout(layout, width, height, format) )
			return 1;
	}

	layout->len = 0;		// there is no space for a single letter
	layout->line_count = 0;
	return 1;
}
//---------- End of function LabelText::find_layout ----------//


//--------- Begin of function LabelText::add_glyph ---------//
//
// Reduce a letter and add it to the mask. Each run of pixels of the big letter is
// shared among the screen pixels it falls on, according to the area.
//
void LabelText::add_glyph(int* mask, int width, int height, const LabelGlyph* glyph, double x, double baseY,
			  const LabelLayout* layout, int* outsideCount)
{
	int rowSize = (glyph->width+7)/8;

	for( int row=0 ; row<glyph->height ; row++ )
	{
		const unsigned char* bits = glyph->bits + row*rowSize;
		double y1 = baseY + (row - glyph->top) * layout->scale_y;
		double y2 = y1 + layout->scale_y;
		int col=0;

		while( col < glyph->width )
		{
			if( !(bits[col>>3] & 0x80>>(col&7)) )
			{
				col = bits[col>>3] ? col+1 : (col|7)+1;		// skip the empty bytes
				continue;
			}

			//------- a run, made thicker, together with the ones it touches -------//

			double runStart=col, runEnd=col;

			while( col < glyph->width )
			{
				if( bits[col>>3] == 0xFF && col+8 <= glyph->width && !(col&7) )
				{
					col += 8;
					runEnd = col+layout->bold;
					continue;
				}
				if( bits[col>>3] & 0x80>>(col&7) )
					runEnd = col+1+layout->bold;
				else if( col >= runEnd )
					break;
				col++;
			}

			double x1 = x + (glyph->left + runStart) * layout->scale_x;
			double x2 = x + (glyph->left + runEnd) * layout->scale_x;

			for( int py=(int)floor(y1) ; py<y2 ; py++ )
			{
				double coverY = MIN(y2, py+1.0) - MAX(y1, (double)py);

				for( int px=(int)floor(x1) ; px<x2 ; px++ )
				{
					double coverX = MIN(x2, px+1.0) - MAX(x1, (double)px);
					int cover = (int) (coverX * coverY * FULL_COVER * 16);

					if( px>=0 && px<width && py>=0 && py<height )
						mask[py*width+px] += cover;
					else if( cover > FULL_COVER/16 )		// less than that is rounding
						(*outsideCount)++;
				}
			}
		}
	}
}
//---------- End of function LabelText::add_glyph ----------//


//--------- Begin of function LabelText::blend ---------//
//
// Return the color of the palette closest to the mix of a background color and the
// color of the text. alpha goes from 0 to ALPHA_LEVEL. The results are remembered.
//
int LabelText::blend(int backColor, uint32_t color, int alpha)
{
	int i;

	for( i=0 ; i<blend_color_count && blend_color[i]!=color ; i++ );

	if( i == blend_color_count )
	{
		if( i == MAX_BLEND_COLOR )
			i = blend_color_count = 0;
		blend_color[i] = color;
		blend_color_count++;
		memset( blend_table + i*(ALPHA_LEVEL+1)*256, 0xFF, sizeof(short)*(ALPHA_LEVEL+1)*256 );
	}

	short* result = blend_table + (i*(ALPHA_LEVEL+1) + alpha)*256 + backColor;

	if( *result < 0 )
	{
		const SDL_Color* back = blend_pal + backColor;
		int r = (back->r * (ALPHA_LEVEL-alpha) + (int)(color>>16 & 0xFF) * alpha) / ALPHA_LEVEL;
		int g = (back->g * (ALPHA_LEVEL-alpha) + (int)(color>>8  & 0xFF) * alpha) / ALPHA_LEVEL;
		int b = (back->b * (ALPHA_LEVEL-alpha) + (int)(color     & 0xFF) * alpha) / ALPHA_LEVEL;

		*result = closest_color(r, g, b);
	}
	return *result;
}
//---------- End of function LabelText::blend ----------//


int LabelText::closest_color(int r, int g, int b)
{
	int best=0, bestDiff=0x7FFFFFFF;

	for( int c=blend_first ; c<=blend_last ; c++ )
	{
		int dr = r-blend_pal[c].r, dg = g-blend_pal[c].g, db = b-blend_pal[c].b;
		int diff = 3*dr*dr + 4*dg*dg + 2*db*db;

		if( diff < bestDiff )
		{
			bestDiff = diff;
			best = c;
		}
	}
	return best;
}


//--------- Begin of function LabelText::draw ---------//
//
LabelResult LabelText::draw(char* buf, int pitch, int bufWidth, int bufHeight, int x1, int y1, int x2, int y2,
			    const char* text, const LabelFormat& format)
{
	const LabelStyle* style = style_array + format.style_id;

	if( style->is_upright && this != &upright_text )
		return upright_text.draw(buf, pitch, bufWidth, bufHeight, x1, y1, x2, y2, text, format);

	LabelResult result;
	memset( &result, 0, sizeof(result) );
	result.x2 = result.y2 = -1;

	x1 = MAX(x1, 0);
	y1 = MAX(y1, 0);
	x2 = MIN(x2, bufWidth-1);
	y2 = MIN(y2, bufHeight-1);

	int width = x2-x1+1, height = y2-y1+1;

	if( !file_buf )
		init();

	LabelLayout layout;

	if( width <= 0 || height <= 0 || !load_text(&layout, text, style->is_upper) )
		return result;

	find_layout(&layout, width, height, format);

	if( format.is_balanced && layout.line_count > 1 && !layout.is_cut )
		balance_lines(&layout, width, height, format);

	result.size = layout.size;
	result.narrow = layout.narrow;
	result.line_count = layout.line_count;
	result.is_cut = layout.is_cut;
	result.missing_count = layout.missing_count;

	//------- draw all the letters on a mask -------//

	int* mask = (int*) mem_add(sizeof(int)*width*height);
	memset( mask, 0, sizeof(int)*width*height );

	int i;

	for( i=0 ; i<layout.line_count ; i++ )
	{
		LabelLine* line = layout.line+i;
		double freeWidth = width - layout.pad_x1 - layout.pad_x2;
		double gap = freeWidth - (line->x2 - line->x1);

		if( format.align == LABEL_LEFT )
			gap = line->indent;
		else if( format.align == LABEL_CENTER )
			gap /= 2;
		double penX = layout.pad_x1 + gap - line->x1;

		for( int j=line->from ; j<line->to ; j++ )
		{
			const LabelGlyph* glyph = layout.text[j];

			if( j > line->from )
			{
				int k = find_kern(layout.text[j-1]->code, glyph->code);
				penX += layout.tracking + (k >= 0 ? kern_array[k].value * layout.scale_x : 0);
			}
			add_glyph(mask, width, height, glyph, penX, layout.base_y + i*layout.line_height, &layout, &result.outside_count);
			penX += glyph->advance * layout.scale_x;
		}
	}

	for( i=0 ; i<width*height ; i++ )
		mask[i] = MIN(mask[i]/16, FULL_COVER);

	//------- put its layers on the screen -------//

	const SDL_Color* pal = sim_front->palette();

	if( memcmp(blend_pal, pal, sizeof(blend_pal)) || blend_first != format.first_color || blend_last != format.last_color )
	{
		memcpy( blend_pal, pal, sizeof(blend_pal) );
		blend_first = format.first_color;
		blend_last = format.last_color;
		blend_color_count = 0;
		memset( near_table, 0xFF, sizeof(short)*0x8000 );
	}

	result.x1 = width;
	result.y1 = height;

	if( style->layer[0].mode == LAYER_GLOW )
		put_glow(buf + y1*pitch + x1, pitch, width, height, mask, style, layout.size, &result);
	else
		put_layers(buf + y1*pitch + x1, pitch, width, height, mask, style, layout.size, &result);

	result.x1 += x1;
	result.y1 += y1;
	result.x2 += x1;
	result.y2 += y1;

	mem_del(mask);
	return result;
}
//---------- End of function LabelText::draw ----------//


//--------- Begin of function LabelText::put_layers ---------//
//
// buf points to the upper left corner of the rectangle, and so does the mask.
//
void LabelText::put_layers(char* buf, int pitch, int width, int height, const int* mask,
			   const LabelStyle* style, double size, LabelResult* result)
{
	int i, x, y;

	for( i=0 ; i<style->layer_count ; i++ )
	{
		const LabelLayer* layer = style->layer+i;

		if( size < layer->min_size )
			continue;

		for( y=0 ; y<height ; y++ )
		{
			for( x=0 ; x<width ; x++ )
			{
				int sx = x-layer->dx, sy = y-layer->dy;

				if( sx<0 || sy<0 || sx>=width || sy>=height || !mask[sy*width+sx] )
					continue;

				double cover = (double) mask[sy*width+sx] / FULL_COVER;

				if( layer->mode != LAYER_PLAIN )
				{
					int side = layer->mode == LAYER_LIT ? -1 : 1;
					int nx = sx+side, ny = sy+side;

					if( nx>=0 && ny>=0 && nx<width && ny<height )
						cover *= 1.0 - (double) mask[ny*width+nx] / FULL_COVER;
				}

				if( style->is_over_icon )
					cover = MIN(1.0, cover * ICON_GAIN);

				int alpha = (int) (cover * layer->opacity * ALPHA_LEVEL + 0.5);

				if( !alpha )
					continue;

				unsigned char* pixel = (unsigned char*) buf + y*pitch + x;

				if( style->is_over_icon && *pixel == TRANSPARENT_COLOR )
				{
					if( alpha < ALPHA_LEVEL/2 )
						continue;
					alpha = ALPHA_LEVEL;
				}
				*pixel = blend(*pixel, layer->color, alpha);

				result->x1 = MIN(result->x1, x);
				result->y1 = MIN(result->y1, y);
				result->x2 = MAX(result->x2, x);
				result->y2 = MAX(result->y2, y);
			}
		}
	}
}
//---------- End of function LabelText::put_layers ----------//


//--------- Begin of function LabelText::put_glow ---------//
//
// A text over a photo: first the glow and then the letter. The glow is the shape of the
// letters, blurred and painted several times, and over a photo it is a smooth change
// between many colors. The palette doesn't have all of them, so they are dithered.
//
// The result only counts the letters: the glow fades out before the border.
//
void LabelText::put_glow(char* buf, int pitch, int width, int height, const int* mask,
			 const LabelStyle* style, double size, LabelResult* result)
{
	enum { MAX_RADIUS=16 };

	const LabelLayer* glow = style->layer;
	const LabelLayer* letter = style->layer+1;
	double sigma = MAX(0.5, glow->dx * 0.1 * size / style->size);
	int radius = MIN(MAX_RADIUS, (int) ceil(sigma*2.5));
	float weight[MAX_RADIUS+1];
	double total=0;
	int i, x, y;

	for( i=0 ; i<=radius ; i++ )
	{
		weight[i] = (float) exp(-i*i / (2*sigma*sigma));
		total += i ? weight[i]*2 : weight[i];
	}
	for( i=0 ; i<=radius ; i++ )
		weight[i] = (float) (weight[i] / total);

	//------- blur, first along the rows and then along the columns -------//

	float* rowBlur = (float*) mem_add(sizeof(float)*width*height);
	float* blur = (float*) mem_add(sizeof(float)*width*height);
	float* error = (float*) mem_add(sizeof(float)*3*(width+2)*2);	// of the colors, for this row and the next

	memset( rowBlur, 0, sizeof(float)*width*height );
	memset( blur, 0, sizeof(float)*width*height );

	for( y=0 ; y<height ; y++ )
	{
		for( x=0 ; x<width ; x++ )
		{
			if( !mask[y*width+x] )
				continue;
			for( i=MAX(-radius, -x) ; i<=MIN(radius, width-1-x) ; i++ )
				rowBlur[y*width+x+i] += weight[abs(i)] * mask[y*width+x] / FULL_COVER;
		}
	}
	for( y=0 ; y<height ; y++ )
	{
		for( i=MAX(-radius, -y) ; i<=MIN(radius, height-1-y) ; i++ )
		{
			const float* from = rowBlur + (y+i)*width;
			float* to = blur + y*width;
			float w = weight[abs(i)];

			for( x=0 ; x<width ; x++ )
				to[x] += w * from[x];
		}
	}

	//------- mix -------//

	memset( error, 0, sizeof(float)*3*(width+2)*2 );

	for( y=0 ; y<height ; y++ )
	{
		float* here = error + (y&1)*3*(width+2) + 3;
		float* next = error + (1-(y&1))*3*(width+2) + 3;
		memset( next-3, 0, sizeof(float)*3*(width+2) );

		for( x=0 ; x<width ; x++ )
		{
			if( blur[y*width+x] < 0.005f && !mask[y*width+x] )		// it would not be seen
				continue;

			float clear = 1 - MIN(1.0f, blur[y*width+x]);
			float glowAlpha=1, letterAlpha = (float) (mask[y*width+x] * letter->opacity / FULL_COVER);

			for( i=0 ; i<GLOW_COAT ; i++ )
				glowAlpha *= clear;
			glowAlpha = (float) ((1-glowAlpha) * glow->opacity);

			if( glowAlpha < 0.02 && letterAlpha < 0.02 )
				continue;

			unsigned char* pixel = (unsigned char*) buf + y*pitch + x;
			const SDL_Color* back = blend_pal + *pixel;
			int backRgb[3] = { back->r, back->g, back->b };
			int rgb[3];

			for( i=0 ; i<3 ; i++ )
			{
				int shift = 16-i*8;
				float value = backRgb[i] * (1-glowAlpha) + (glow->color>>shift & 0xFF) * glowAlpha;

				value = value * (1-letterAlpha) + (letter->color>>shift & 0xFF) * letterAlpha;
				rgb[i] = (int) MAX(0.0f, MIN(255.0f, value + here[x*3+i]));
			}

			//--- remembered with 5 bits per channel, more would not be noticed ---//

			short* near = near_table + ((rgb[0]>>3)<<10 | (rgb[1]>>3)<<5 | rgb[2]>>3);

			if( *near < 0 )
				*near = closest_color(rgb[0]&0xF8 | rgb[0]>>5, rgb[1]&0xF8 | rgb[1]>>5, rgb[2]&0xF8 | rgb[2]>>5);

			int color = *near;
			int diff[3] = { rgb[0]-blend_pal[color].r, rgb[1]-blend_pal[color].g, rgb[2]-blend_pal[color].b };

			for( i=0 ; i<3 ; i++ )
			{
				float share = (float) (diff[i] * DITHER / 16);

				here[(x+1)*3+i] += share*7;
				next[(x-1)*3+i] += share*3;
				next[x*3+i]     += share*5;
				next[(x+1)*3+i] += share;
			}

			*pixel = color;

			if( letterAlpha > 0.02 )
			{
				result->x1 = MIN(result->x1, x);
				result->y1 = MIN(result->y1, y);
				result->x2 = MAX(result->x2, x);
				result->y2 = MAX(result->y2, y);
			}
		}
	}

	mem_del(error);
	mem_del(blur);
	mem_del(rowBlur);
}
//---------- End of function LabelText::put_glow ----------//


LabelResult LabelText::put(int x1, int y1, int x2, int y2, const char* text, const LabelFormat& format)
{
	VgaBuf* vgaBuf = Vga::active_buf;

	if( !Vga::use_back_buf )
		mouse.hide_area(x1, y1, x2, y2);

	if( text_check.is_on )
		text_check.begin_label(text, x1, y1, x2, y2);

	LabelResult result = draw(vgaBuf->buf_ptr(), vgaBuf->buf_pitch(), vgaBuf->buf_width(), vgaBuf->buf_height(),
		x1, y1, x2, y2, text, format);

	if( text_check.is_on )
		text_check.end_label(result.is_cut);

	if( !Vga::use_back_buf )
		mouse.show_area();

	return result;
}


LabelResult LabelText::put_bitmap(char* bitmapPtr, int x1, int y1, int x2, int y2, const char* text,
				  const LabelFormat& format)
{
	int width = get_bitmap_width(bitmapPtr), height = get_bitmap_height(bitmapPtr);

	LabelResult result = draw(bitmapPtr+4, width, width, height, x1, y1, x2, y2, text, format);

	if( result.is_cut )
		sim_front->label_cut(text);

	return result;
}


int LabelText::fit(int width, int height, const char* text, LabelFormat* format)
{
	if( style_array[format->style_id].is_upright && this != &upright_text )
	{
		return upright_text.fit(width, height, text, format);
	}

	LabelLayout layout;
	layout.line_count = 0;

	if( !file_buf )
		init();

	if( width > 0 && height > 0 && load_text(&layout, text, style_array[format->style_id].is_upper) )
		format->tight = find_layout(&layout, width, height, *format);
	return layout.line_count;
}
