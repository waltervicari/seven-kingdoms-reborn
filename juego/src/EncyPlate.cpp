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

//Filename    : LabelText.h
//Filename    : EncyPlate.cpp
//Description : Draw the texts of the encyclopedia over its pictures

#include <EncyPlate.h>
#include <LabelText.h>
#include <OENCYTXT.h>
#include <gettext.h>
#include <string.h>

//---------- Define struct EncyBox -----------//

struct EncyBox				// inside the plate, with the space for the glow
{
	short		x1, y1, x2, y2;
	char		align;		// LABEL_LEFT...
	char		style_id;
};

//---------- Define struct EncyPlace -----------//

// Where the texts go in each plate: where they were painted, with the space that the
// picture leaves around for longer translations. The second box is for the combat sheet,
// or for the last paragraph if the plate has none.

struct EncyPlace
{
	char		class_id;
	const char*	name;
	EncyBox		prose;
	EncyBox		other;		// x2=0 if there is none
};

static const EncyPlace ency_place_array[] =
{
	{ ENCY_PEOPLES, "CHINESE",
		{  19, 20, 188,318, LABEL_LEFT, LABEL_PROSE },
		{ 373,378, 600,534, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_PEOPLES, "EGYPTIAN",
		{  30, 27, 268,130, LABEL_LEFT, LABEL_PROSE },
		{ 378,289, 600,551, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_PEOPLES, "GREEK",
		{  10, 16, 240,191, LABEL_CENTER, LABEL_PROSE },
		{  11,356, 238,512, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_PEOPLES, "JAPANESE",
		{  34, 33, 215,207, LABEL_LEFT, LABEL_PROSE_WHITE },
		{ 370,188, 600,350, LABEL_LEFT, LABEL_PROSE_WHITE } },
	{ ENCY_PEOPLES, "MAYA",
		{  18, 14, 286,126, LABEL_LEFT, LABEL_PROSE },
		{  18,436, 246,532, LABEL_LEFT, LABEL_PROSE_WHITE } },
	{ ENCY_PEOPLES, "INDIAN",
		{ 384, 18, 602,140, LABEL_RIGHT, LABEL_PROSE },
		{  16,380, 236,548, LABEL_LEFT, LABEL_PROSE_WHITE } },
	{ ENCY_PEOPLES, "NORMAN",
		{  19, 14, 254,196, LABEL_LEFT, LABEL_PROSE_WHITE },
		{ 390,312, 602,560, LABEL_LEFT, LABEL_PROSE_WHITE } },
	{ ENCY_PEOPLES, "PERSIAN",
		{  24, 14, 250,262, LABEL_LEFT, LABEL_PROSE },
		{  24,360, 262,524, LABEL_LEFT, LABEL_PROSE_WHITE } },
	{ ENCY_PEOPLES, "VIKING",
		{  16,  8, 304,150, LABEL_LEFT, LABEL_PROSE },
		{  14,312, 206,544, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_PEOPLES, "ZULU",
		{ 412,  8, 608,166, LABEL_RIGHT, LABEL_PROSE },
		{  27,301, 295,546, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_WEAPONS, "CATAPULT",
		{  26, 28, 604,142, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_WEAPONS, "BALLISTA",
		{  26, 17, 604,108, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_WEAPONS, "CANNON",
		{  26, 10, 604,151, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_WEAPONS, "EXPCART",
		{  26,  8, 604,142, LABEL_LEFT, LABEL_PROSE },
		{  26,501, 604,564, LABEL_LEFT, LABEL_PROSE_WHITE } },
	{ ENCY_WEAPONS, "FLAMETHR",
		{  26, 12, 604,126, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_WEAPONS, "F_BALLIS",
		{  14, 16, 600,203, LABEL_CENTER, LABEL_PROSE } },
	{ ENCY_SHIPS, "VESSEL",
		{  26, 14, 604,128, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_SHIPS, "TRANSPOR",
		{  26, 21, 604,204, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_SHIPS, "CARAVEL",
		{  26, 32, 604,123, LABEL_LEFT, LABEL_PROSE },
		{  26,498, 604,556, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_SHIPS, "GALLEON",
		{  26, 14, 604,104, LABEL_LEFT, LABEL_PROSE },
		{  26,505, 604,565, LABEL_LEFT, LABEL_PROSE_WHITE } },
	{ ENCY_STRUCTURES, "FORT",
		{  26, 43, 604,111, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_STRUCTURES, "FACTORY",
		{  26, 10, 604,101, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_STRUCTURES, "WARFACT",
		{  25, 14, 604,104, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_STRUCTURES, "MARKET",
		{  26, 23, 604,114, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_STRUCTURES, "MINE",
		{  26,  9, 604, 99, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_STRUCTURES, "INN",
		{  26,477, 604,564, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_STRUCTURES, "SCIENCE",
		{  26, 17, 604, 84, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_STRUCTURES, "HARBOR",
		{  19, 41, 604,154, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_SEATS, "CHINESE",
		{  26, 25, 610, 92, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_SEATS, "EGYPTIAN",
		{  90,476, 524,564, LABEL_CENTER, LABEL_PROSE } },
	{ ENCY_SEATS, "GREEK",
		{  26, 22, 610, 89, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_SEATS, "JAPANESE",
		{  26, 26, 610, 93, LABEL_LEFT, LABEL_PROSE_WHITE } },
	{ ENCY_SEATS, "MAYA",
		{  26, 32, 610, 99, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_SEATS, "INDIAN",
		{  96, 30, 518,120, LABEL_CENTER, LABEL_PROSE_WHITE } },
	{ ENCY_SEATS, "NORMAN",
		{  26, 18, 610, 86, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_SEATS, "PERSIAN",
		{  26, 25, 610, 92, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_SEATS, "VIKING",
		{  26, 20, 610, 88, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_SEATS, "ZULU",
		{  96, 26, 518,117, LABEL_CENTER, LABEL_PROSE } },
	{ ENCY_GODS, "CHINESE",
		{  26,457, 604,566, LABEL_LEFT, LABEL_PROSE_WHITE } },
	{ ENCY_GODS, "GREEK",
		{  26,409, 604,565, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_GODS, "PERSIAN",
		{  26,501, 604,565, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_GODS, "NORMAN",
		{  26,  8, 604, 97, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_GODS, "JAPANESE",
		{  24, 24, 366,182, LABEL_LEFT, LABEL_PROSE_WHITE } },
	{ ENCY_GODS, "MAYA",
		{  26, 16, 604, 84, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_GODS, "VIKING",
		{  26,492, 604,556, LABEL_LEFT, LABEL_PROSE_WHITE } },
	{ ENCY_GODS, "EGYPTIAN",
		{  22, 20, 254,150, LABEL_LEFT, LABEL_PROSE } },
	{ ENCY_GODS, "ZULU",
		{  76, 20, 540, 92, LABEL_CENTER, LABEL_PROSE_WHITE } },
	{ ENCY_GODS, "INDIAN",
		{  16, 14, 404,149, LABEL_LEFT, LABEL_PROSE_WHITE } },
	{ ENCY_FRYHTANS, "HOBGLOB",
		{  14,471, 600,557, LABEL_CENTER, LABEL_PROSE_WHITE } },
	{ ENCY_FRYHTANS, "SKELETON",
		{  14,445, 600,556, LABEL_CENTER, LABEL_PROSE_WHITE } },
	{ ENCY_FRYHTANS, "GREMJERM",
		{  14,  8, 600, 95, LABEL_CENTER, LABEL_PROSE } },
	{ ENCY_FRYHTANS, "GNOLL",
		{  14,462, 600,548, LABEL_CENTER, LABEL_PROSE } },
	{ ENCY_FRYHTANS, "GIANTET",
		{  14,455, 600,568, LABEL_CENTER, LABEL_PROSE } },
	{ ENCY_FRYHTANS, "HEADLESS",
		{  14,  8, 600, 92, LABEL_CENTER, LABEL_PROSE_WHITE } },
	{ ENCY_FRYHTANS, "GOBLIN",
		{  14,  8, 600, 97, LABEL_CENTER, LABEL_PROSE } },
	{ ENCY_FRYHTANS, "MAN",
		{  14,  8, 600, 88, LABEL_CENTER, LABEL_PROSE } },
	{ ENCY_FRYHTANS, "GITH",
		{  14,444, 600,548, LABEL_CENTER, LABEL_PROSE_WHITE } },
	{ ENCY_FRYHTANS, "LYW",
		{  14,476, 600,562, LABEL_CENTER, LABEL_PROSE_WHITE } },
	{ ENCY_FRYHTANS, "ROCKMAN",
		{  14,439, 600,549, LABEL_CENTER, LABEL_PROSE_WHITE } },
	{ ENCY_FRYHTANS, "LIZARD",
		{  14,457, 600,566, LABEL_CENTER, LABEL_PROSE_WHITE } },
	{ ENCY_FRYHTANS, "FIREKIN",
		{  14,  8, 600, 95, LABEL_CENTER, LABEL_PROSE } },
};

static const int ency_place_array_size = sizeof(ency_place_array) / sizeof(ency_place_array[0]);

//------- The frame -------//

enum { FRAME_FIRST_COLOR=232,		// the colors of the frame are the same in all the palettes,
       FRAME_LAST_COLOR=254 };		// so that it can stay when the plate changes

enum { BUTTON_X1=20, BUTTON_X2=153, BUTTON_TEXT_HEIGHT=24, BUTTON_LETTER_SIZE=20 };
enum { CLASS_BUTTON_Y1=16, CLASS_BUTTON_SPACING=30 };
enum { LIST_BUTTON_Y1=237, LIST_BUTTON_SPACING=31, LIST_BUTTON_COUNT=10 };
enum { ARROW_WIDTH=22 };			// of the buttons that change the page

#define SHEET_NEXT_INDENT	2.2		// of a line of the combat sheet that is split: twice the one of the values

static FILE*		report_file;
static const char*	report_language;


void ency_report(FILE* reportFile, const char* languageName)
{
	report_file = reportFile;
	report_language = languageName;
}


//--------- Begin of static function put_text ---------//
//
static void put_text(const char* plateName, const char* boxName, int x1, int y1, int x2, int y2,
		     const char* text, const LabelFormat& format)
{
	LabelResult result = label_text.put(x1, y1, x2, y2, text, format);

	if( report_file )		// whole numbers only, some locales write a comma in the decimals
	{
		fprintf(report_file, "{\"pagina\": \"enciclopedia\", \"idioma\": \"%s\", \"estilo\": %d, \"texto\": \"%s %s\", "
			"\"rect\": [%d, %d, %d, %d], \"tinta\": [%d, %d, %d, %d], \"letra_x10\": %d, \"ancho_pct\": %d, "
			"\"lineas\": %d, \"cortada\": %d, \"faltan\": %d, \"afuera\": %d}\n",
			report_language, format.style_id, plateName, boxName, x1, y1, x2, y2,
			result.x1, result.y1, result.x2, result.y2, (int)(result.size*10+0.5), (int)(result.narrow*100+0.5),
			result.line_count, result.is_cut, result.missing_count, result.outside_count);
	}
}
//---------- End of static function put_text ----------//


// Add a paragraph, see LabelText.h. In UTF-8 nothing would be cut in half: there is always space.

static void append_line(char* text, int maxLen, const char* line, int isIndented=0)
{
	int len = strlen(text);

	snprintf(text+len, maxLen+1-len, "%s%s%s", len ? "\n" : "", isIndented ? "\t" : "", line);
}


// The number at the end of a line, or "6 - 12", stays with the word before it: a line with only "50" would look like a mistake.

static void tie_number(char* line, int maxLen)
{
	int len = strlen(line);

	for( char* p=line+len-1 ; p > line && len < maxLen ; p-- )
	{
		if( *p != ' ' )
			continue;
		if( !strchr("0123456789-", p[1]) )		// p[1] can't be the end of the text
			break;

		memmove(p+2, p+1, strlen(p+1)+1);
		p[0] = (char) 0xC2;			// no-break space, in UTF-8
		p[1] = (char) 0xA0;
		len++;
	}
}


static LabelFormat box_format(const EncyBox& box)
{
	enum { MAX_LINE=24, MIDDLE_Y=250 };

	LabelFormat format(box.style_id, MAX_LINE, 0, box.align);

	// a shorter text stays at the border of the picture

	format.valign = box.y1 < MIDDLE_Y ? LABEL_TOP : LABEL_BOTTOM;
	format.last_color = FRAME_LAST_COLOR;
	format.is_balanced = 1;
	return format;
}


static const EncyPlace* find_place(const EncyText* encyText)
{
	for( int i=0 ; i<ency_place_array_size ; i++ )
	{
		if( ency_place_array[i].class_id == encyText->class_id && !strcmp(ency_place_array[i].name, encyText->name) )
			return ency_place_array+i;
	}
	return NULL;
}


static void put_box(const EncyPlace* place, const char* boxName, const EncyBox& box, const char* text, const LabelFormat& format)
{
	put_text(place->name, boxName, ENCY_PLATE_X+box.x1, ENCY_PLATE_Y+box.y1, ENCY_PLATE_X+box.x2, ENCY_PLATE_Y+box.y2,
		text, format);
}


//--------- Begin of static function draw_lairs ---------//
//
// Four pictures or three, with the name over each one. The last of three is in the middle.
//
static void draw_lairs(const EncyText* encyText)
{
	enum { PICTURE_WIDTH=300, LEFT_X=5, RIGHT_X=309, MIDDLE_X=156, NAME_HEIGHT=46 };

	static const short nameY[] = { 9, 292 };
	int i, count=0;

	while( count<=EncyText::MAX_PARA && encyText->para_array[count] )
		count++;

	LabelFormat format(LABEL_BRONZE);
	format.last_color = FRAME_LAST_COLOR;

	for( i=0 ; i<count ; i++ )
		label_text.fit(PICTURE_WIDTH, NAME_HEIGHT, _(encyText->para_array[i]), &format);

	for( i=0 ; i<count ; i++ )
	{
		int x = ENCY_PLATE_X + (i%2 ? RIGHT_X : i==count-1 ? MIDDLE_X : LEFT_X);
		int y = ENCY_PLATE_Y + nameY[i/2];

		put_text(encyText->name, "name", x, y, x+PICTURE_WIDTH-1, y+NAME_HEIGHT-1, _(encyText->para_array[i]), format);
	}
}
//---------- End of static function draw_lairs ----------//


//--------- Begin of function ency_draw_plate ---------//
//
void ency_draw_plate(int classId, int buttonId)
{
	const EncyText* encyText = ency_text(classId, buttonId);

	if( !encyText && classId == ENCY_FRYHTANS )
		encyText = ency_text(ENCY_LAIRS, buttonId-ency_text_count(ENCY_FRYHTANS));

	if( !encyText )
		return;

	if( encyText->class_id == ENCY_LAIRS )
	{
		draw_lairs(encyText);
		return;
	}

	const EncyPlace* place = find_place(encyText);
	int i;

	if( !place )
		return;

	//------- the paragraphs, under the name if it is a Fryhtan -------//

	enum { MAX_TEXT_LEN=4000 };
	char text[MAX_TEXT_LEN+1] = "";
	const char* const* para = encyText->para_array;
	EncyLine lineArray[ENCY_MAX_LINE];
	int lineCount = ency_combat_lines(encyText, lineArray, ENCY_MAX_LINE);

	if( encyText->class_id == ENCY_FRYHTANS )
		append_line(text, MAX_TEXT_LEN, ency_title(encyText));

	for( ; *para ; para++ )
	{
		if( place->other.x2 && !lineCount && !para[1] )		// the last one has its own box
			break;
		append_line(text, MAX_TEXT_LEN, _(*para));
	}

	LabelFormat format = box_format(place->prose);

	//--- the seats say almost the same, and all of them with the same letter ---//

	for( i=1 ; encyText->class_id==ENCY_SEATS && i<=ency_text_count(ENCY_SEATS) ; i++ )
	{
		const EncyText* seat = ency_text(ENCY_SEATS, i);
		const EncyBox& box = find_place(seat)->prose;
		LabelFormat seatFormat = box_format(box);

		label_text.fit(box.x2-box.x1+1, box.y2-box.y1+1, _(seat->para_array[0]), &seatFormat);
		if( seatFormat.tight > format.tight )
			format.tight = seatFormat.tight;
	}

	put_box(place, "prose", place->prose, text, format);

	//------- the combat sheet, or the last paragraph -------//

	if( !place->other.x2 )
		return;

	text[0] = 0;

	if( *para )
		append_line(text, MAX_TEXT_LEN, _(*para));

	for( i=0 ; i<lineCount ; i++ )
	{
		tie_number(lineArray[i].text, EncyLine::TEXT_LEN);
		append_line(text, MAX_TEXT_LEN, lineArray[i].text, lineArray[i].indent);
	}

	format = box_format(place->other);
	if( lineCount )
		format.next_indent = SHEET_NEXT_INDENT;

	put_box(place, lineCount ? "sheet" : "end", place->other, text, format);
}
//---------- End of function ency_draw_plate ----------//


//--------- Begin of function ency_draw_frame ---------//
//
void ency_draw_frame()
{
	LabelFormat format(LABEL_BUTTON, 1, BUTTON_LETTER_SIZE);
	int i;

	format.first_color = FRAME_FIRST_COLOR;
	format.last_color = FRAME_LAST_COLOR;

	for( i=0 ; i<ENCY_LAIRS-1 ; i++ )
		label_text.fit(BUTTON_X2-BUTTON_X1+1, BUTTON_TEXT_HEIGHT, ency_class_title(i+1), &format);

	for( i=0 ; i<ENCY_LAIRS-1 ; i++ )
	{
		int y1 = CLASS_BUTTON_Y1 + i*CLASS_BUTTON_SPACING;
		put_text("frame", "class", BUTTON_X1, y1, BUTTON_X2, y1+BUTTON_TEXT_HEIGHT-1, ency_class_title(i+1), format);
	}

	format = LabelFormat(LABEL_ENCY_GOLD);
	format.first_color = FRAME_FIRST_COLOR;
	format.last_color = FRAME_LAST_COLOR;

	put_text("frame", "return", 17, 560, 156, 585, ency_label(ENCY_LABEL_RETURN), format);
}
//---------- End of function ency_draw_frame ----------//


//--------- Begin of function ency_draw_list ---------//
//
// <int> classId     - ENCY_???, but not the lairs
// <int> firstButton - the plate of the first button, for the Fryhtans that have several pages
//
void ency_draw_list(int classId, int firstButton)
{
	const char* textArray[LIST_BUTTON_COUNT];
	int arrowArray[LIST_BUTTON_COUNT];		// -1 = there is an arrow at the left, 1 = at the right
	int i;

	memset( textArray, 0, sizeof(textArray) );
	memset( arrowArray, 0, sizeof(arrowArray) );

	if( classId == ENCY_FRYHTANS )
	{
		//------- which page, and the two buttons for the others -------//

		enum { SECOND_PAGE=8 };
		int fryhtanCount = ency_text_count(ENCY_FRYHTANS);
		int page = firstButton > fryhtanCount ? 2 : firstButton >= SECOND_PAGE ? 1 : 0;
		int lastButton = page==0 ? SECOND_PAGE-1 : page==1 ? fryhtanCount : fryhtanCount+ency_text_count(ENCY_LAIRS);

		static const int pageLabel[3] = { ENCY_LABEL_FRYHTANS_1, ENCY_LABEL_FRYHTANS_2, ENCY_LABEL_LAIRS };

		for( i=0 ; i<LIST_BUTTON_COUNT-2 && firstButton+i<=lastButton ; i++ )
		{
			textArray[i] = page==2 ? ency_title(ency_text(ENCY_LAIRS, firstButton+i-fryhtanCount))
				: ency_title(ency_text(ENCY_FRYHTANS, firstButton+i));
		}

		for( i=1 ; i<=2 ; i++ )			// the next page and the one after it
		{
			int other = (page+i) % 3;
			textArray[LIST_BUTTON_COUNT-3+i] = ency_label(pageLabel[other]);
			arrowArray[LIST_BUTTON_COUNT-3+i] = other > page ? 1 : -1;
		}
	}
	else
	{
		for( i=0 ; i<LIST_BUTTON_COUNT && i<ency_text_count(classId) ; i++ )
			textArray[i] = ency_button_title(ency_text(classId, i+1));
	}

	//------- all with the same letter -------//

	LabelFormat format(LABEL_BUTTON, 1, BUTTON_LETTER_SIZE);

	format.first_color = FRAME_FIRST_COLOR;
	format.last_color = FRAME_LAST_COLOR;

	for( i=0 ; i<LIST_BUTTON_COUNT ; i++ )
	{
		if( textArray[i] )
			label_text.fit(BUTTON_X2-BUTTON_X1+1 - (arrowArray[i] ? ARROW_WIDTH : 0), BUTTON_TEXT_HEIGHT, textArray[i], &format);
	}

	for( i=0 ; i<LIST_BUTTON_COUNT ; i++ )
	{
		int y1 = LIST_BUTTON_Y1 + i*LIST_BUTTON_SPACING;
		int x1 = BUTTON_X1 + (arrowArray[i] < 0 ? ARROW_WIDTH : 0);
		int x2 = BUTTON_X2 - (arrowArray[i] > 0 ? ARROW_WIDTH : 0);

		if( textArray[i] )
			put_text("list", "button", x1, y1, x2, y1+BUTTON_TEXT_HEIGHT-1, textArray[i], format);
	}
}
//---------- End of function ency_draw_list ----------//
