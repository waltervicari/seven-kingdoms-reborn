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

//Filename    : CharConv.cpp
//Description : UTF-8 text, and its conversion to the codeset of a font

#include <CharConv.h>
#include <string.h>

//-------- Begin of static function read_utf8_cut -----------//
//
// Returns the length of the UTF-8 character at s, or 0 if it is not one. If the
// string ends in the middle of the character, <int*> cutLen is set to the number
// of bytes there are.
//
static int read_utf8_cut(const char *s, unsigned *code, int *cutLen)
{
	const unsigned char *p = (const unsigned char *) s;
	int len;

	*cutLen = 0;
	if( p[0] < 0x80 )
	{
		*code = p[0];
		return 1;
	}
	else if( p[0] >= 0xc2 && p[0] < 0xe0 )
	{
		len = 2;
		*code = p[0] & 0x1f;
	}
	else if( p[0] >= 0xe0 && p[0] < 0xf0 )
	{
		len = 3;
		*code = p[0] & 0x0f;
	}
	else if( p[0] >= 0xf0 && p[0] < 0xf5 )
	{
		len = 4;
		*code = p[0] & 0x07;
	}
	else
		return 0;

	for( int i = 1; i < len; i++ )
	{
		if( !p[i] )
			*cutLen = i;
		if( (p[i] & 0xc0) != 0x80 )
			return 0;
		*code = *code << 6 | (p[i] & 0x3f);
	}
	return len;
}
//---------- End of static function read_utf8_cut ----------//


//-------- Begin of static function is_half_char -----------//
//
// Whether the last bytes of a text are half a UTF-8 character, because the text
// was cut. But when there is only its first byte, it can also be the last letter
// of a name in ISO-8859-1.
//
static int is_half_char(const char *start, const char *s, int cutLen)
{
	int isUtf8 = 0;
	for( const char *p = start; p < s; p++ )
		isUtf8 |= *p & 0x80;
	return cutLen > 1 || (cutLen == 1 && isUtf8 && (unsigned char) *s < 0xe0);
}
//---------- End of static function is_half_char ----------//


//-------- Begin of function read_utf8 -----------//
//
int read_utf8(const char *s, unsigned *code)
{
	int cutLen;
	return read_utf8_cut(s, code, &cutLen);
}
//---------- End of function read_utf8 ----------//


//-------- Begin of function write_utf8 -----------//
//
int write_utf8(unsigned code, char *out)
{
	int len = code < 0x80 ? 1 : code < 0x800 ? 2 : code < 0x10000 ? 3 : 4;

	out[len] = '\0';
	for( int i = len-1; i > 0; i-- )
	{
		out[i] = (char) (0x80 | (code & 0x3f));
		code >>= 6;
	}
	out[0] = (char) (len == 1 ? code : (0xf00 >> len & 0xff) | code);
	return len;
}
//---------- End of function write_utf8 ----------//


//-------- Begin of function copy_utf8 -----------//
//
void copy_utf8(char *dest, const char *s, size_t maxLen)
{
	size_t len = strlen(s);

	if( len > maxLen )
	{
		len = maxLen;
		while( len > 0 && (s[len] & 0xc0) == 0x80 )
			len--;
	}
	memmove(dest, s, len);
	dest[len] = '\0';
}
//---------- End of function copy_utf8 ----------//


//-------- Begin of function latin_to_utf8 -----------//
//
void latin_to_utf8(char *s, size_t maxLen)
{
	size_t pos = 0;

	while( s[pos] )
	{
		unsigned code;
		int cutLen;
		int len = read_utf8_cut(s+pos, &code, &cutLen);
		if( len )
		{
			pos += len;
			continue;
		}

		char letter[5];
		len = write_utf8((unsigned char) s[pos], letter);
		if( is_half_char(s, s+pos, cutLen) || pos+len > maxLen )
		{
			s[pos] = '\0';
			break;
		}

		size_t rest = strlen(s+pos+1);
		if( pos+len+rest > maxLen )
			rest = maxLen-pos-len;
		memmove(s+pos+len, s+pos+1, rest);
		memcpy(s+pos, letter, len);
		pos += len;
		s[pos+rest] = '\0';
	}
}
//---------- End of function latin_to_utf8 ----------//


//-------- Begin of function first_letter -----------//
//
// tolower() only knows ASCII, because the game does not call setlocale().
//
unsigned first_letter(const char *s)
{
	unsigned code;

	if( !read_utf8(s, &code) )
		return 0;

	if( (code >= 'A' && code <= 'Z') || (code >= 0xc0 && code <= 0xde && code != 0xd7)
		|| (code >= 0x410 && code <= 0x42f) )
		return code + 0x20;
	if( code >= 0x400 && code <= 0x40f )
		return code + 0x50;
	if( code == 0x178 )
		return 0xff;

	// from 0x100 to 0x17f, each capital letter is next to its small letter
	if( (code >= 0x139 && code <= 0x148) || (code >= 0x179 && code <= 0x17e) )
		return code + (code & 1);
	if( code >= 0x100 && code < 0x178 && code != 0x130 && code != 0x138 && code != 0x149 )
		return code | 1;

	return code >= 0x80 || (code >= 'a' && code <= 'z') || (code >= '0' && code <= '9') ? code : 0;
}
//---------- End of function first_letter ----------//


//--------- Define the characters to replace ----------//
//
// The text cannot be longer than 3 characters, see conv_text_size().

struct Replacement
{
	unsigned    code;
	const char *text;
};

static const Replacement replacement_array[] =
{
	{0x00a0, " "}, {0x00a1, "!"}, {0x00a9, "(c)"}, {0x00aa, "a"}, {0x00ab, "\""}, {0x00ad, ""},
	{0x00ae, "(R)"}, {0x00b0, "o"}, {0x00b1, "+-"}, {0x00b2, "2"}, {0x00b3, "3"}, {0x00b4, "'"},
	{0x00b7, "*"}, {0x00b9, "1"}, {0x00ba, "o"}, {0x00bb, "\""}, {0x00bc, "1/4"}, {0x00bd, "1/2"},
	{0x00be, "3/4"},
	{0x00c6, "AE"}, {0x00de, "TH"}, {0x00df, "ss"}, {0x00e6, "ae"}, {0x00fe, "th"}, {0x0132, "IJ"},
	{0x0133, "ij"}, {0x0152, "OE"}, {0x0153, "oe"},
	{0x02bc, "'"},
	{0x2009, " "}, {0x200b, ""}, {0x2010, "-"}, {0x2011, "-"}, {0x2012, "-"}, {0x2013, "-"},
	{0x2014, "-"}, {0x2015, "-"}, {0x2018, "'"}, {0x2019, "'"}, {0x201a, "'"}, {0x201b, "'"},
	{0x201c, "\""}, {0x201d, "\""}, {0x201e, "\""}, {0x201f, "\""}, {0x2022, "*"}, {0x2026, "..."},
	{0x202f, " "}, {0x2032, "'"}, {0x2033, "\""}, {0x2039, "'"}, {0x203a, "'"}, {0x20ac, "EUR"},
	{0x2116, "No."}, {0x2122, "TM"}, {0x2212, "-"}, {0xfeff, ""},
};

// The letters from 0xc0 to 0x17f without their accents.
static const char base_letter_array[] =
	"AAAAAAACEEEEIIIIDNOOOOOxOUUUUYTsaaaaaaaceeeeiiiidnooooo:ouuuuyty"
	"AaAaAaCcCcCcCcDdDdEeEeEeEeEeGgGgGgGgHhHhIiIiIiIiIiIiJjKkkLlLlLlL"
	"lLlNnNnNnnNnOoOoOoOoRrRrRrSsSsSsSsTtTtTtUuUuUuUuUuUuWwYyYZzZzZzs";

static_assert(sizeof(base_letter_array) == 0x180-0xc0+1, "one letter for each code");


//-------- Begin of static function get_replacement -----------//
//
static const char *get_replacement(unsigned code, char *buf)
{
	for( const Replacement &replacement : replacement_array )
	{
		if( replacement.code == code )
			return replacement.text;
	}

	if( code >= 0x300 && code < 0x370 )       // an accent for the previous letter
		return "";

	buf[0] = code >= 0xc0 && code < 0x180 ? base_letter_array[code-0xc0] : '?';
	buf[1] = '\0';
	return buf;
}
//---------- End of static function get_replacement ----------//


// The letters from 0x400 to 0x42f, the capital ones of Cyrillic.
static const char* const cyrillic_array[] =
{
	"E", "E", "DJ", "G", "YE", "DZ", "I", "YI", "J", "LJ", "NJ", "C", "K", "I", "U", "DZ",
	"A", "B", "V", "G", "D", "E", "ZH", "Z", "I", "Y", "K", "L", "M", "N", "O", "P",
	"R", "S", "T", "U", "F", "KH", "TS", "CH", "SH", "SHCH", "", "Y", "", "E", "YU", "YA",
};

static_assert(sizeof(cyrillic_array)/sizeof(cyrillic_array[0]) == 0x30, "one text for each code");


//-------- Begin of function file_name_letters -----------//
//
void file_name_letters(char *dest, const char *s, size_t maxLen)
{
	const char *start = s;
	size_t destLen = 0;

	while( *s && destLen < maxLen )
	{
		unsigned code;
		char buf[2] = { *s, '\0' };
		const char *text = buf;
		int cutLen;
		int len = read_utf8_cut(s, &code, &cutLen);

		if( !len )
		{
			if( is_half_char(start, s, cutLen) )
				break;

			code = (unsigned char) *s;       // a name in ISO-8859-1
			len = 1;
		}
		s += len;

		if( code >= 0x450 && code < 0x460 )       // small letters
			code -= 0x50;
		else if( code >= 0x430 && code < 0x450 )
			code -= 0x20;

		if( code >= 0x400 && code < 0x430 )
			text = cyrillic_array[code-0x400];
		else if( code >= 0x80 )
			text = get_replacement(code, buf);

		for( ; *text && destLen < maxLen; text++ )
		{
			if( *text >= 'a' && *text <= 'z' )
				dest[destLen++] = *text - 'a' + 'A';
			else if( (*text >= 'A' && *text <= 'Z') || (*text >= '0' && *text <= '9') )
				dest[destLen++] = *text;
		}
	}
	dest[destLen] = '\0';
}
//---------- End of function file_name_letters ----------//


#ifdef ENABLE_NLS

//-------- Begin of function conv_text -----------//
//
void conv_text(iconv_t cd, const char *s, char *out)
{
	const char *start = s;
	size_t left = strlen(s);
	size_t outLeft = conv_text_size(left);

	iconv(cd, NULL, NULL, NULL, NULL);

	while( left > 0 )
	{
		// it goes on until the first character that it cannot convert
		if( iconv(cd, (char **) &s, &left, &out, &outLeft) != (size_t)-1 )
			break;

		unsigned code;
		int cutLen;
		int len = read_utf8_cut(s, &code, &cutLen);
		if( !len )
		{
			if( is_half_char(start, s, cutLen) )
				break;

			// It is not UTF-8. The names in the resource files and those that the
			// player types are in ISO-8859-1.
			code = (unsigned char) *s;
			len = 1;

			char letter[2] = { (char) (0xc0 | code >> 6), (char) (0x80 | (code & 0x3f)) };
			char *letterPtr = letter;
			size_t letterLeft = sizeof(letter);
			if( iconv(cd, &letterPtr, &letterLeft, &out, &outLeft) != (size_t)-1 )
				code = 0;          // done
		}
		s += len;
		left -= len;

		if( code )
		{
			char buf[2];
			const char *text = get_replacement(code, buf);
			size_t textLen = strlen(text);
			memcpy(out, text, textLen);
			out += textLen;
			outLeft -= textLen;
		}
	}
	*out = '\0';
}
//---------- End of function conv_text ----------//


//-------- Begin of function conv_char -----------//
//
unsigned conv_char(iconv_t cd, unsigned code)
{
	char buf[5], out[2];
	char *s = buf, *outPtr = out;
	size_t left = write_utf8(code, buf);
	size_t outLeft = sizeof(out);

	if( cd == (iconv_t)-1 )
		return code < 0x80 ? code : 0;

	iconv(cd, NULL, NULL, NULL, NULL);
	if( iconv(cd, &s, &left, &outPtr, &outLeft) == (size_t)-1 || outPtr != out+1 )
		return 0;
	return (unsigned char) out[0];
}
//---------- End of function conv_char ----------//

#endif
