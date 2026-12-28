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

//Filename    : CreditText.cpp
//Description : Texts of the credits, on images that have none
//
// Every line is where it was in the original images, with its spelling. The jobs are
// translated and the names are not. Bj\303\270rn and the like are in UTF-8. The
// rectangles are a bit higher than the distance between lines, for the accents and tails.

#include <CreditText.h>
#include <ArtLabel.h>
#include <ALL.h>
#include <locale.h>
#include <gettext.h>

#define HEADING_SIZE		26		// size of the letter, the others have the one of the style
#define LAST_COLOR		0xFE		// these images use the colors that the game keeps for the nations
#define LAST_COLOR_FANS		0xEA		// CREDITS6.COL is shorter than a palette

enum { JOB, NAME, HEADING, LINE_KIND_COUNT };

struct CreditLine
{
	short		x1, y1, x2, y2;
	int		kind;
	const char*	text;
};


//--------- Begin of static function disp_lines ---------//
//
// The lines of the same kind have the same letter.
//
static void disp_lines(const CreditLine* lineArray, int lineCount)
{
	LabelFormat formatArray[LINE_KIND_COUNT] =
	{
		LabelFormat(LABEL_CREDIT_JOB),
		LabelFormat(LABEL_CREDIT),
		LabelFormat(LABEL_CREDIT_JOB, 1, HEADING_SIZE),
	};
	int i;

	for( i=0 ; i<lineCount ; i++ )
	{
		const CreditLine* line = lineArray+i;

		label_text.fit( line->x2-line->x1+1, line->y2-line->y1+1, line->text, &formatArray[line->kind] );
	}

	for( i=0 ; i<lineCount ; i++ )
	{
		const CreditLine* line = lineArray+i;

		formatArray[line->kind].last_color = LAST_COLOR;
		put_art_label( line->x1, line->y1, line->x2, line->y2, line->text, formatArray[line->kind] );
	}
}
//---------- End of static function disp_lines ----------//


static void disp_page_1()
{
	const CreditLine lineArray[] =
	{
		{ 250,  34, 549,  58, JOB,     pgettext("Credits", "Project Management") },
		{ 250,  55, 549,  79, NAME,    "Trevor Chan" },
		{ 250,  97, 549, 121, JOB,     pgettext("Credits", "Design") },
		{ 250, 118, 549, 142, NAME,    "Trevor Chan" },
		{ 250, 160, 549, 184, JOB,     pgettext("Credits", "Lead Programming") },
		{ 250, 181, 549, 205, NAME,    "Trevor Chan" },
		{ 160, 223, 639, 247, JOB,     pgettext("Credits", "Programming") },
		{ 160, 244, 639, 268, NAME,    "Leung Kit Fat, Gilbert Luis" },
		{ 160, 286, 639, 310, JOB,     pgettext("Credits", "Graphics & Animation") },
		{ 160, 307, 639, 331, NAME,    "Lok Cheung, Dennis Fong, Chris Whitehouse, Lee Kin Yan" },
		{ 160, 349, 639, 373, JOB,     pgettext("Credits", "Manual, Tutorial & Historical Research") },
		{ 160, 370, 639, 394, NAME,    "Chris Whitehouse" },
		{ 160, 412, 639, 436, JOB,     pgettext("Credits", "Music") },
		{ 160, 433, 639, 457, NAME,    "Bj\303\270rn Lynne" },
		{ 160, 475, 639, 499, JOB,     pgettext("Credits", "Sound Effects") },
		{ 160, 496, 639, 520, NAME,    "Chris Whitehouse, Bj\303\270rn Lynne" },
		{ 160, 538, 639, 562, JOB,     pgettext("Credits", "Beta Testing Management & Public Relations") },
		{ 160, 559, 639, 583, NAME,    "Fiona Hau" },
	};

	disp_lines( lineArray, sizeof(lineArray)/sizeof(CreditLine) );
}


static void disp_page_2()
{
	const CreditLine lineArray[] =
	{
		{ 107, 194, 386, 218, JOB,     pgettext("Credits", "Executive Producers") },
		{ 107, 215, 386, 239, NAME,    "Ray Rutledge, Joe Rutledge" },
		{ 107, 257, 386, 281, JOB,     pgettext("Credits", "Project Manager") },
		{ 107, 278, 386, 302, NAME,    "Steve Wartofsky" },
		{ 107, 320, 386, 344, JOB,     pgettext("Credits", "Quality Manager") },
		{ 107, 341, 386, 365, NAME,    "David Green" },
		{ 107, 383, 386, 407, JOB,     pgettext("Credits", "Quality Coordinator") },
		{ 107, 404, 386, 428, NAME,    "Sean McDaniels" },
		{ 107, 446, 386, 470, JOB,     pgettext("Credits", "Manual Editing & Layout") },
		{ 107, 467, 386, 491, NAME,    "Sarah O'Keefe & Alan Pringle" },
		{ 107, 488, 386, 512, NAME,    pgettext("Credits", "of Scriptorium Publishing Services, Inc.") },
		{ 107, 509, 386, 533, NAME,    pgettext("Credits", "Loraine Elder of MetroGnome, Inc.") },
		{ 404, 194, 683, 218, JOB,     pgettext("Credits", "Director of Marketing") },
		{ 404, 215, 683, 239, NAME,    "Gina Waluk" },
		{ 404, 257, 683, 281, JOB,     pgettext("Credits", "Product Marketing Manager") },
		{ 404, 278, 683, 302, NAME,    "Angela Lipscomb" },
		{ 404, 320, 683, 344, JOB,     pgettext("Credits", "Marketing Manager") },
		{ 404, 341, 683, 365, NAME,    "Jenny Dilworth" },
		{ 404, 383, 683, 407, JOB,     pgettext("Credits", "Marketing & Technical Specialist") },
		{ 404, 404, 683, 428, NAME,    "Brian Tate" },
		{ 404, 446, 683, 470, JOB,     pgettext("Credits", "Public Relations") },
		{ 404, 467, 683, 491, NAME,    "Dave Murray, Lynne Beaman, Leigh Cantrell" },
		{ 404, 517, 683, 541, JOB,     pgettext("Credits", "Install Programmer") },
		{ 404, 538, 683, 562, NAME,    "Steve Bridge" },
	};

	disp_lines( lineArray, sizeof(lineArray)/sizeof(CreditLine) );
}


static void disp_page_3()
{
	const CreditLine lineArray[] =
	{
		{  72, 108, 351, 139, HEADING, pgettext("Credits", "Special Thanks") },
		{ 404, 108, 687, 139, HEADING, pgettext("Credits", "Internal Playtesters") },
		{  92, 154, 331, 179, NAME,    "Faisal Chughtai" },
		{  92, 177, 331, 202, NAME,    "Sorin Cristescu" },
		{  92, 200, 331, 225, NAME,    "Sylvia Duggan" },
		{  92, 223, 331, 248, NAME,    "Tom & Chris Hepner" },
		{  92, 246, 331, 271, NAME,    "Kei Iikawa" },
		{  92, 269, 331, 294, NAME,    "Sven Johansson" },
		{  92, 292, 331, 317, NAME,    "Ramin Mennati" },
		{  92, 315, 331, 340, NAME,    "Reza Mirbaha" },
		{  92, 338, 331, 363, NAME,    "Gary A. Rendsburg" },
		{  92, 361, 331, 386, NAME,    "Meridith Naeff-Snijder" },
		{  92, 384, 331, 409, NAME,    "Christoph Schuppius" },
		{  92, 407, 331, 432, NAME,    "Kayoko Takata" },
		{  92, 430, 331, 455, NAME,    "Dr. J.G.J. ter Haar" },
		{  92, 453, 331, 478, NAME,    "Jay Tharp" },
		{  92, 476, 331, 501, NAME,    "Bj\303\266rn \"SwedBear\" Tidal" },
		{  92, 499, 331, 524, NAME,    "Jeff Truelsen" },
		{ 426, 153, 665, 178, NAME,    "Brian Davis VII" },
		{ 426, 176, 665, 201, NAME,    "Joe Allen" },
		{ 426, 199, 665, 224, NAME,    "Mike Pearson" },
		{ 426, 222, 665, 247, NAME,    "James Cowgill" },
		{ 426, 245, 665, 270, NAME,    "JP Berard" },
		{ 426, 268, 665, 293, NAME,    "Carlin Gartrell" },
		{ 426, 291, 665, 316, NAME,    "Chuck Rice" },
		{ 426, 314, 665, 339, NAME,    "Adam Turner" },
		{ 426, 337, 665, 362, NAME,    "Chris Gardner" },
		{ 426, 360, 665, 385, NAME,    "Denham Hardman" },
		{ 426, 383, 665, 408, NAME,    "Anthony Lazaro" },
		{ 426, 406, 665, 431, NAME,    "Becky Starling" },
	};

	disp_lines( lineArray, sizeof(lineArray)/sizeof(CreditLine) );
}


static void disp_page_4()
{
	const CreditLine lineArray[] =
	{
		{ 200,  44, 595,  77, HEADING, pgettext("Credits", "External Playtesters") },
		{  70, 102, 729, 127, NAME,    "Bj\303\270rn Almaasbakk, Steen Brage-Andersen, Richard Arnesen, JP Bernard," },
		{  70, 125, 729, 150, NAME,    "Chris Butcher, Bryan Caldwell, Gabriel Gils Carbo, Adam Carrera," },
		{  70, 148, 729, 173, NAME,    "Kent Coleman, Sorin Cristescu, Christopher Dagnon, Al Demauro," },
		{  70, 171, 729, 196, NAME,    "Lord Grey Deathstalker, Troy Denkinger, Chris Edwards, Daniel \"KingLord\" Eichling," },
		{  70, 194, 729, 219, NAME,    "Dennis \"Raman\" Friedel, Drew Fudenberg, Michael Garrett, Kevin Glowacki, Raymond Graham," },
		{  70, 217, 729, 242, NAME,    "Ed Gruberman, Brian Haines, Tom Harlin, Leonard Hemsen, Chris & Tom Hepner," },
		{  70, 240, 729, 265, NAME,    "Ben Herd, Benjamin van Hoeson, Allen Holland, Bryan Hollis," },
		{  70, 263, 729, 288, NAME,    "Bj\303\270rn \"Streakk\" J\303\270rgensen, Sven Johansson, Christopher E. Johnson, Tim Jordan," },
		{  70, 286, 729, 311, NAME,    "Robert Keating, Brian \"Child Prodigy\" Lander, Michael \"Windy Cloud\" Leung, Todd Lewis," },
		{  70, 309, 729, 334, NAME,    "Li Chung Liu, Steve Lieb, Nico \"Santirix\" Leli\303\250vre, Mark Logsdon, Crist-Jan Mannien," },
		{  70, 332, 729, 357, NAME,    "Chris \"Sgt. Shaggy\" Massey, Ron Markey, Kevin Meboe, Rob Mooney," },
		{  70, 355, 729, 380, NAME,    "David Newman, Tomi J Nissinen, Rick Lam, Tim \"Kodachi Kuno\" Nush," },
		{  70, 378, 729, 403, NAME,    "Mike \"Acheman\" O'Dell, Lawrence \"Thunder Axe\" Oei, Greg Ottoman," },
		{  70, 401, 729, 426, NAME,    "Dorian \"Atrius' Ouer, Reffli \"OgReff\" Palandeng, Ralf Papen, Jim Pedicord," },
		{  70, 424, 729, 449, NAME,    "Stephen \"North\" Peers, Gaspar Peixoto, David Poythress, Stefan \"Amarok\" Renzewitz," },
		{  70, 447, 729, 472, NAME,    "Louis Rhodes, Ashley Richardson, Dean Robb, Roland \"Wheat King\" Ryan," },
		{  70, 470, 729, 495, NAME,    "Anthony \"Rasputin\" Sage, Jason \"Repo Man\" Schellenberg, Kent Schliiter, Christoph Schuppius," },
		{  70, 493, 729, 518, NAME,    "Robbie Simpson, David \"the Wild\" Smith, Randy Smyth, Todd Strobl, Kate Tamblyn," },
		{  70, 516, 729, 541, NAME,    "Kent \"vEGITa\" Tan, Jay Tharp, Bj\303\266rn \"SwedBear\" Tidal, Jeff Truelsen, Ron Williams," },
		{  70, 539, 729, 564, NAME,    "Roger Yates, Christopher Yoder" },
	};

	disp_lines( lineArray, sizeof(lineArray)/sizeof(CreditLine) );
}


static void disp_page_6()
{
	LabelFormat format(LABEL_FANS);

	format.last_color = LAST_COLOR_FANS;
	put_art_label( 102, 46, 701, 127, pgettext("Credits", "Seven Kingdoms Fans"), format );
}


void disp_credit_text(int page)
{
	switch( page )
	{
	case 1:
		disp_page_1();
		break;
	case 2:
		disp_page_2();
		break;
	case 3:
		disp_page_3();
		break;
	case 4:
		disp_page_4();
		break;
	case 6:
		disp_page_6();
		break;
	}
}
