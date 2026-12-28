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

//Filename    : MoCatalog.cpp
//Description : Reader of compiled translation catalogs (.mo files)

#ifdef ENABLE_NLS

#include <MoCatalog.h>
#include <gettext.h>
#include <algorithm>
#include <ctype.h>
#include <iconv.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const MoCatalog *current_catalog = NULL;


//----------- Define class PluralExpr ------------//
//
// Evaluates the C expression of the "Plural-Forms" header, for example
// "n%10==1 && n%100!=11 ? 0 : n%10>=2 && n%10<=4 && (n%100<10 || n%100>=20) ? 1 : 2"
//
class PluralExpr
{
public:
	PluralExpr(const char *exprStr, unsigned long n)
		: ptr(exprStr), n(n), depth(0), error_flag(0) {}

	// Returns 0 if the expression is not valid.
	int evaluate(unsigned long *result)
	{
		*result = conditional();
		return !error_flag && next_char() == '\0';
	}

private:
	enum { MAX_DEPTH = 100 };     // do not trust the file

	char next_char()
	{
		while( isspace((unsigned char)*ptr) )
			ptr++;
		return *ptr;
	}

	int accept(char c)
	{
		if( next_char() != c )
			return 0;
		ptr++;
		return 1;
	}

	unsigned long conditional()
	{
		if( ++depth > MAX_DEPTH )
			error_flag = 1;
		if( error_flag )
			return 0;

		unsigned long value = binary(1);
		if( accept('?') )
		{
			unsigned long value1 = conditional();
			if( !accept(':') )
				error_flag = 1;
			unsigned long value2 = conditional();
			value = value ? value1 : value2;
		}
		depth--;
		return value;
	}

	// All the binary operators whose priority is at least minPriority.
	unsigned long binary(int minPriority)
	{
		unsigned long a = unary();
		int len, priority;
		while( !error_flag && (priority = get_operator(&len)) >= minPriority )
		{
			char op = ptr[0];
			ptr += len;
			unsigned long b = binary(priority+1);
			switch( op )
			{
				case '|': a = a || b; break;
				case '&': a = a && b; break;
				case '=': a = a == b; break;
				case '!': a = a != b; break;
				case '<': a = len == 2 ? a <= b : a < b; break;
				case '>': a = len == 2 ? a >= b : a > b; break;
				case '+': a += b; break;
				case '-': a -= b; break;
				case '*': a *= b; break;
				case '/': a = b ? a / b : 0; break;
				case '%': a = b ? a % b : 0; break;
			}
		}
		return a;
	}

	unsigned long unary()
	{
		if( ++depth > MAX_DEPTH )
			error_flag = 1;
		if( error_flag )
			return 0;

		unsigned long value = 0;
		char c = next_char();
		if( accept('!') )
			value = !unary();
		else if( accept('n') )
			value = n;
		else if( accept('(') )
		{
			value = conditional();
			if( !accept(')') )
				error_flag = 1;
		}
		else if( c >= '0' && c <= '9' )
		{
			char *endPtr;
			value = strtoul(ptr, &endPtr, 10);
			ptr = endPtr;
		}
		else
			error_flag = 1;
		depth--;
		return value;
	}

	// Returns the priority of the operator at ptr, 0 if there is none.
	int get_operator(int *len)
	{
		static const struct { const char *str; int priority; } operator_array[] =
		{
			{"||",1}, {"&&",2}, {"==",3}, {"!=",3}, {"<=",4}, {">=",4}, {"<",4}, {">",4},
			{"+",5}, {"-",5}, {"*",6}, {"/",6}, {"%",6},
		};

		next_char();
		for( const auto &op : operator_array )
		{
			*len = strlen(op.str);
			if( !strncmp(ptr, op.str, *len) )
				return op.priority;
		}
		return 0;
	}

	const char    *ptr;
	unsigned long n;
	int           depth;
	int           error_flag;
};


//-------- Begin of function MoCatalog::MoCatalog -----------//
//
MoCatalog::MoCatalog()
{
	// what gettext uses when the catalog does not say anything
	plural_expr = "n != 1";
	plural_count = 2;
}
//---------- End of function MoCatalog::MoCatalog ----------//


//-------- Begin of function MoCatalog::get -----------//
//
const MoCatalog *MoCatalog::get(const char *fileName)
{
	static std::vector<MoCatalog*> &catalog_array = *new std::vector<MoCatalog*>;

	for( size_t i = 0; i < catalog_array.size(); i++ )
	{
		if( catalog_array[i]->file_name == fileName )
			return catalog_array[i];
	}

	MoCatalog *catalog = new MoCatalog;
	if( !catalog->load(fileName) )
	{
		delete catalog;
		return NULL;
	}
	catalog_array.push_back(catalog);
	return catalog;
}
//---------- End of function MoCatalog::get ----------//


//-------- Begin of function MoCatalog::set_current -----------//
//
void MoCatalog::set_current(const MoCatalog *catalog)
{
	current_catalog = catalog;
}
//---------- End of function MoCatalog::set_current ----------//


//-------- Begin of function MoCatalog::load -----------//
//
// The format is described in the manual of GNU gettext, "The Format of GNU MO
// Files". It can be in any byte order.
//
int MoCatalog::load(const char *fileName)
{
	FILE *file = fopen(fileName, "rb");
	if( !file )
		return 0;

	file_name = fileName;

	char buf[16384];
	size_t readLen;
	while( (readLen = fread(buf, 1, sizeof(buf), file)) > 0 )
		file_buf.insert(file_buf.end(), buf, buf+readLen);
	fclose(file);

	//------- read the numbers of the file -------//

	const size_t fileSize = file_buf.size();
	const unsigned char *data = (const unsigned char *) file_buf.data();
	int bigEndian;

	if( fileSize < 28 )
		return 0;
	if( !memcmp(data, "\xde\x12\x04\x95", 4) )
		bigEndian = 0;
	else if( !memcmp(data, "\x95\x04\x12\xde", 4) )
		bigEndian = 1;
	else
		return 0;

	auto number = [=](size_t pos) -> uint32_t
	{
		const unsigned char *p = data + pos;
		return bigEndian ?
			(uint32_t) p[0] << 24 | p[1] << 16 | p[2] << 8 | p[3] :
			(uint32_t) p[3] << 24 | p[2] << 16 | p[1] << 8 | p[0];
	};

	const uint32_t messageCount = number(8);
	const uint32_t idTable = number(12);
	const uint32_t textTable = number(16);

	if( number(4) >> 16 > 1 || messageCount > fileSize / 8 ||
		idTable > fileSize - messageCount * 8 || textTable > fileSize - messageCount * 8 )
	{
		return 0;
	}

	//------- find the messages -------//

	std::string charset;

	for( uint32_t i = 0; i < messageCount; i++ )
	{
		size_t idLen = number(idTable + i*8), idPos = number(idTable + i*8 + 4);
		size_t textLen = number(textTable + i*8), textPos = number(textTable + i*8 + 4);

		// both have to end with a null inside of the file
		if( idPos >= fileSize || idLen >= fileSize - idPos || file_buf[idPos+idLen] ||
			textPos >= fileSize || textLen >= fileSize - textPos || file_buf[textPos+textLen] )
		{
			return 0;
		}

		Message message = { &file_buf[idPos], &file_buf[textPos], textLen };
		if( message.id[0] )
			message_array.push_back(message);
		else
			read_header(message.text, &charset);
	}

	if( !std::is_sorted(message_array.begin(), message_array.end(), is_before) )
		std::sort(message_array.begin(), message_array.end(), is_before);

	return convert_to_utf8(charset.c_str());
}
//---------- End of function MoCatalog::load ----------//


//-------- Begin of function MoCatalog::read_header -----------//
//
// The header is the translation of the empty message.
//
void MoCatalog::read_header(const char *header, std::string *charset)
{
	const char *ptr = strstr(header, "charset=");
	if( ptr )
	{
		ptr += strlen("charset=");
		charset->assign(ptr, strcspn(ptr, " \t\r\n;"));
	}

	const char *countPtr = strstr(header, "nplurals=");
	const char *exprPtr = strstr(header, "plural=");
	if( countPtr && exprPtr )
	{
		exprPtr += strlen("plural=");
		unsigned long count = strtoul(countPtr + strlen("nplurals="), NULL, 10);
		std::string expr(exprPtr, strcspn(exprPtr, ";\r\n"));
		unsigned long result;
		if( count > 0 && PluralExpr(expr.c_str(), 1).evaluate(&result) )
		{
			plural_count = count;
			plural_expr = expr;
		}
	}
}
//---------- End of function MoCatalog::read_header ----------//


//-------- Begin of function MoCatalog::convert_to_utf8 -----------//
//
int MoCatalog::convert_to_utf8(const char *charset)
{
	if( !charset[0] || !strcmp(charset, "UTF-8") || !strcmp(charset, "utf-8") )
		return 1;

	iconv_t cd = iconv_open("UTF-8", charset);
	if( cd == (iconv_t)-1 )
		return 0;

	size_t textLen = 0;
	for( size_t i = 0; i < message_array.size(); i++ )
		textLen += message_array[i].text_len + 1;

	text_buf.resize(textLen * 4);    // the longest character of UTF-8
	char *out = text_buf.data();
	size_t outLeft = text_buf.size();
	size_t validCount = 0;

	for( size_t i = 0; i < message_array.size(); i++ )
	{
		Message message = message_array[i];
		char *in = (char *) message.text;
		size_t inLeft = message.text_len + 1;
		char *start = out;

		iconv(cd, NULL, NULL, NULL, NULL);
		if( iconv(cd, &in, &inLeft, &out, &outLeft) == (size_t)-1 )
			continue;            // this message stays in English

		message.text = start;
		message.text_len = out - start - 1;
		message_array[validCount++] = message;
	}
	message_array.resize(validCount);
	iconv_close(cd);
	return 1;
}
//---------- End of function MoCatalog::convert_to_utf8 ----------//


//-------- Begin of function MoCatalog::find -----------//
//
// The id of a message with plural is "singular\0plural", so it is found with
// the singular alone.
//
bool MoCatalog::is_before(const Message &a, const Message &b)
{
	return strcmp(a.id, b.id) < 0;
}

const MoCatalog::Message *MoCatalog::search(const char *msgId) const
{
	Message key = { msgId, NULL, 0 };
	auto it = std::lower_bound(message_array.begin(), message_array.end(), key, is_before);
	return it != message_array.end() && !strcmp(it->id, msgId) ? &*it : NULL;
}

const char *MoCatalog::find(const char *msgId) const
{
	const Message *message = search(msgId);
	return message ? message->text : NULL;
}

const char *MoCatalog::find_plural(const char *msgId, unsigned long n) const
{
	const Message *message = search(msgId);
	if( !message )
		return NULL;

	const char *text = message->text;
	for( unsigned long i = plural_form(n); i > 0; i-- )
	{
		text += strlen(text) + 1;
		if( text > message->text + message->text_len )     // that form is missing
			return message->text;
	}
	return text;
}

unsigned long MoCatalog::plural_form(unsigned long n) const
{
	unsigned long form;
	if( !PluralExpr(plural_expr.c_str(), n).evaluate(&form) || form >= plural_count )
		return 0;
	return form;
}
//---------- End of function MoCatalog::find ----------//


//-------- Begin of function translate_text -----------//
//
// These are gettext() and ngettext(), see gettext.h. When there is no
// translation they return the same pointer they were given: pgettext() needs it.
//
const char *translate_text(const char *msgId)
{
	const char *text = current_catalog ? current_catalog->find(msgId) : NULL;
	return text ? text : msgId;
}

const char *translate_plural(const char *msgId, const char *msgIdPlural, unsigned long n)
{
	const char *text = current_catalog ? current_catalog->find_plural(msgId, n) : NULL;
	return text ? text : n == 1 ? msgId : msgIdPlural;
}
//---------- End of function translate_text ----------//

#endif
