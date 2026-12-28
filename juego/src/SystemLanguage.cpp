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

//Filename    : SystemLanguage.cpp
//Description : Choose one of the languages of the game from the ones the system prefers

#include <SystemLanguage.h>
#include <string.h>


// Compare the first len letters without taking into account the case, and never the locale of the system.
static int is_same(const char* a, const char* b, size_t len)
{
	for( size_t i=0 ; i<len ; i++ )
	{
		char c = a[i], d = b[i];

		if( c >= 'A' && c <= 'Z' )
			c += 'a'-'A';
		if( d >= 'A' && d <= 'Z' )
			d += 'a'-'A';
		if( c != d )
			return 0;
	}
	return 1;
}


//--------- Begin of function choose_language ---------//
//
const char* choose_language(const char* const* languageArray, const char* const* countryArray, int count,
	const char* const* codeArray, int codeCount)
{
	enum { NO_MATCH, OTHER_COUNTRY, NO_COUNTRY, SAME_COUNTRY };

	for( int i=0 ; i<count ; i++ )
	{
		if( !languageArray[i] || !languageArray[i][0] )
			continue;

		const char* country = countryArray[i] ? countryArray[i] : "";
		const char* best = NULL;
		int bestMatch = NO_MATCH;

		for( int j=0 ; j<codeCount ; j++ )
		{
			const char* code = codeArray[j];
			size_t len = strcspn(code, "_");
			int match = NO_COUNTRY;

			if( strlen(languageArray[i]) != len || !is_same(languageArray[i], code, len) )
				continue;

			if( code[len] )
			{
				code += len+1;
				match = strlen(country)==strlen(code) && is_same(country, code, strlen(code)) ? SAME_COUNTRY : OTHER_COUNTRY;
			}

			if( match > bestMatch )
			{
				best = codeArray[j];
				bestMatch = match;
			}
		}

		if( best )
			return best;
	}
	return NULL;
}
//---------- End of function choose_language ----------//
