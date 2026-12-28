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

//Filename    : MoCatalog.h
//Description : Reader of compiled translation catalogs (.mo files)

#ifndef __MOCATALOG_H
#define __MOCATALOG_H

#ifdef ENABLE_NLS

#include <stdint.h>
#include <string>
#include <vector>

// The game reads the catalogs by itself instead of using the gettext of the C
// library, which only translates when the system has that locale installed and
// lets LANGUAGE override any choice made in the game.
//
// This module does not depend on the rest of the game, see pruebas/idiomas.
class MoCatalog
{
public:
	// Read a catalog, or return the one already read from the same file. Returns
	// NULL if there is not a valid catalog. They are never freed: the game keeps
	// pointers to translated texts, and there is only one catalog per language.
	static const MoCatalog *get(const char *fileName);

	// Set the catalog of _(), ngettext() and pgettext(). NULL is English.
	static void set_current(const MoCatalog *catalog);

	// Both return UTF-8, or NULL if the message is not translated. A message with
	// context is searched as gettext does: context, '\004' and message.
	const char *find(const char *msgId) const;
	const char *find_plural(const char *msgId, unsigned long n) const;

	// The number of the plural form for n, between 0 and plural_count-1.
	unsigned long plural_form(unsigned long n) const;

private:
	struct Message
	{
		const char *id;
		const char *text;    // all the plural forms, one after another
		size_t      text_len;
	};

	MoCatalog();

	int load(const char *fileName);
	void read_header(const char *header, std::string *charset);
	int convert_to_utf8(const char *charset);
	const Message *search(const char *msgId) const;

	static bool is_before(const Message &a, const Message &b);

	std::string          file_name;
	std::vector<char>    file_buf;
	std::vector<char>    text_buf;        // only when the file is not in UTF-8
	std::vector<Message> message_array;   // sorted by id
	std::string          plural_expr;
	unsigned long        plural_count;
};

#endif
#endif
