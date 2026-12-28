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

//Filename    : OF_INNIF.cpp
//Description : Firm Military Inn - interface routines

#include <OINFO.h>
#include <OVGA.h>
#include <vga_util.h>
#include <OSTR.h>
#include <OFONT.h>
#include <OMOUSE.h>
#include <OHELP.h>
#include <OVBROWIF.h>
#include <OBUTT3D.h>
#include <ONATION.h>
#include <OF_INN.h>
#include <OREMOTE.h>
#include <OSERES.h>
#include <TextFit.h>
#include "gettext.h"

//------------- Define coordinations -----------//

enum { HIRE_BROWSE_X1 = INFO_X1,
		 HIRE_BROWSE_Y1 = INFO_Y1+52,
		 HIRE_BROWSE_X2 = INFO_X2,
		 HIRE_BROWSE_Y2 = HIRE_BROWSE_Y1+144
	  };

enum { HIRE_DET_X1 = INFO_X1,
		 HIRE_DET_Y1 = HIRE_BROWSE_Y2+5,
		 HIRE_DET_X2 = INFO_X2,
		 HIRE_DET_Y2 = HIRE_DET_Y1+54
	  };

//----------- Define static variables ----------//

static VBrowseIF 	browse_hire;
static Button3D	button_hire;
static int			last_hire_count;
static FirmInn* 	firm_inn_ptr;

//----------- Define static functions ----------//

static void put_hire_rec(int recNo, int x, int y, int refreshFlag);
static void get_hire_str(InnUnit* innUnit, const char** textArray, String& levelStr, String& costStr);

//--------- Begin of function FirmInn::put_info ---------//
//
void FirmInn::put_info(int refreshFlag)
{
	firm_inn_ptr = this;

	disp_basic_info(INFO_Y1, refreshFlag);

	if( !should_show_info() )
		return;

	//----------- display browser -----------//

	if( refreshFlag == INFO_REPAINT )
	{
		browse_hire.init( HIRE_BROWSE_X1, HIRE_BROWSE_Y1, HIRE_BROWSE_X2, HIRE_BROWSE_Y2,
								0, 25, inn_unit_count, put_hire_rec );

		browse_hire.open(1);
	}
	else
	{
		if( last_hire_count != inn_unit_count )
		{
			if( last_hire_count==0 || inn_unit_count==0 )		// repaint the whole area as the detail area needs to disappear
			{
				last_hire_count = inn_unit_count;
				info.disp();
				return;
			}

			last_hire_count = inn_unit_count;

			browse_hire.refresh(-1, inn_unit_count);

			if( last_hire_count==0 || inn_unit_count==0 )
				refreshFlag = INFO_REPAINT;
		}
		else
			browse_hire.update();          // update only
	}

	last_hire_count = inn_unit_count;

	put_det(refreshFlag);

	//---------- display spy button ----------//

	disp_spy_button(INFO_X1+BUTTON_ACTION_WIDTH, HIRE_DET_Y2+4, refreshFlag);
}
//----------- End of function FirmInn::put_info -----------//


//--------- Begin of function FirmInn::detect_info ---------//
//
int FirmInn::detect_info()
{
	firm_inn_ptr = this;

	if( detect_basic_info() )
		return 1;

	//-------- detect spy button ----------//

	if( detect_spy_button() )
		return 1;

	if( !own_firm() )
		return 0;

	//-------------------------------------//

	if( browse_hire.detect() )
	{
		put_det(INFO_UPDATE);
		return 1;
	}

	if( button_hire.detect(GETKEY(KEYEVENT_FIRM_PATROL)) && inn_unit_count > 0 )
	{
		// ###### begin Gilbert 31/7 #######//
		se_res.far_sound(center_x, center_y, 1, 'S', 
			unit_res[inn_unit_array[browse_hire.recno()-1].unit_id]->sprite_id,
			"RDY" );
		// ###### end Gilbert 31/7 #######//
		if(remote.is_enable())
		{
			InnUnit *innUnit = &inn_unit_array[browse_hire.recno()-1];
			// packet structure : <firm recno> <unit id> <combat level> <skill id> <skill_level> <hire cost> <spy recno> <nation no>
			short *shortPtr=(short *)remote.new_send_queue_msg(MSG_F_INN_HIRE, 8*sizeof(short));
			shortPtr[0] = firm_recno;
			shortPtr[1] = innUnit->unit_id;
			shortPtr[2] = innUnit->skill.combat_level;
			shortPtr[3] = innUnit->skill.skill_id;
			shortPtr[4] = innUnit->skill.skill_level;
			shortPtr[5] = innUnit->hire_cost;
			shortPtr[6] = innUnit->spy_recno;
			shortPtr[7] = nation_recno;
		}
		else
		{
			hire(browse_hire.recno());
		}
		return 1;
	}

	return 0;
}
//----------- End of function FirmInn::detect_info -----------//


//--------- Begin of function FirmInn::hire_list_left ---------//
//
// Some people of the list have left the inn: keep the same record highlighted.
//
// <int> leftRecords - bit 0 is the first record of the list, before any of them left
//
void FirmInn::hire_list_left(int leftRecords)
{
	if( !should_show_info() )
		return;

	int recNo = browse_hire.recno();

	for( int i=MAX_INN_UNIT ; i>0 ; i-- )
	{
		if( (leftRecords & 1<<(i-1)) && recNo > i && recNo > 1 )
			recNo--;
	}

	if( recNo != browse_hire.recno() )
	{
		firm_inn_ptr = this;
		browse_hire.refresh( recNo, inn_unit_count );
	}
}
//----------- End of function FirmInn::hire_list_left -----------//


//--------- Begin of function FirmInn::put_det ---------//
//
void FirmInn::put_det(int refreshFlag)
{
	if( browse_hire.none_record )
	{
		button_hire.reset();
		return;
	}

	//--------- display details ----------//

	InnUnit* innUnit = inn_unit_array+browse_hire.recno()-1;

	disp_unit_info(HIRE_DET_Y1, innUnit, refreshFlag );

	//------- paint buttons --------//

	if( own_firm() )
	{
		if( refreshFlag == INFO_REPAINT )
		{
			button_hire.paint( HIRE_DET_X1, HIRE_DET_Y2+4, 'A', "HIREUNIT" );
		}
		else
		{
			if( inn_unit_count > 0 &&
				 (~nation_array)->cash >= inn_unit_array[browse_hire.recno()-1].hire_cost )
			{
				button_hire.enable();
			}
			else
			{
				button_hire.disable();
			}
		}
	}
}
//----------- End of function FirmInn::put_det -----------//


//--------- Begin of function FirmInn::disp_unit_info ---------//
//
// Display the skill information of the people in the town.
//
// <int> 			 dispY1		 - the top y coordination of the info area
// <InnUnit*> hireInfoPtr - pointer to a HireInfo structure
// <int>    		 refreshFlag - refresh flag
//
void FirmInn::disp_unit_info(int dispY1, InnUnit* hireInfoPtr, int refreshFlag)
{
	Skill* skillPtr = &(hireInfoPtr->skill);

	//---------------- paint the panel --------------//

	if( refreshFlag == INFO_REPAINT )
	{
		vga_util.d3_panel_up( INFO_X1, dispY1, INFO_X2, dispY1+54 );
	}

	//------ display population composition of this resident town -----//

	int x=INFO_X1+4, y=dispY1+4;
	int x1=field_x2( x, x+100, x+145, {_("Combat"), skillPtr->skill_des(), _("Hiring Cost")} );
	String str;

	font_san.field( x, y, _("Combat"), x1, skillPtr->combat_level, 1, INFO_X2-10, refreshFlag );

	if( refreshFlag == INFO_REPAINT )
	{
		font_san.field( x, y+16, skillPtr->skill_des(), x1, skillPtr->skill_level , 1, INFO_X2-10, refreshFlag );
	}
	else
	{
		font_san.use_max_height();
		font_san.put( x+2, y+18, skillPtr->skill_des(), 1, x1-2 );
		font_san.use_std_height();

		font_san.update_field( x1, y+16, skillPtr->skill_level, 1, INFO_X2-10);
	}

	font_san.field( x, y+32, _("Hiring Cost"), x1, hireInfoPtr->hire_cost, 2, INFO_X2-10, refreshFlag);
}
//----------- End of function FirmInn::disp_unit_info -----------//


//-------- Begin of static function put_hire_rec --------//
//
static void put_hire_rec(int recNo, int x, int y, int refreshFlag)
{
	InnUnit* innUnit = firm_inn_ptr->inn_unit_array+recNo-1;

	//-------- display unit icon -------//

	vga_front.d3_panel_down(x+1, y+1, x+UNIT_SMALL_ICON_WIDTH+4, y+UNIT_SMALL_ICON_HEIGHT+4, 2, 0 );
	// ##### begin Gilbert 17/10 #######//
	vga_front.put_bitmap(x+3, y+3, unit_res[innUnit->unit_id]->get_small_icon_ptr(RANK_SOLDIER) );
	// ##### end Gilbert 17/10 #######//

	//--------- set help parameters --------//

	if( mouse.in_area(x+1, y+1, x+UNIT_SMALL_ICON_WIDTH+4, y+UNIT_SMALL_ICON_HEIGHT+4) )
		help.set_unit_help( innUnit->unit_id, 0, x+1, y+1, x+UNIT_SMALL_ICON_WIDTH+4, y+UNIT_SMALL_ICON_HEIGHT+4 );

	//---------- display info ----------//

	y+=6;

	const char* textArray[3];
	String longStr[3], levelStr, costStr;
	int i, xArray[] = { x+32, x+116, x+140 }, x2 = x+browse_hire.rec_width-3;

	//--- the columns have the same place in all the records, unless there is no room for the longest texts together ---//

	for( i=0 ; i<firm_inn_ptr->inn_unit_count ; i++ )
	{
		get_hire_str(firm_inn_ptr->inn_unit_array+i, textArray, levelStr, costStr);

		for( int j=0 ; j<3 ; j++ )
		{
			if( font_san.text_width(textArray[j]) > font_san.text_width(longStr[j]) )
				longStr[j] = textArray[j];
		}
	}

	get_hire_str(innUnit, textArray, levelStr, costStr);

	const char* longArray[] = { longStr[0], longStr[1], longStr[2] };
	int longWidth = 0;

	for( i=0 ; i<3 ; i++ )
		longWidth += font_san.text_width(longArray[i])+4;

	spread_texts( 3, xArray, x+32+longWidth-4 <= x2 ? longArray : textArray, x2 );

	font_san.use_max_height();		// make sure the old text is replaced completely
	font_san.put( xArray[0], y, textArray[0], 1, xArray[1]-1 );
	font_san.put( xArray[1], y, textArray[1], 1, xArray[2]-1 );
	font_san.use_std_height();

	font_san.put( xArray[2], y, textArray[2], 1, x2 );
}
//----------- End of static function put_hire_rec -----------//


//-------- Begin of static function get_hire_str --------//
//
// The three texts of a record: skill, level and hiring cost.
//
static void get_hire_str(InnUnit* innUnit, const char** textArray, String& levelStr, String& costStr)
{
	int hasSkill = innUnit->skill.skill_level > 0;

	levelStr = misc.format(hasSkill ? innUnit->skill.skill_level : innUnit->skill.combat_level);
	costStr  = misc.format(innUnit->hire_cost, 2);

	textArray[0] = hasSkill ? innUnit->skill.skill_des(1) : _("Combat");		// 1-use short words
	textArray[1] = levelStr;
	textArray[2] = costStr;
}
//----------- End of static function get_hire_str -----------//
