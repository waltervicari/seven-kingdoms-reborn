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


//Filename    : OENCYTXT.h
//Description : Texts of the encyclopedia, as messages instead of painted pictures

#ifndef __OENCYTXT_H
#define __OENCYTXT_H

// The 65 plates in ENCYC/ and ENCYC2/ have their text painted on the picture.
// Here is the same text, plate by plate, for whoever draws it. Nothing in this
// module draws anything.
//
// The paragraphs in EncyText are msgids: use _() on them. The title is one too,
// but it goes through ency_title().

//--------- Define class ids ----------//

// The first seven are in the order of the class buttons. The lairs share the
// button and the MONSTER directory with the Fryhtans, but their plates are
// several pictures with a name over each one.

enum { ENCY_PEOPLES=1,
		 ENCY_WEAPONS,
		 ENCY_SHIPS,
		 ENCY_STRUCTURES,
		 ENCY_SEATS,
		 ENCY_GODS,
		 ENCY_FRYHTANS,
		 ENCY_LAIRS,
	  };

enum { ENCY_CLASS_COUNT = ENCY_LAIRS };

//--------- Define other labels of the frame ----------//

enum { ENCY_LABEL_RETURN,
		 ENCY_LABEL_FRYHTANS_1,			// first page of Fryhtans
		 ENCY_LABEL_FRYHTANS_2,			// second page of Fryhtans
		 ENCY_LABEL_LAIRS,				// page of lairs
		 ENCY_LABEL_COUNT
	  };

//---------- Define struct EncyText -----------//

struct EncyText
{
	enum { MAX_PARA=4 };

	char			class_id;
	const char* name;							// file name of the plate, without extension
	const char* title;						// its button and its heading, see ency_title()
	const char* para_array[MAX_PARA+1];	// one message per paragraph, NULL terminated.
													// For the lairs, the name of each picture:
													// left to right, then top to bottom
	short			unit_id;						// UNIT_??? of the combat sheet, 0 if it has none
};

//---------- Define struct EncyLine -----------//

struct EncyLine							// a line of the combat sheet, already translated
{
	enum { TEXT_LEN=255 };				// in bytes: the messages are UTF-8 until they are drawn

	char			indent;					// 0-heading, 1-value under the heading
	char			text[TEXT_LEN+1];
};

enum { ENCY_MAX_LINE = 12 };			// the longest sheet, the Egyptian one, has 11 lines

//-------- Declare functions ---------//

int				 ency_text_count(int classId);
const EncyText* ency_text(int classId, int buttonId);
const EncyText* ency_text(int classId, const char* name);

const char*		 ency_title(const EncyText* encyText);
const char*		 ency_button_title(const EncyText* encyText);
const char*		 ency_class_title(int classId);
const char*		 ency_label(int labelId);

int				 ency_combat_lines(const EncyText* encyText, EncyLine* lineArray, int maxLine);

#endif
