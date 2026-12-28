/*
 * Seven Kingdoms: Ancient Adversaries
 *
 * Copyright 2018 Jesse Allen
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

//Filename    : LocaleRes.cpp
//Description : Locale Resources

#include <stdlib.h>
#include <string>

#include <ALL.h>
#include <CharConv.h>
#include <MoCatalog.h>
#include <ODB.h>
#include <OSYS.h>
#include <SimFront.h>
#include <LocaleRes.h>
#include "gettext.h"


//------------- End of function Constructor -------//
//
LocaleRes::LocaleRes()
{
	strcpy(language, "en");
	fontset[0] = 0;
	strcpy(codeset, "ISO-8859-1");
	init_flag = 0;
#ifdef ENABLE_NLS
	cd = (iconv_t)-1;
	cd_latin = (iconv_t)-1;
#endif
	out_buf = NULL;
	out_buf_size = 0;
}
//------------- End of function Constructor -------//


//----------- Begin of function Destructor -------//
//
LocaleRes::~LocaleRes()
{
	deinit();
}
//------------- End of function Destructor -------//


//-------- Begin of function LocaleRes::init -----------//
//
// Choose the first language that has a catalog among:
//
// 1. SKMESSAGES
// 2. the settings of the system, see set_system_language()
// 3. English
//
// After this, main() uses the one that the player chose in the game, see
// LanguageMenu::load_choice(), or else the "locale" of config.txt, so both go
// before all of these.
//
// It never calls setlocale(): neither the numbers nor the simulation can depend
// on the language, and the system may not have that locale installed.
//
#define INIT_BUF_SIZE 2048
void LocaleRes::init()
{
#ifdef ENABLE_NLS
	out_buf_size = INIT_BUF_SIZE;
	out_buf = mem_add(out_buf_size);

	// for the fonts that are the same in all the languages
	cd_latin = iconv_open("ISO-8859-1", "UTF-8");

	if( !set_language(getenv("SKMESSAGES")) && !set_system_language() )
		set_language("en");
#endif

	init_flag = 1;
}
//---------- End of function LocaleRes::init ----------//


//----------- Start of function LocaleRes::deinit ---------//
//
void LocaleRes::deinit()
{
	if( !init_flag )
		return;
#ifdef ENABLE_NLS
	if( cd != (iconv_t)-1 )
		iconv_close(cd);
	if( cd_latin != (iconv_t)-1 )
		iconv_close(cd_latin);
	cd = (iconv_t)-1;
	cd_latin = (iconv_t)-1;
#endif
	if( out_buf )
		mem_del(out_buf);
	out_buf = NULL;
	out_buf_size = 0;
	init_flag = 0;
}
//------------- End of function LocaleRes::deinit ---------//


#ifdef ENABLE_NLS
//-------- Begin of static function get_language_code -----------//
//
// Get the code that names the directory of the catalog: "es_AR" from
// "es_AR.UTF-8", "pt_BR" from "pt-br" and "en" from "C". It is empty if the
// locale is not valid.
//
static void get_language_code(const char *locale, char *code)
{
	int len = strcspn(locale, ".@");
	int isCountry = 0;
	int i;

	code[0] = 0;
	if( len > LocaleRes::LANGUAGE_LEN )
		return;

	for( i = 0; i < len; i++ )
	{
		char c = locale[i];
		if( c == '-' || c == '_' )
		{
			c = '_';
			isCountry = 1;
		}
		else if( c >= 'A' && c <= 'Z' )
			c += isCountry ? 0 : 'a'-'A';
		else if( c >= 'a' && c <= 'z' )
			c -= isCountry ? 'a'-'A' : 0;
		else
		{
			code[0] = 0;        // it is going to be part of a path
			return;
		}
		code[i] = c;
	}
	code[i] = 0;

	if( !strcmp(code, "c") || !strcmp(code, "posix") )
		strcpy(code, "en");
}
//---------- End of static function get_language_code ----------//


static const MoCatalog *find_catalog(const char *localeDir, const char *code)
{
	if( !localeDir )
		return NULL;

	std::string fileName = std::string(localeDir) + "/" + code + "/LC_MESSAGES/" PACKAGE ".mo";
	return MoCatalog::get(fileName.c_str());
}
#endif


//-------- Begin of function LocaleRes::set_language -----------//
//
// Change the language: the catalog, the codeset and, if there is a screen, the fonts. It can be called
// at any moment and as many times as needed. The pointers to translated texts
// are still valid after it, but they are in the language they had.
//
// <const char*> locale = "es", "pt_BR", "es_AR.UTF-8"...
//                        If there is no catalog for the country, that of the
//                        language is used. "C" and "en" are always available.
//
// Return : 1 - done, see the language in use in LocaleRes::language
//          0 - there is no such language, nothing has changed
//
// It redraws the game, but the menus have to redraw themselves.
//
int LocaleRes::set_language(const char *locale)
{
#ifdef ENABLE_NLS
	char code[LANGUAGE_LEN+1];

	if( !locale )
		return 0;
	get_language_code(locale, code);
	if( !code[0] )
		return 0;

	//------- find the catalog -------//

	const char *localeDir = get_locale_dir();
	const MoCatalog *catalog = NULL;

	while( 1 )
	{
		catalog = find_catalog(localeDir, code);

		char *country = strchr(code, '_');
		if( catalog || !country )
			break;
		*country = 0;
	}

	if( !catalog && strcmp(code, "en") )    // the texts of the game are in English
		return 0;

	//------ find the codeset and the fonts ------//

	LocaleRec *localeRec;
	String localeDbName;
	localeDbName = DIR_RES;
	localeDbName += "LOCALE.RES";
	Database localeDbObj(localeDbName, 1);
	Database *dbLocale = &localeDbObj;

	short locale_count = (short) dbLocale->rec_count();

	// the languages without a record use the original fonts
	fontset[0] = 0;
	strcpy(codeset, "ISO-8859-1");

	for( int i=0 ; i<locale_count ; i++ )
	{
		char lang[LocaleRec::LANG_LEN+1];

		localeRec = (LocaleRec*) dbLocale->read(i+1);

		misc.rtrim_fld( lang, localeRec->lang, localeRec->LANG_LEN );
		if( !misc.str_icmpx(code, lang) )
			continue;

		misc.rtrim_fld( fontset, localeRec->fontset, localeRec->FONTSET_LEN );
		misc.rtrim_fld( codeset, localeRec->codeset, localeRec->CODESET_LEN );
		break;
	}

	//------- change the language -------//

	strcpy(language, code);
	MoCatalog::set_current(catalog);

	if( cd != (iconv_t)-1 )
		iconv_close(cd);
	cd = iconv_open(codeset, "UTF-8");

	sim_front->language_changed();
	return 1;
#else
	return 0;
#endif
}
//---------- End of function LocaleRes::set_language ----------//


//-------- Begin of function LocaleRes::has_language -----------//
//
// Whether set_language() can set exactly this code, "es" or "pt_BR".
//
int LocaleRes::has_language(const char *code)
{
#ifdef ENABLE_NLS
	return !strcmp(code, "en") || find_catalog(get_locale_dir(), code);
#else
	return 0;
#endif
}
//---------- End of function LocaleRes::has_language ----------//


//-------- Begin of function LocaleRes::thousand_separator -----------//
//
// What goes between the thousands of a number in the current language, in UTF-8.
// It is only for the texts that the player sees: see Misc::format().
//
const char *LocaleRes::thousand_separator()
{
	static char separator[8];

	// TRANSLATORS: One thousand, as numbers are written in this language: all the numbers of the game take from here what is between the 1 and the zeros. It can be "1.000", "1000" or "1 000", this one with a hard space (U+00A0), so that a number is never split between two lines.
	const char *thousand = pgettext("Number", "1,000");
	int len = strlen(thousand)-4;

	if( len < 0 || len >= (int) sizeof(separator) || thousand[0] != '1' || strcmp(thousand+1+len, "000") )
		return ",";

	memcpy(separator, thousand+1, len);
	separator[len] = 0;
	return separator;
}
//---------- End of function LocaleRes::thousand_separator ----------//


//-------- Begin of function LocaleRes::set_system_language -----------//
//
// Use the same variables as gettext, but the locale does not have to be
// installed. LANGUAGE is a list like "es_AR:pt", and it is ignored if the
// locale is "C".
//
// Windows does not have these variables, although the player can set them. If there
// is none of them, use what the settings of the system say, see set_sdl_language().
//
int LocaleRes::set_system_language()
{
	const char *locale = getenv("LC_ALL");
	if( !locale || !locale[0] )
		locale = getenv("LC_MESSAGES");
	if( !locale || !locale[0] )
		locale = getenv("LANG");
	if( !locale )
		locale = "";

	int isC = !strcmp(locale, "C") || !strncmp(locale, "C.", 2) || !strcmp(locale, "POSIX");
	const char *list = getenv("LANGUAGE");
	while( list && list[0] && !isC )
	{
		int len = strcspn(list, ":");
		if( set_language(std::string(list, len).c_str()) )
			return 1;
		list += len;
		list += *list == ':';
	}

	if( !locale[0] && (!getenv("LANGUAGE") || !getenv("LANGUAGE")[0]) )
		return set_sdl_language();

	return set_language(locale);
}
//---------- End of function LocaleRes::set_system_language ----------//


#ifdef ENABLE_NLS
//-------- Begin of function LocaleRes::conv_str -----------//
//
// Convert a text to the codeset of a font. The result is in a buffer that the
// next call reuses.
//
const char *LocaleRes::conv_str(iconv_t cd, const char *s)
{
	if( cd == (iconv_t)-1 )
		return s;

	// Font::count_line() goes on with the text that is already converted
	if( s >= out_buf && s < out_buf + out_buf_size )
		return s;

	// ASCII is the same in all the codesets
	const char *p = s;
	while( *p && !(*p & 0x80) )
		p++;
	if( !*p )
		return s;

	size_t size = conv_text_size(strlen(s));
	if( size > out_buf_size )
	{
		out_buf_size = size;
		out_buf = mem_resize(out_buf, out_buf_size);
	}
	conv_text(cd, s, out_buf);
	return out_buf;
}
//---------- End of function LocaleRes::conv_str ----------//
#endif


//-------- Begin of function LocaleRes::get_locale_dir -----------//
//
const char *LocaleRes::get_locale_dir()
{
	if( misc.is_file_exist("locale") )
		return "locale";
	if( misc.is_file_exist(getenv("SKLOCALE")) )
		return getenv("SKLOCALE");
#ifdef USE_FHS
	if( misc.is_file_exist(LOCALE_DIR) )
		return LOCALE_DIR;
#endif
	return NULL;
}
//---------- End of function LocaleRes::get_locale_dir ----------//
