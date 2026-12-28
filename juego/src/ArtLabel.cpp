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

//Filename    : ArtLabel.cpp
//Description : Place of the texts on the images that had them painted
//
// The rectangles of the banners come from arte/interfaz/rectangulos.csv, except VIKBLITZ,
// where a soldier is in the way. The ones of the construction buttons are the stone that
// the picture of the building leaves free.

#include <ArtLabel.h>
#include <OFIRMID.h>
#include <OFONT.h>
#include <string.h>
#include <locale.h>
#include <gettext.h>

#define MAX_BUILD_LINE		3
#define MAX_BANNER_LINE		3
#define BUILD_LABEL_SIZE	13

//------- Construction buttons, F-2 to F-9 -------//

static const ArtLabel firm_label_array[] =
{
	{ "F-2",       55,   8,  95,  55, LABEL_RIGHT  },
	{ "F-3",       56,   6,  95,  55, LABEL_RIGHT  },
	{ "F-4",       54,   5,  95,  55, LABEL_RIGHT  },
	{ "F-5",       53,   7,  95,  21, LABEL_RIGHT  },
	{ "F-6",       64,   7,  95,  55, LABEL_RIGHT  },
	{ "F-7",       50,   6,  95,  55, LABEL_RIGHT  },
	{ "F-8",       57,   4,  95,  55, LABEL_RIGHT  },
	{ "F-9",       58,  19,  95,  55, LABEL_RIGHT  },
};

//------- Seats of power, F-1-1 to F-1-10 -------//

static const ArtLabel base_label_array[] =
{
	{ "F-1-1",     62,   4,  95,  55, LABEL_RIGHT  },
	{ "F-1-2",     64,   4,  95,  55, LABEL_RIGHT  },
	{ "F-1-3",     64,   4,  95,  55, LABEL_RIGHT  },
	{ "F-1-4",     64,   4,  95,  55, LABEL_RIGHT  },
	{ "F-1-5",     62,   4,  95,  55, LABEL_RIGHT  },
	{ "F-1-6",     65,   4,  95,  55, LABEL_RIGHT  },
	{ "F-1-7",     59,   4,  95,  55, LABEL_RIGHT  },
	{ "F-1-8",     61,   6,  95,  55, LABEL_RIGHT  },
	{ "F-1-9",     60,   6,  95,  55, LABEL_RIGHT  },
	{ "F-1-10",    64,   6,  95,  55, LABEL_RIGHT  },
};

//------- Banners: tutorials, scenarios of the original game and of the expansion -------//

const ArtLabel banner_label_array[BANNER_COUNT] =
{
	{ "10CAPTUR",  112,  26, 297, 135, LABEL_LEFT   },
	{ "1BAS_MIL",  362,  40, 647, 125, LABEL_CENTER },
	{ "2BAS_ECO",  508,  28, 697, 117, LABEL_LEFT   },
	{ "2B_TRADE",  274,  54, 409, 107, LABEL_CENTER },
	{ "3RESEARC",   72,  40, 303, 113, LABEL_CENTER },
	{ "4WEAPONS",   40,  64, 289, 117, LABEL_CENTER },
	{ "5BAS_NAV",   40,  58, 185, 113, LABEL_CENTER },
	{ "6SEATRAD",  420,  24, 685,  69, LABEL_CENTER },
	{ "7MERCENA",   20,  44, 341, 101, LABEL_CENTER },
	{ "8FRYHTAN",   58,  58, 251, 119, LABEL_CENTER },
	{ "9SEATPOW",  440,  20, 689, 135, LABEL_CENTER },
	{ "LOYALTY",    70,  20, 319, 135, LABEL_CENTER },
	{ "SPYING",    376,  38, 693, 123, LABEL_CENTER },

	{ "7FOR7",     412,  18, 677, 135, LABEL_CENTER },
	{ "C&D",       446,  54, 737, 111, LABEL_CENTER },
	{ "DESBOW",    112,  38, 329, 127, LABEL_LEFT   },
	{ "DESPERDO",  420,  50, 719, 109, LABEL_CENTER },
	{ "ERADICAT",   60,  48, 299, 107, LABEL_CENTER },
	{ "FTFRAUTN",  252,  30, 471, 121, LABEL_LEFT   },
	{ "H&M",        16,  60, 459, 119, LABEL_CENTER },
	{ "INSULPOS",   40,  52, 415, 107, LABEL_CENTER },
	{ "IRONFIST",  214,  38, 477, 125, LABEL_LEFT   },
	{ "KUKULCNS",  126,  34, 347, 127, LABEL_LEFT   },
	{ "MAKEBREK",  554,  28, 697, 115, LABEL_LEFT   },
	{ "MELTPOT",   436,  50, 723, 111, LABEL_CENTER },
	{ "MONORWAR",  268,  40, 485, 125, LABEL_LEFT   },
	{ "NEWWORLD",  512,  32, 699, 119, LABEL_LEFT   },
	{ "NORMAN",    534,  32, 725, 129, LABEL_LEFT   },
	{ "NOTLOST",    60,  74, 699, 127, LABEL_CENTER },
	{ "PIRATES",   516,  46, 693, 105, LABEL_CENTER },
	{ "PRNCTKAO",  404,  48, 699, 107, LABEL_CENTER },
	{ "QUESUCCN",   64,  34, 293, 123, LABEL_LEFT   },
	{ "RESDEP",     20,  82, 371, 137, LABEL_CENTER },
	{ "TREADCAR",   50,  42, 345, 101, LABEL_CENTER },
	{ "VIKBLITZ",  465,  34, 589, 125, LABEL_RIGHT  },
	{ "WEAKENED",  440,  54, 739, 109, LABEL_CENTER },

	{ "SCN_01",    112,  18, 339, 135, LABEL_CENTER },
	{ "SCN_02",    330,  18, 657, 135, LABEL_CENTER },
	{ "SCN_03",     62,  36, 341, 121, LABEL_CENTER },
	{ "SCN_04",    386,  52, 721, 105, LABEL_CENTER },
	{ "SCN_05",    448,  34, 625, 125, LABEL_CENTER },
	{ "SCN_06",    384,  52, 633, 111, LABEL_CENTER },
	{ "SCN_07",    440,  56, 729, 113, LABEL_CENTER },
	{ "SCN_08",    392,  52, 665, 111, LABEL_CENTER },
	{ "SCN_09",    508,  48, 703, 107, LABEL_CENTER },
	{ "SCN_10",     84,  30, 307, 121, LABEL_CENTER },
	{ "SCN_11",    414,  48, 699, 105, LABEL_CENTER },
	{ "SCN_12",    378,  34, 551, 123, LABEL_CENTER },
	{ "SCN_13",     56,  36, 239, 133, LABEL_CENTER },
	{ "SCN_14",    484,  36, 677, 131, LABEL_CENTER },
	{ "SCN_15",    480,  54, 675, 113, LABEL_CENTER },
};


static FILE*		report_file;
static const char*	report_language;


void art_label_report(FILE* reportFile, const char* languageName)
{
	report_file = reportFile;
	report_language = languageName;
}


//--------- Begin of static function report_label ---------//
//
static void report_label(int x1, int y1, int x2, int y2, const char* text, const LabelFormat& format, const LabelResult& result)
{
	if( !report_file )
		return;

	fprintf(report_file, "{\"pagina\": \"imagenes\", \"idioma\": \"%s\", \"estilo\": %d, \"texto\": \"", report_language, format.style_id);

	for( const char* p=text ; *p ; p++ )
	{
		if( *p == '"' )
			fputc('\\', report_file);
		fputc(*p == '\n' ? '/' : *p, report_file);
	}

	// whole numbers only, some locales write a comma in the decimals

	fprintf(report_file, "\", \"rect\": [%d, %d, %d, %d], \"tinta\": [%d, %d, %d, %d], \"letra_x10\": %d, \"ancho_pct\": %d, "
		"\"lineas\": %d, \"cortada\": %d, \"faltan\": %d, \"afuera\": %d}\n",
		x1, y1, x2, y2, result.x1, result.y1, result.x2, result.y2, (int)(result.size*10+0.5), (int)(result.narrow*100+0.5),
		result.line_count, result.is_cut, result.missing_count, result.outside_count);
}
//---------- End of static function report_label ----------//


//--------- Begin of function put_art_label ---------//
//
void put_art_label(int x1, int y1, int x2, int y2, const char* text, const LabelFormat& format)
{
	report_label(x1, y1, x2, y2, text, format, label_text.put(x1, y1, x2, y2, text, format));
}
//---------- End of function put_art_label ----------//


//--------- Begin of function put_art_label_bitmap ---------//
//
void put_art_label_bitmap(char* bitmapPtr, int x1, int y1, int x2, int y2, const char* text, const LabelFormat& format)
{
	report_label(x1, y1, x2, y2, text, format, label_text.put_bitmap(bitmapPtr, x1, y1, x2, y2, text, format));
}
//---------- End of function put_art_label_bitmap ----------//


//--------- Begin of function build_label_name ---------//
//
// The space is so little that in some languages a word has to be broken, so these
// texts are not the ones of the reports: a translation can have a hyphen and "\n".
// The one of the reports is used if there is no other.
//
const char* build_label_name(int firmId)
{
	const char* nameArray[] =
	{
		// TRANSLATORS: Names of the buildings on the buttons of the construction menu. There is space for
		// 3 lines of about 6 letters. Break the long words with a hyphen and a line feed: "Wissen-\nschaft".
		pgettext("Build button", "Seat of Power"),
		pgettext("Build button", "Factory"),
		pgettext("Build button", "Inn"),
		pgettext("Build button", "Market"),
		pgettext("Build button", "Fort"),
		pgettext("Build button", "Mine"),
		pgettext("Build button", "Tower of Science"),
		pgettext("Build button", "War Factory"),
		pgettext("Build button", "Harbor"),
	};

	static const char* keyArray[] =
	{
		N_("Seat of Power"), N_("Factory"), N_("Inn"), N_("Market"), N_("Fort"), N_("Mine"),
		N_("Tower of Science"), N_("War Factory"), N_("Harbor"),
	};

	const char* name = nameArray[firmId-FIRM_BASE];
	const char* key = keyArray[firmId-FIRM_BASE];

	return strcmp(name, key) ? name : _(key);
}
//---------- End of function build_label_name ----------//


const ArtLabel* build_label_place(int firmId, int raceId)
{
	return firmId == FIRM_BASE ? base_label_array+raceId-1 : firm_label_array+firmId-FIRM_FACTORY;
}


void put_build_label(int x, int y, int firmId, int raceId)
{
	const ArtLabel* place = build_label_place(firmId, raceId);
	LabelFormat format(LABEL_BUTTON, MAX_BUILD_LINE, BUILD_LABEL_SIZE, place->align);

	format.valign = LABEL_TOP;
	put_art_label( x+place->x1, y+place->y1, x+place->x2, y+place->y2, build_label_name(firmId), format );
}


void put_banner_label(int x, int y, const char* imageName, const char* title, int styleId)
{
	for( int i=0 ; i<BANNER_COUNT ; i++ )
	{
		const ArtLabel* place = banner_label_array+i;
		int len = strlen(place->image_name);

		if( strncmp(place->image_name, imageName, len) || (imageName[len] && imageName[len] != '.') )
			continue;

		LabelFormat format(styleId, MAX_BANNER_LINE, 0, place->align);

		format.is_balanced = 1;
		put_art_label( x+place->x1, y+place->y1, x+place->x2, y+place->y2, title, format );

		// this one is a picture of the map with a spy in the fort, as ZoomMatrix::disp_text() shows it

		if( !strcmp(place->image_name, "C&D") )
			font_news.put( x+390-font_news.text_width(_("(Spy)"))/2, y+91, _("(Spy)") );
		return;
	}
}


void put_name_label(int x, int y)
{
	put_art_label( x+93, y+548, x+177, y+565, _("Your Name:"), LabelFormat(LABEL_BUTTON, 1, 0, LABEL_LEFT) );
}


void put_hall_label()
{
	put_art_label( 110, 20, 689, 79, _("Hall of Fame"), LABEL_HALL );
}
