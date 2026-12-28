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

//Filename    : catalogo.cpp
//Description : Runs the catalog reader and the text conversion of the game alone
//
// Compiled and used by probar_idiomas.py. It reads orders from the standard
// input and writes one answer for each. All the fields end with a null.
//
//   catalogo <file>                 1 if it is valid, and it becomes the current one
//   texto <msgid>                   _()
//   plural <msgid> <plural> <n>     ngettext()
//   contexto <msgctxt> <msgid>      pgettext()
//   plural-contexto <msgctxt> <msgid> <plural> <n>
//   literales <n>                   the macros that only accept literals
//   letras <codeset> <text>         what the fonts of that codeset draw
//   letra <codeset> <n>             the byte of the character n, or 0
//   primera <text>                  the key that answers a button with that text
//   ida-y-vuelta <n>                write_utf8() and read_utf8()
//   copiar <max> <text>             copy_utf8()
//   latin <max> <text>              latin_to_utf8()
//   archivo <max> <text>            file_name_letters()
//   elegir <preferred> <codes>      choose_language(), both are lists with commas, "es_AR,en" and "en,es"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <string>
#include <vector>
#include <CharConv.h>
#include <MoCatalog.h>
#include <SystemLanguage.h>
#include <gettext.h>

static std::string read_field()
{
	std::string field;
	int c;
	while( (c = getchar()) != EOF && c )
		field += (char) c;
	return field;
}

static void answer(const std::string &text)
{
	fwrite(text.c_str(), 1, text.size()+1, stdout);
}

static std::vector<std::string> split(const std::string &text, char separator)
{
	std::vector<std::string> parts(1);
	for( char c : text )
	{
		if( c == separator )
			parts.push_back("");
		else
			parts.back() += c;
	}
	return parts;
}

int main()
{
	while( 1 )
	{
		std::string order = read_field();
		if( order.empty() )
			return 0;

		if( order == "catalogo" )
		{
			const MoCatalog *catalog = MoCatalog::get(read_field().c_str());
			MoCatalog::set_current(catalog);
			answer(catalog ? "1" : "0");
		}
		else if( order == "texto" )
		{
			answer(_(read_field().c_str()));
		}
		else if( order == "plural" )
		{
			std::string id = read_field(), plural = read_field();
			answer(ngettext(id.c_str(), plural.c_str(), strtoul(read_field().c_str(), NULL, 10)));
		}
		else if( order == "contexto" )
		{
			std::string context = read_field(), id = read_field();
			answer(pgettext_expr(context.c_str(), id.c_str()));
		}
		else if( order == "plural-contexto" )
		{
			std::string context = read_field(), id = read_field(), plural = read_field();
			answer(npgettext_expr(context.c_str(), id.c_str(), plural.c_str(),
				strtoul(read_field().c_str(), NULL, 10)));
		}
		else if( order == "literales" )
		{
			unsigned long n = strtoul(read_field().c_str(), NULL, 10);
			answer(std::string(_("house")) + "|" + ngettext("%d house", "%d houses", n) + "|" +
				pgettext("Verb", "house") + "|" + pgettext("Missing", "house") + "|" +
				npgettext("Verb", "%d house", "%d houses", n) + "|" + N_("house"));
		}
		else if( order == "letras" )
		{
			std::string codeset = read_field(), text = read_field();
			iconv_t cd = iconv_open(codeset.c_str(), "UTF-8");
			// a buffer of the exact size, so that the sanitizer sees any overflow
			std::vector<char> buf(conv_text_size(text.size()));
			conv_text(cd, text.c_str(), buf.data());
			iconv_close(cd);
			answer(buf.data());
		}
		else if( order == "letra" )
		{
			iconv_t cd = iconv_open(read_field().c_str(), "UTF-8");
			answer(std::to_string(conv_char(cd, strtoul(read_field().c_str(), NULL, 10))));
			iconv_close(cd);
		}
		else if( order == "primera" )
		{
			answer(std::to_string(first_letter(read_field().c_str())));
		}
		else if( order == "ida-y-vuelta" )
		{
			unsigned code;
			char buf[5];
			int len = write_utf8(strtoul(read_field().c_str(), NULL, 10), buf);
			answer(std::string(buf) + "|" + std::to_string(read_utf8(buf, &code) == len ? code : 0));
		}
		else if( order == "copiar" || order == "latin" || order == "archivo" )
		{
			size_t maxLen = strtoul(read_field().c_str(), NULL, 10);
			std::string text = read_field();
			std::vector<char> buf(maxLen+1);
			if( order == "copiar" )
				copy_utf8(buf.data(), text.c_str(), maxLen);
			else if( order == "archivo" )
				file_name_letters(buf.data(), text.c_str(), maxLen);
			else
			{
				strcpy(buf.data(), text.c_str());
				latin_to_utf8(buf.data(), maxLen);
			}
			answer(buf.data());
		}
		else if( order == "elegir" )
		{
			std::vector<std::string> preferred = split(read_field(), ','), codes = split(read_field(), ',');
			std::vector<const char *> languages, countries, available;
			for( std::string &p : preferred )
			{
				size_t len = p.find('_');        // as SDL does: only the first one, and no country is NULL
				if( len != std::string::npos )
					p[len] = 0;
				languages.push_back(p.c_str());
				countries.push_back(len != std::string::npos ? p.c_str()+len+1 : NULL);
			}
			for( const std::string &c : codes )
				available.push_back(c.c_str());
			const char *code = choose_language(languages.data(), countries.data(), languages.size(),
				available.data(), available.size());
			answer(code ? code : "ninguno");
		}
		else
		{
			fprintf(stderr, "unknown order: %s\n", order.c_str());
			return 1;
		}
	}
}
