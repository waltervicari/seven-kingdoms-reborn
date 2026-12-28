/*
 * Seven Kingdoms: Ancient Adversaries
 *
 * Copyright 1997,1998 Enlight Software Ltd.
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

//Filename    : SysSDL.cpp
//Description : What the game asks the system for, through SDL

// The clock, the folder of the player, the language of the system and a dialog. The
// simulation needs them also without a screen: the library of the 3D front is linked
// without SDL and has its own (frente3d/puente/sim/aislar.cpp).

#include <stdarg.h>
#include <stdio.h>
#include <string.h>

#include <SDL.h>
#include <ALL.h>
#include <LanguageMenu.h>
#include <LocaleRes.h>
#include <OMISC.h>
#include <OSYS.h>
#include <SystemLanguage.h>


//------- Begin of function Misc::get_time ---------//
//
unsigned long Misc::get_time()
{
	return SDL_GetTicks();
}
//---------- End of function Misc::get_time ---------//


//-------- Begin of function Sys::set_pref_dir --------//
//
// Set dir_config to the folder for the files of the player. Guaranteed to end with a path
// separator. It is empty if there is no home directory, or it cannot be written.
//
void Sys::set_pref_dir()
{
   char *home = SDL_GetPrefPath(CONFIG_ORGANIZATION_NAME, CONFIG_APPLICATION_NAME);

   dir_config[0] = 0;
   if( home )
   {
      strcpy(dir_config, home);
      SDL_free(home);
   }
}
//------- End of function Sys::set_pref_dir -----------//


//-------- Begin of static function has_screen ----------//
//
// SDL can choose a driver that only draws in memory. Then there is nobody to
// close a dialog, and trying to open it crashes inside SDL.
//
static int has_screen()
{
   const char* driver = SDL_GetCurrentVideoDriver();

   return driver && strcmp(driver, "offscreen") && strcmp(driver, "dummy")
      && strcmp(driver, "evdev") && strcmp(driver, "KMSDRM");
}
//----------- End of static function has_screen ----------//


//-------- Begin of function Sys::show_error_dialog ----------//
//
// Show SDL error dialog that does not depend on video init. This is a blocking
// routine, and never should be used after Sys::init.
//
void Sys::show_error_dialog(const char *formatStr, ...)
{
   enum { RESULT_STR_LEN=200 };

   static char resultStr[RESULT_STR_LEN+1];

   va_list argPtr;

   va_start( argPtr, formatStr );
   vsnprintf( resultStr, RESULT_STR_LEN, formatStr, argPtr );
   va_end( argPtr );

   fprintf( stderr, "%s\n", resultStr );

   deinit_directx(); // in case vga is full screen, destroy game window to ensure dialog is visible

   if( SDL_InitSubSystem(SDL_INIT_VIDEO) )
      return;
   if( has_screen() )
      SDL_ShowSimpleMessageBox( SDL_MESSAGEBOX_ERROR, "Seven Kingdoms", resultStr, NULL );
   SDL_QuitSubSystem(SDL_INIT_VIDEO);
}
//----------- End of function Sys::show_error_dialog ----------//


//-------- Begin of function LocaleRes::set_sdl_language -----------//
//
// Use the languages that the player has in the settings of Windows. In Linux
// SDL only looks at LANG and LANGUAGE, so there it doesn't find any.
//
int LocaleRes::set_sdl_language()
{
#if defined(ENABLE_NLS) && SDL_VERSION_ATLEAST(2, 0, 14)
	enum { MAX_PREFERRED=32 };
	const char *languageArray[MAX_PREFERRED], *countryArray[MAX_PREFERRED], *codeArray[LanguageMenu::LANGUAGE_COUNT];
	int count = 0, codeCount = 0;

	SDL_Locale *preferred = SDL_GetPreferredLocales();
	if( !preferred )
		return 0;

	for( ; count < MAX_PREFERRED && preferred[count].language; count++ )
	{
		languageArray[count] = preferred[count].language;
		countryArray[count] = preferred[count].country;
	}
	for( int i = 0; i < LanguageMenu::LANGUAGE_COUNT; i++ )
	{
		if( has_language(LanguageMenu::code(i)) )
			codeArray[codeCount++] = LanguageMenu::code(i);
	}

	int rc = set_language(choose_language(languageArray, countryArray, count, codeArray, codeCount));
	SDL_free(preferred);
	return rc;
#else
	return 0;
#endif
}
//---------- End of function LocaleRes::set_sdl_language ----------//
