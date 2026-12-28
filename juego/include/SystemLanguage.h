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

//Filename    : SystemLanguage.h
//Description : Choose one of the languages of the game from the ones the system prefers

#ifndef __SYSTEMLANGUAGE_H
#define __SYSTEMLANGUAGE_H

// Return the element of codeArray, codes like "es" or "pt_BR", that is best for a player whose
// system prefers these languages, the first one being the favorite. NULL if there is none.
//
// languageArray[i] is "es" and countryArray[i] is "AR", or NULL or "" if the system doesn't say. For each
// one it looks for the same country, then for the language without a country ("es_AR", "es_419" and "es"
// are "es"), and then for any other country, as Portuguese only is "pt_BR".
//
// This module does not depend on the rest of the game, see pruebas/idiomas.
const char* choose_language(const char* const* languageArray, const char* const* countryArray, int count,
	const char* const* codeArray, int codeCount);

#endif
