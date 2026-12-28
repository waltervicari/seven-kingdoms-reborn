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

//Filename    : TextCheck.cpp
//Description : Test mode that finds texts that are cut or that run over something else

// The game never says what is on the screen: it draws over what there was, on the
// front buffer or on the back one, and there is no list of texts. So a text is
// considered to be on the screen while its pixels are still there. This also shows
// the ones that were partly covered by something drawn later, a number or a picture,
// and the leftovers of the ones that were not cleared completely.

#include <TextCheck.h>
#include <ALL.h>
#include <COLCODE.h>
#include <OFONT.h>
#include <OSTR.h>
#include <OVGA.h>
#include <vga_util.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#ifdef __GLIBC__
#include <execinfo.h>
#endif

#define MAX_REMEMBERED		1500	// texts, the ones that are gone are forgotten above this
#define MIN_GLYPH_PIXEL		8	// a letter with less pixels than this proves nothing
#define MIN_LEFT_PIXEL		24	// what is left of a text has to have as many as this, about two letters
#define MIN_GAP			2	// pixels between two texts on the same line
#define MAX_TAIL		2	// pixels of the tail of a letter that can be under the next line

#ifdef __GLIBC__
extern "C" char __executable_start;
#endif

TextCheck text_check;

//------- Define static functions -------//

static const char* font_name(const Font* font)
{
	static const struct { const Font* font; const char* name; } nameArray[] =
	{
		{ &font_san, "SAN" }, { &font_std, "STD" }, { &font_small, "SMAL" }, { &font_mid, "MID" },
		{ &font_news, "NEWS" }, { &font_hitpoint, "HITP" }, { &font_bible, "CASA" }, { &font_bard, "BARD" },
		{ &font_copyright, "COPY" },
	};

	for( unsigned i=0 ; i<sizeof(nameArray)/sizeof(nameArray[0]) ; i++ )
	{
		if( nameArray[i].font == font )
			return nameArray[i].name;
	}
	return font ? "?" : "LABEL";
}


static int pixel(VgaBuf& vgaBuf, int pos)
{
	return *(unsigned char*) vgaBuf.buf_ptr(pos % VGA_WIDTH, pos / VGA_WIDTH);
}


// How many pixels of the text have the colors given, which are the ones they were drawn with or the ones they have since
// they were covered, without the ones that a newer text took.
// The tails of the letters are not counted: the panels of the original already cover them a little.
static int count_same(VgaBuf& vgaBuf, const CheckedText& t, const std::vector<unsigned char>& color, int from, int to,
	const std::vector<short>* owner, int& total)
{
	int same = 0;

	total = 0;
	for( int i=from ; i<to ; i++ )
	{
		if( owner && ((*owner)[t.pos[i]] >= 0 || t.pos[i]/VGA_WIDTH > t.y2-MAX_TAIL) )
			continue;
		total++;
		if( pixel(vgaBuf, t.pos[i]) == color[i] )
			same++;
	}
	return same;
}


// The colors that the text has on a buffer, if it is there: the ones it was drawn with or, if there are more pixels with
// them, the ones it has since it was covered.
static const std::vector<unsigned char>& seen_color(const CheckedText& t, int isFront)
{
	VgaBuf& vgaBuf = isFront ? vga_front : vga_back;
	const std::vector<unsigned char>& covered = t.cover[isFront].color;
	int total, count = t.pos.size();

	if( !covered.empty() && count_same(vgaBuf, t, covered, 0, count, NULL, total) >
		 count_same(vgaBuf, t, t.color, 0, count, NULL, total) )
		return covered;
	return t.color;
}


// Whether two colors look almost the same.
static int is_near(int color1, int color2)
{
	enum { MIN_DIFFERENCE=90 };
	const SDL_Color& a = vga.active_pal()[color1];
	const SDL_Color& b = vga.active_pal()[color2];

	return abs(a.r-b.r) + abs(a.g-b.g) + abs(a.b-b.b) < MIN_DIFFERENCE;
}


// Whether the text can't be told from what is around it, as black letters on a dark area. Then it proves nothing
// that its pixels are there. inkMap has isInk in the pixels of the text. The first pixel of a stroke is not enough to
// tell: in the soft fonts it is almost of the color of the stone where they are usually written.
static int is_camouflaged(const CheckedText& t, int from, int to, const std::vector<short>& inkMap, int isInk)
{
	enum { SOFT_BORDER=3 };		// a stroke gets to its own color in this many pixels
	int same=0, total=0;

	for( int i=from ; i<to ; i++ )
	{
		int pos = t.pos[i], end = MIN(pos+SOFT_BORDER, (pos/VGA_WIDTH+1)*VGA_WIDTH), p = pos;
		if( pos % VGA_WIDTH == 0 || inkMap[pos-1] == isInk )
			continue;
		total++;
		while( p<end && inkMap[p] == isInk && is_near(pixel(vga_front, pos-1), pixel(vga_front, p)) )
			p++;
		if( p==end || inkMap[p] != isInk )
			same++;
	}
	return same*2 > total;
}


// Whether a pixel of one text is beside a pixel of the other. inkMap has isInk in the pixels of the other one.
static int is_touching(const CheckedText& t, const std::vector<short>& inkMap, int isInk)
{
	for( unsigned i=0 ; i<t.pos.size() ; i++ )
	{
		for( int dy=-1 ; dy<=1 ; dy++ )
		{
			for( int dx=-1 ; dx<=1 ; dx++ )
			{
				int pos = t.pos[i]+dy*VGA_WIDTH+dx;
				if( pos >= 0 && pos < VGA_WIDTH*VGA_HEIGHT && inkMap[pos] == isInk )
					return 1;
			}
		}
	}
	return 0;
}


// Whether a line of the border of a panel is still on the screen between two of its pixels. The ones that a text took
// prove nothing, and the ones that can't be told from what is beside them are not a line.
static int has_border(const std::vector<unsigned char>& color, int pos, int step, int from, int to, const std::vector<short>& owner)
{
	int same=0, total=0;

	for( int i=MAX(from,0) ; i<=to && i<(int) color.size() ; i++ )
	{
		int p = pos+i*step;

		if( owner[p] >= 0 )
			continue;
		total++;
		if( pixel(vga_front, p) == color[i] && pixel(vga_front, step==1 ? p-VGA_WIDTH : p-1) != color[i] )
			same++;
	}
	return total && same*10 >= total*7;
}


static int has_side(const CheckedBox& b, int isLeft, int y1, int y2, const std::vector<short>& owner)
{
	int y = b.y1+b.up_left;
	return has_border(isLeft ? b.left : b.right, y*VGA_WIDTH + (isLeft ? b.x1+b.up_left-1 : b.x2-b.down_right+1), VGA_WIDTH,
		y1-y, y2-y, owner);
}


static int has_bottom(const CheckedBox& b, int x1, int x2, const std::vector<short>& owner)
{
	int x = b.x1+b.up_left;
	return has_border(b.bottom, (b.y2-b.down_right+1)*VGA_WIDTH+x, 1, x1-x, x2-x, owner);
}


static void write_text(FILE* file, const char* text)
{
	fputc('"', file);
	for( const unsigned char* p=(const unsigned char*) text ; *p ; p++ )
	{
		if( *p=='"' || *p=='\\' )
			fprintf(file, "\\%c", *p);
		else if( *p < ' ' )
			fprintf(file, "\\u%04x", *p);
		else
			fputc(*p, file);
	}
	fputc('"', file);
}

//------- Begin of class TextCheck -------//

TextCheck::TextCheck()
{
	is_on = 0;
	file = NULL;
	last_paragraph = 0;
	can_scroll = 0;
	is_writing = 0;
	last_cover_id = 0;
	cover_x1 = cover_y1 = cover_x2 = cover_y2 = -1;
}


TextCheck::~TextCheck()
{
	is_on = 0;
	if( file )
		fclose(file);
}


void TextCheck::init(const char* fileName)
{
	file = fopen(fileName, "a");		// so that it can be emptied from outside
	is_on = file != NULL;
}


void TextCheck::begin_text(const Font* font, const char* text, int x, int y, int paragraph)
{
	is_writing = 1;
	cur_text.font = font;
	cur_text.text = text;
	cur_text.ask_x = x;
	cur_text.ask_y = y;
	cur_text.x1 = cur_text.y1 = VGA_WIDTH;
	cur_text.x2 = cur_text.y2 = -1;
	cur_text.room = cur_text.needed = 0;
	cur_text.is_split = cur_text.lost_line = 0;
	cur_text.paragraph = paragraph;
	cur_text.pos.clear();
	cur_text.color.clear();
	cur_text.cover[0].color.clear();
	cur_text.cover[1].color.clear();
	cur_text.glyph_end.clear();
#ifdef __GLIBC__
	cur_text.stack_count = backtrace(cur_text.stack, CheckedText::MAX_STACK);
#else
	cur_text.stack_count = 0;
#endif
}


void TextCheck::add_glyph(int x, int y, const char* bitmapPtr)
{
	int width = get_bitmap_width(bitmapPtr), height = get_bitmap_height(bitmapPtr);
	const unsigned char* p = (const unsigned char*) bitmapPtr+4;

	for( int j=y ; j<y+height ; j++ )
	{
		for( int i=x ; i<x+width ; i++, p++ )
		{
			if( *p == TRANSPARENT_CODE || i<0 || i>=VGA_WIDTH || j<0 || j>=VGA_HEIGHT )
				continue;
			cur_text.pos.push_back(j*VGA_WIDTH+i);
			cur_text.x1 = MIN(cur_text.x1, i);
			cur_text.x2 = MAX(cur_text.x2, i);
			cur_text.y1 = MIN(cur_text.y1, j);
			cur_text.y2 = MAX(cur_text.y2, j);
		}
	}
	cur_text.glyph_end.push_back(cur_text.pos.size());
}


// <int> x2       = the right border it could reach
// <int> cutWidth = width of the part that was not drawn, 0 if it was drawn completely
//
void TextCheck::end_text(int x2, int cutWidth)
{
	if( cutWidth > 0 )
	{
		cur_text.room = x2-cur_text.ask_x+1;
		cur_text.needed = cur_text.room+cutWidth;
	}
	store(cur_text);
}


void TextCheck::end_paragraph(const Font* font, const char* text, int x, int y, int isSplit, int isLost)
{
	if( can_scroll )
		isLost = 0;
	can_scroll = 0;

	if( !isSplit && !isLost )
		return;

	if( text_array.empty() || text_array.back().paragraph != last_paragraph )
	{
		begin_text(font, text, x, y, last_paragraph);
		cur_text.lost_line = 1;
		store(cur_text);
		return;
	}
	text_array.back().text = text;
	text_array.back().is_split = isSplit;
	text_array.back().lost_line = isLost;
}


void TextCheck::begin_label(const char* text, int x1, int y1, int x2, int y2)
{
	begin_text(NULL, text, x1, y1);
	area_x1 = MAX(x1, 0);
	area_y1 = MAX(y1, 0);
	area_x2 = MIN(x2, VGA_WIDTH-1);
	area_y2 = MIN(y2, VGA_HEIGHT-1);
	area_buf.clear();
	for( int y=area_y1 ; y<=area_y2 ; y++ )
	{
		for( int x=area_x1 ; x<=area_x2 ; x++ )
			area_buf.push_back(pixel(*Vga::active_buf, y*VGA_WIDTH+x));
	}
}


void TextCheck::end_label(int isCut)
{
	unsigned i = 0;

	for( int y=area_y1 ; y<=area_y2 ; y++ )
	{
		for( int x=area_x1 ; x<=area_x2 ; x++, i++ )
		{
			if( pixel(*Vga::active_buf, y*VGA_WIDTH+x) == area_buf[i] )
				continue;
			cur_text.pos.push_back(y*VGA_WIDTH+x);
			cur_text.x1 = MIN(cur_text.x1, x);
			cur_text.x2 = MAX(cur_text.x2, x);
			cur_text.y1 = MIN(cur_text.y1, y);
			cur_text.y2 = MAX(cur_text.y2, y);
		}
	}
	cur_text.glyph_end.push_back(cur_text.pos.size());
	if( isCut )
	{
		cur_text.room = area_x2-area_x1+1;
		cur_text.needed = cur_text.room+1;		// how much it needed is not known
	}
	store(cur_text);
}


void TextCheck::add_cut_label(const char* text)
{
	begin_text(NULL, text, 0, 0);
	cur_text.needed = 1;
	store(cur_text);
}


// A text without a single pixel can't be looked for on the screen: if it should have had some, it is told only once.
void TextCheck::store(CheckedText& t)
{
	is_writing = 0;
	if( t.pos.empty() )
	{
		if( t.needed || t.lost_line )
			hidden_array.push_back(t);
		return;
	}

	t.color.clear();
	for( unsigned i=0 ; i<t.pos.size() ; i++ )
		t.color.push_back(pixel(*Vga::active_buf, t.pos[i]));

	//--- the same one again, because its panel was refreshed ---//

	for( unsigned i=0 ; i<text_array.size() ; i++ )
	{
		const CheckedText& old = text_array[i];
		if( old.font == t.font && old.ask_x == t.ask_x && old.ask_y == t.ask_y && old.pos == t.pos )
		{
			if( Vga::use_back_buf )		// on the screen it is still as it was, until this is copied there
				t.cover[1] = old.cover[1];
			text_array.erase(text_array.begin()+i);
			break;
		}
	}
	text_array.push_back(t);

	if( text_array.size() <= MAX_REMEMBERED )
		return;

	std::vector<CheckedText> aliveArray;
	for( unsigned i=0 ; i<text_array.size() ; i++ )
	{
		const CheckedText& old = text_array[i];
		int total, count = old.pos.size();
		if( count_same(vga_front, old, seen_color(old, 1), 0, count, NULL, total)*4 > count ||
			 count_same(vga_back, old, seen_color(old, 0), 0, count, NULL, total)*4 > count )
			aliveArray.push_back(old);
	}
	text_array.swap(aliveArray);
}


void TextCheck::cover(int isFront, int x1, int y1, int x2, int y2, const unsigned char* colorTable)
{
	last_cover_id++;
	cover_x1 = x1; cover_y1 = y1; cover_x2 = x2; cover_y2 = y2;

	for( unsigned n=0 ; n<text_array.size() ; n++ )
	{
		CheckedText& t = text_array[n];
		TextCover& c = t.cover[isFront];
		int total, count = t.pos.size();

		if( t.x1 > x2 || t.x2 < x1 || t.y1 > y2 || t.y2 < y1 )
			continue;

		const std::vector<unsigned char>& color = seen_color(t, isFront);
		if( count_same(isFront ? vga_front : vga_back, t, color, 0, count, NULL, total)*2 < count )
			continue;			// it is not there
		if( &color != &c.color )
		{
			c.color = color;
			c.is_panel = 0;
		}

		for( int i=0 ; i<count ; i++ )
		{
			int x = t.pos[i] % VGA_WIDTH, y = t.pos[i] / VGA_WIDTH;
			if( x>=x1 && x<=x2 && y>=y1 && y<=y2 )
				c.color[i] = colorTable[c.color[i]];
		}
		c.id = last_cover_id;
	}
}


void TextCheck::copy_to_front(int x1, int y1, int x2, int y2)
{
	for( unsigned n=0 ; n<text_array.size() ; n++ )
	{
		CheckedText& t = text_array[n];
		if( t.x1 < x1 || t.x2 > x2 || t.y1 < y1 || t.y2 > y2 || (t.cover[0].color.empty() && t.cover[1].color.empty()) )
			continue;
		if( &seen_color(t, 0) == &t.cover[0].color )
			t.cover[1] = t.cover[0];
		else
			t.cover[1].color.clear();
	}
}


void TextCheck::add_box(int isFront, int x1, int y1, int x2, int y2, int upLeft, int downRight)
{
	VgaBuf& vgaBuf = isFront ? vga_front : vga_back;
	CheckedBox box;
	int i;

	box.x1 = x1; box.y1 = y1; box.x2 = x2; box.y2 = y2;
	box.up_left = upLeft;
	box.down_right = downRight;
	for( i=y1+upLeft ; i<=y2-downRight ; i++ )
	{
		box.left.push_back(pixel(vgaBuf, i*VGA_WIDTH+x1+upLeft-1));
		box.right.push_back(pixel(vgaBuf, i*VGA_WIDTH+x2-downRight+1));
	}

	for( i=x1+upLeft ; i<=x2-downRight ; i++ )
		box.bottom.push_back(pixel(vgaBuf, (y2-downRight+1)*VGA_WIDTH+i));

	for( unsigned n=0 ; n<box_array.size() ; n++ )
	{
		const CheckedBox& old = box_array[n];
		if( old.x1==x1 && old.y1==y1 && old.x2==x2 && old.y2==y2 )
		{
			box_array.erase(box_array.begin()+n);
			break;
		}
	}
	box_array.push_back(box);
	if( box_array.size() > MAX_REMEMBERED )
		box_array.erase(box_array.begin());

	//--- the texts seen through it ---//

	if( cover_x1 != x1+upLeft || cover_y1 != y1+upLeft || cover_x2 != x2-downRight || cover_y2 != y2-downRight )
		return;
	for( unsigned n=0 ; n<text_array.size() ; n++ )
	{
		TextCover& c = text_array[n].cover[isFront];
		if( c.color.empty() || c.id != last_cover_id )
			continue;
		c.is_panel = 1;
		c.x1 = x1; c.y1 = y1; c.x2 = x2; c.y2 = y2;
	}
	last_cover_id++;			// it was for this panel only
}


void TextCheck::add_mark(int isFront, int x1, int y1, int x2, int y2)
{
	CheckedMark mark;

	if( is_writing )
		return;

	mark.x1 = x1; mark.y1 = y1; mark.x2 = x2; mark.y2 = y2;
	for( int y=y1 ; y<=y2 ; y++ )
	{
		for( int x=x1 ; x<=x2 ; x++ )
			mark.color.push_back(pixel(isFront ? vga_front : vga_back, y*VGA_WIDTH+x));
	}

	for( unsigned n=0 ; n<mark_array.size() ; n++ )
	{
		const CheckedMark& old = mark_array[n];
		if( old.x1==x1 && old.y1==y1 && old.x2==x2 && old.y2==y2 )
		{
			mark_array.erase(mark_array.begin()+n);
			break;
		}
	}
	mark_array.push_back(mark);
	if( mark_array.size() > MAX_REMEMBERED )
		mark_array.erase(mark_array.begin());
}


void TextCheck::write(const char* kind, const CheckedText& t, const CheckedText* other, const CheckedBox* box)
{
	fprintf(file, "{\"que\": \"%s\", \"letra\": \"%s\", \"rect\": [%d, %d, %d, %d], \"hay\": %d, \"pide\": %d, \"texto\": ",
		kind, font_name(t.font), t.x1, t.y1, t.x2, t.y2, t.room, t.needed);
	write_text(file, t.text.c_str());
	if( other )
	{
		fprintf(file, ", \"rect2\": [%d, %d, %d, %d], \"texto2\": ", other->x1, other->y1, other->x2, other->y2);
		write_text(file, other->text.c_str());
	}
	if( box )
		fprintf(file, ", \"rect2\": [%d, %d, %d, %d]", box->x1, box->y1, box->x2, box->y2);

	//--- addresses for addr2line ---//

	for( const CheckedText* p=&t ; p ; p = p==&t ? other : NULL )
	{
		fprintf(file, ", \"%s\": [", p==&t ? "pila" : "pila2");
#ifdef __GLIBC__
		uintptr_t base = (uintptr_t) &__executable_start;
		if( base < 0x10000000 )			// it was not linked to be moved
			base = 0;
		for( int i=1 ; i<p->stack_count ; i++ )
			fprintf(file, "%s\"%lx\"", i>1 ? ", " : "", (unsigned long) ((uintptr_t) p->stack[i]-base-1));
#endif
		fputc(']', file);
	}
	fprintf(file, "}\n");
}


void TextCheck::check()
{
	struct stat fileStat;

	if( fstat(fileno(file), &fileStat) || fileStat.st_size )
		return;

	int panelCount, textCount = report(&panelCount);

	end_report(textCount, panelCount);
}


int TextCheck::report(int* panelCount)
{
	//--- the newest texts take their pixels first: what is left of an older one has to be its own ---//

	enum { GONE, WHOLE, PARTIAL };
	std::vector<short> owner(VGA_WIDTH*VGA_HEIGHT, -1), inkMap(VGA_WIDTH*VGA_HEIGHT, -1);
	std::vector<char> state(text_array.size(), GONE);
	int i, j, visibleCount=0;

	for( i=text_array.size()-1 ; i>=0 ; i-- )
	{
		const CheckedText& t = text_array[i];
		const std::vector<unsigned char>& color = seen_color(t, 1);
		int total, count = t.pos.size();
		int same = count_same(vga_front, t, color, 0, count, &owner, total);

		if( total*20 < count )				// something with the same letters is over it
			continue;
		for( j=0 ; j<count ; j++ )
			inkMap[t.pos[j]] = i;
		int isCovered = &color != &t.color;
		if( same*20 >= total*(isCovered ? 15 : 19) )		// the border of a panel hides more of it
			state[i] = !isCovered && is_camouflaged(t, 0, count, inkMap, i) ? GONE : WHOLE;	// covered, it looks paler
		else
		{
			int left = 0;
			for( unsigned g=0 ; g<t.glyph_end.size() ; g++ )
			{
				int first = g ? t.glyph_end[g-1] : 0;
				same = count_same(vga_front, t, color, first, t.glyph_end[g], &owner, total);
				if( total >= MIN_GLYPH_PIXEL && same == total && !is_camouflaged(t, first, t.glyph_end[g], inkMap, i) )
					left += total;
			}
			if( left >= MIN_LEFT_PIXEL )
				state[i] = PARTIAL;
		}
		if( !state[i] )
			continue;
		visibleCount++;
		for( j=0 ; j<count ; j++ )
		{
			if( owner[t.pos[j]] < 0 && pixel(vga_front, t.pos[j]) == color[j] )
				owner[t.pos[j]] = i;
		}

		const TextCover& cover = t.cover[1];
		if( isCovered && cover.is_panel )
		{
			CheckedBox box;
			box.x1 = cover.x1; box.y1 = cover.y1; box.x2 = cover.x2; box.y2 = cover.y2;
			write("detras", t, NULL, &box);
			state[i] = GONE;		// it is wrong already
		}
	}

	//--- each text by itself and with the older ones ---//

	for( i=0 ; i<(int) text_array.size() ; i++ )
	{
		const CheckedText& t = text_array[i];

		if( !state[i] )
			continue;
		if( state[i] == PARTIAL )
			write("tapado", t, NULL, NULL);
		if( t.needed )
			write("cortado", t, NULL, NULL);
		if( t.is_split )
			write("partido", t, NULL, NULL);
		if( t.lost_line )
			write("renglones", t, NULL, NULL);
		if( t.text.size() == MAX_STR_LEN && !strchr(".!?", t.text[t.text.find_last_not_of(" \n")]) )	// class String keeps only the beginning
			write("largo", t, NULL, NULL);

		for( j=0 ; j<(int) t.pos.size() ; j++ )
			inkMap[t.pos[j]] = i;
		for( j=0 ; j<i ; j++ )
		{
			const CheckedText& u = text_array[j];
			if( !state[j] || (t.paragraph && t.paragraph == u.paragraph) )
				continue;
			int w = MIN(t.x2, u.x2)-MAX(t.x1, u.x1)+1;		// negative: the space between them
			int h = MIN(t.y2, u.y2)-MAX(t.y1, u.y1)+1;
			if( w > 1 && h > 1 && (MIN(w, h) > MAX_TAIL+1 || is_touching(u, inkMap, i)) )
				write("encimado", t, &u, NULL);
			else if( w > -MIN_GAP && h*2 > MIN(t.y2-t.y1, u.y2-u.y1)+1 )
				write("pegado", t, &u, NULL);
		}
	}

	for( i=0 ; i<(int) hidden_array.size() ; i++ )
		write(hidden_array[i].needed ? "cortado" : "renglones", hidden_array[i], NULL, NULL);
	hidden_array.clear();

	//--- texts over a side of a panel, or that start in it and end below ---//

	int boxCount=0;
	std::vector<char> isTold(text_array.size(), 0);
	for( i=box_array.size()-1 ; i>=0 ; i-- )
	{
		const CheckedBox& b = box_array[i];
		int hasLeft = has_side(b, 1, b.y1, b.y2, owner), hasRight = has_side(b, 0, b.y1, b.y2, owner);

		if( !hasLeft && !hasRight )
			continue;
		boxCount++;
		for( j=0 ; j<(int) text_array.size() ; j++ )
		{
			const CheckedText& t = text_array[j];
			if( !state[j] || isTold[j] || t.y1 > b.y2-3 || t.y2 < b.y1+3 )
				continue;
			int isOver = (hasLeft && t.x1 < b.x1+b.up_left && t.x2 >= b.x1 && has_side(b, 1, t.y1-3, t.y2+3, owner)) ||
				(hasRight && t.x2 > b.x2-b.down_right && t.x1 <= b.x2 && has_side(b, 0, t.y1-3, t.y2+3, owner)) ||
				(hasLeft && hasRight && t.x1 > b.x1 && t.x2 < b.x2 && t.y1 >= b.y1 && t.y2 > b.y2+MAX_TAIL+1 &&
				 has_bottom(b, t.x1-9, t.x2+9, owner));
			if( isOver )
			{
				write("borde", t, NULL, &b);
				isTold[j] = 1;
			}
		}
	}

	//--- texts over a check box, or too close to it ---//

	for( i=0 ; i<(int) mark_array.size() ; i++ )
	{
		const CheckedMark& m = mark_array[i];
		int same=0, total=0, n=0;

		for( int y=m.y1 ; y<=m.y2 ; y++ )
		{
			for( int x=m.x1 ; x<=m.x2 ; x++, n++ )
			{
				if( owner[y*VGA_WIDTH+x] >= 0 )
					continue;
				total++;
				if( pixel(vga_front, y*VGA_WIDTH+x) == m.color[n] )
					same++;
			}
		}
		if( total*4 < n || same*10 < total*9 )		// it is not there any more
			continue;
		for( j=0 ; j<(int) text_array.size() ; j++ )
		{
			const CheckedText& t = text_array[j];
			CheckedBox box;

			if( !state[j] || t.x1 > m.x2+MIN_GAP || t.x2 < m.x1-MIN_GAP || t.y1 > m.y2 || t.y2 < m.y1 )
				continue;
			box.x1 = m.x1; box.y1 = m.y1; box.x2 = m.x2; box.y2 = m.y2;
			write("casilla", t, NULL, &box);
		}
	}

	if( panelCount )
		*panelCount = boxCount;
	return visibleCount;
}


void TextCheck::end_report(int textCount, int panelCount)
{
	fprintf(file, "{\"que\": \"fin\", \"textos\": %d, \"paneles\": %d}\n", textCount, panelCount);
	fflush(file);
}


// Texts with every kind of problem, to know that they are found: each one starts with what write() has to call it. The
// ones that are right don't have to be told.
void TextCheck::draw_samples()
{
	char longStr[MAX_STR_LEN*2];
	String str;
	int x;

	font_san.put(20, 20, "bien: a text that is right");

	Vga::active_buf->bar(400, 15, 600, 40, VGA_GRAY+13);		// one that took the place of another with soft letters
	font_bible.put(410, 20, "bien: something 2");
	Vga::active_buf->bar(400, 15, 600, 40, VGA_GRAY+13);
	font_bible.put(410, 20, "bien: something 3");

	font_san.put(400, 105, "detras: a transparent panel is drawn over this one");
	Vga::active_buf==&vga_front ? vga_util.d3_panel_up(390, 110, 700, 135, 1) : vga_util.d3_panel_up(390, 110, 700, 135);

	font_san.put(400, 150, "bien: this one is in the chosen row of a list");
	Vga::active_buf->adjust_brightness(390, 145, 700, 170, -2);

	set_scroll(1);
	font_san.put_paragraph(400, 60, 560, 90, "bien: this one also needs more lines, but it has a scroll bar to see them");
	font_san.put(20, 50, "cortado: this text is longer than its place", 0, 200);

	font_san.put_paragraph(20, 80, 70, 140, "partido: Donaudampfer");

	font_san.put_paragraph(20, 170, 160, 200, "renglones: this one needs a few lines more than the two that fit in here");

	font_san.put(20, 230, "abajo: something");
	font_san.put(60, 234, "encimado: over the one before");

	x = font_san.put(20, 260, "izquierda");
	font_san.put(x+1, 260, "pegado: beside the one before");

	font_san.put(20, 290, "tapado: something hides the end of this one");
	Vga::active_buf->bar(160, 288, 400, 306, VGA_GRAY+6);

	Vga::active_buf->d3_panel_up(20, 320, 200, 345);
	font_san.put(30, 325, "borde: this text gets out of its panel");

	Vga::active_buf->bar(700, 325, 714, 339, V_WHITE);
	add_mark(Vga::active_buf==&vga_front, 700, 325, 714, 339);
	x = 700-font_san.text_width("casilla: it goes over the check box")+4;
	font_san.put(x, 325, "casilla: it goes over the check box");

	strcpy(longStr, "largo:");
	while( strlen(longStr) < MAX_STR_LEN+20 )
		strcat(longStr, " word");
	str = longStr;
	font_san.put_paragraph(20, 360, 780, 440, str);
}
