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

//Filename    : OF_MONSIF.cpp
//Description : Fryhtan Lair - interface routines

#include <OINFO.h>
#include <OVGA.h>
#include <vga_util.h>
#include <OFONT.h>
#include <ONATION.h>
#include <OMONSRES.h>
#include <OF_MONS.h>
#include <OCONFIG.h>
#include "gettext.h"


static void disp_worker_hit_points(int x1, int y1, int x2, int hitPoints, int maxHitPoints);

//--------- Begin of function FirmMonster::put_info ---------//
//
void FirmMonster::put_info(int refreshFlag)
{
	disp_basic_info(INFO_Y1, refreshFlag);

	if( should_show_info() )
		disp_monster_info(INFO_Y1+54, refreshFlag);
}
//----------- End of function FirmMonster::put_info -----------//


//--------- Begin of function FirmMonster::detect_info ---------//
//
int FirmMonster::detect_info()
{
	if( detect_basic_info() )
		return 1;

	if( !config.show_ai_info && nation_recno!=nation_array.player_recno )
		return 0;

	return 0;
}
//----------- End of function FirmMonster::detect_info -----------//


extern const char *monster_name_king[];
//--------- Begin of function FirmMonster::disp_monster_info ---------//
//
void FirmMonster::disp_monster_info(int dispY1, int refreshFlag)
{
	int x=INFO_X1+6, y=dispY1+4, x1=x+UNIT_LARGE_ICON_WIDTH+8;

	//---------------- paint the panel --------------//

	if( refreshFlag == INFO_REPAINT )
	{
		vga_util.d3_panel_up( INFO_X1, dispY1, INFO_X2, dispY1+UNIT_LARGE_ICON_WIDTH+6 );

		if( monster_king.monster_id )
		{
			MonsterInfo* monsterInfo = monster_res[monster_king.monster_id];
			UnitInfo* unitInfo = unit_res[monsterInfo->unit_id];

			font_san.put( x1, y+UNIT_LARGE_ICON_HEIGHT/2-6, _(monster_name_king[monster_king.monster_id-1]) );

			vga_front.put_bitmap(x, y, unitInfo->get_large_icon_ptr(RANK_KING));

			//------ display hit points bar --------//

			disp_worker_hit_points( x, y+UNIT_LARGE_ICON_HEIGHT, x+UNIT_LARGE_ICON_WIDTH, monster_king.hit_points, monster_king.max_hit_points );
		}
	}

	dispY1 = y+UNIT_LARGE_ICON_HEIGHT+12;

	//---------------- paint the ordo panel --------------//

	if( refreshFlag == INFO_REPAINT )
	{
		vga_util.d3_panel_up( INFO_X1, dispY1, INFO_X2, dispY1+(UNIT_LARGE_ICON_HEIGHT+4)*3+25 );
		font_san.center_put( INFO_X1, dispY1+1, INFO_X2, dispY1+21, _("Ordos") );
	}

	//------ display ordo composition -------//

	dispY1+=22;

	for( int i=0 ; i<MAX_MONSTER_GENERAL_IN_FIRM ; i++ )
	{
		x = INFO_X1+4+i%3*67;
		y = dispY1+i/3*(UNIT_LARGE_ICON_HEIGHT+6);

		if( i<monster_general_count )
		{
			MonsterInFirm* monsterPtr = &monster_general_array[i];
			MonsterInfo* monsterInfo = monster_res[monsterPtr->monster_id];
			UnitInfo* unitInfo = unit_res[monsterInfo->unit_id];
			if( refreshFlag==INFO_REPAINT )
				vga_front.put_bitmap(x, y, unitInfo->get_large_icon_ptr(RANK_GENERAL));

			//------ display hit points bar --------//

			disp_worker_hit_points( x, y+UNIT_LARGE_ICON_HEIGHT, x+UNIT_LARGE_ICON_WIDTH, monsterPtr->hit_points, monsterPtr->max_hit_points );

			//----- display ordo troop size ------//

			font_san.disp(x+UNIT_LARGE_ICON_WIDTH+5, y+UNIT_LARGE_ICON_HEIGHT/2-6, monsterPtr->soldier_count, 1, x+UNIT_LARGE_ICON_WIDTH+19);
		}
		else
		{
			vga_util.blt_buf( x, y, x+UNIT_LARGE_ICON_WIDTH+19, y+UNIT_LARGE_ICON_HEIGHT+6, 0 );
		}
	}
}
//----------- End of function FirmMonster::disp_monster_info -----------//


//--------- Begin of function disp_worker_hit_points ---------//
//
static void disp_worker_hit_points(int x1, int y1, int x2, int hitPoints, int maxHitPoints)
{
	//------- determine the hit bar type -------//

	#define HIT_BAR_TYPE_COUNT  3

	int  hit_bar_color_array[HIT_BAR_TYPE_COUNT] = { 0xA8, 0xB4, 0xAC };
	int  hit_bar_max_array[HIT_BAR_TYPE_COUNT] 	= { 50, 100, 200 };
	char hitBarColor;

	for( int i=0 ; i<HIT_BAR_TYPE_COUNT ; i++ )
	{
		if( maxHitPoints <= hit_bar_max_array[i] || i==HIT_BAR_TYPE_COUNT-1 )
		{
			hitBarColor = hit_bar_color_array[i];
			break;
		}
	}

	//------- draw the hit points bar -------//

	enum { HIT_BAR_DARK_BORDER = 3,
			 HIT_BAR_BODY 		   = 1 };

	int barWidth = (x2-x1+1) * hitPoints / MAX(hitPoints, maxHitPoints);

	vga_front.bar( x1, y1, x1+barWidth-1, y1+1, hitBarColor + HIT_BAR_BODY );

	if( x1+barWidth <= x2 )
		vga_util.blt_buf( x1+barWidth, y1, x2, y1+1, 0 );

	y1+=2;

	vga_front.bar( x1, y1, x1+barWidth-1, y1, hitBarColor + HIT_BAR_DARK_BORDER );
	vga_front.bar( x1+barWidth, y1, x1+barWidth, y1, V_BLACK );

	if( x1+barWidth+1 <= x2 )
		vga_util.blt_buf( x1+barWidth+1, y1, x2, y1, 0 );

	y1++;

	vga_front.bar( x1+1, y1, x1+barWidth, y1, V_BLACK );

	if( x1+barWidth+1 <= x2 )
		vga_util.blt_buf( x1+barWidth+1, y1, x2, y1, 0 );
}
//----------- End of function disp_worker_hit_points -----------//
