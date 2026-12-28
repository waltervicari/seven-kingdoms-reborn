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

//Filename    : OBULLDRW.cpp
//Description : Object Bullet Drawing routines

#include <OB_FLAME.h>
#include <OB_PROJ.h>
#include <OUNITRES.h>


//--------- Begin of function Bullet::display_layer -------//
char Bullet::display_layer()
{
	if( mobile_type == UNIT_AIR || target_mobile_type == UNIT_AIR )
		return 8;
	else
		return 1;
}
//--------- End of function Bullet::display_layer -------//


//--------- Begin of function BulletFlame::display_layer -------//
char BulletFlame::display_layer()
{
	switch(mobile_type)
	{
	case UNIT_LAND:
	case UNIT_SEA:
		return 2;
	case UNIT_AIR:
		return 8;
	default:
		err_here();
		return 1;
	}
}
//--------- End of function BulletFlame::display_layer -------//


// --------- Begin of function Projectile::draw --------//
void Projectile::draw()
{
	short z = short(z_coff * (cur_step+1) * (total_step+1 - cur_step ));
	if(z < 0)
		z = 0;

	// does not draw itself but the shadow and the actual bullet
	if( cur_action == SPRITE_MOVE )
	{
		// -------- update cur_frame ----------//
		float dz = z_coff * (total_step - 2 * (cur_step) );
		if( dz >= 10.0)
			final_dir = (final_dir & 7 )| 8;					// pointing up
		else if( dz <= -10.0)
			final_dir = (final_dir & 7 )| 16;				// pointing down
		else
			final_dir &= 7;

		// ------- update bullet_shadow coordinate --------//
		err_when((bullet_shadow.sprite_info)->need_turning);
		bullet_shadow.set_dir(final_dir);
		bullet_shadow.cur_frame = cur_frame;
		bullet_shadow.cur_action = SPRITE_MOVE;
		bullet_shadow.set_cur(cur_x - z / 8, cur_y - z / 6);

		// ------- update act_bullet coordinate --------//
		err_when((act_bullet.sprite_info)->need_turning);
		act_bullet.set_dir(final_dir);
		act_bullet.cur_frame = cur_frame;
		act_bullet.cur_action = SPRITE_MOVE;
		act_bullet.set_cur(cur_x, cur_y - z);
		
		bullet_shadow.draw();
		act_bullet.draw();
		
		// restore cur_dir
		set_dir((final_dir&7));
	}
	else
	{
		// ###### begin Gilbert 17/10 #########//
		char finalDirBackup = final_dir;
		if( cur_action == SPRITE_DIE )
			set_dir((final_dir & 7) | 16);		// downward direction
		Bullet::draw();
		if( cur_action == SPRITE_DIE )
			set_dir(finalDirBackup);		// downward direction
		// ###### end Gilbert 17/10 #########//
	}
}
// --------- End of function Projectile::draw --------//


// --------- Begin of function Projectile::display_layer --------//
char Projectile::display_layer()
{
	//### begin alex 3/5 ###//
	if(mobile_type == UNIT_AIR || target_mobile_type==UNIT_AIR)
	//#### end alex 3/5 ####//
		return 8;
	else
		return 2;
}
// --------- End of function Projectile::display_layer --------//
