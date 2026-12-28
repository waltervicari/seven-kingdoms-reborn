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

//Filename    : CharConv.h
//Description : UTF-8 text, and its conversion to the codeset of a font

#ifndef __CHARCONV_H
#define __CHARCONV_H

#include <stddef.h>
#ifdef ENABLE_NLS
#include <iconv.h>
#endif

//--------- UTF-8 text ---------//
//
// What the player types is kept in UTF-8. The names in the resource files, and
// those in the configurations and saved games of 2.15.7 and before, are in
// ISO-8859-1.

// Returns the length of the UTF-8 character at s, or 0 if it is not one.
int read_utf8(const char *s, unsigned *code);

// Writes a character and a '\0', 5 bytes at most, and returns its length.
int write_utf8(unsigned code, char *out);

// Copies at most maxLen bytes, plus the '\0', without cutting a character.
void copy_utf8(char *dest, const char *s, size_t maxLen);

// Converts s to UTF-8, if it is in ISO-8859-1. It keeps at most maxLen bytes.
void latin_to_utf8(char *s, size_t maxLen);

// The code of the first letter or number of a text, in lower case, or 0 if it
// starts with something else. SDL uses the same codes for the keys.
unsigned first_letter(const char *s);

// The letters and numbers of a name, to name a file with them: at most maxLen
// capital letters, without accents, and the Cyrillic ones as they sound.
void file_name_letters(char *dest, const char *s, size_t maxLen);

#ifdef ENABLE_NLS

//--------- Conversion ---------//

// The size of the buffer that conv_text() needs for a text of len bytes.
inline size_t conv_text_size(size_t len)
{
	return len*3 + 1;
}

// Converts s with cd, which has to be an iconv from UTF-8 to a codeset of one
// byte. A character that does not exist in the codeset is written with others
// that look like it, or as '?'.
//
// It is like the //TRANSLIT of iconv, but that one depends on the system: with
// the GNU C library and LC_ALL=C all of them are '?'.
void conv_text(iconv_t cd, const char *s, char *out);

// The byte of a character in the codeset of cd, or 0 if it does not have it.
unsigned conv_char(iconv_t cd, unsigned code);

#endif
#endif
