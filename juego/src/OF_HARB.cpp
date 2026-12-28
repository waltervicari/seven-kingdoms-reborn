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

//Filename    : OF_HARB.CPP
//Description : Firm Harbor

#include <ODATE.h>
#include <OSTR.h>
#include <OSYS.h>
#include <OTERRAIN.h>
#include <OREGIONS.h>
#include <OU_MARI.h>
#include <OGAME.h>
#include <ONATION.h>
#include <OF_HARB.h>
#include <OREMOTE.h>
#include <ONEWS.h>
#include <SimEvent.h>
#include <ConfigAdv.h>

//--------- Begin of function FirmHarbor::FirmHarbor ---------//
//
FirmHarbor::FirmHarbor()
{
	ship_count = 0;
	build_unit_id = 0;
	build_queue_count = 0;

	land_region_id = 0;
	sea_region_id = 0;
	link_checked = 0;
	linked_mine_num = linked_factory_num = linked_market_num = 0;
	memset(linked_mine_array, 0, sizeof(short)*MAX_LINKED_FIRM_FIRM);
	memset(linked_factory_array, 0, sizeof(short)*MAX_LINKED_FIRM_FIRM);
	memset(linked_market_array, 0, sizeof(short)*MAX_LINKED_FIRM_FIRM);
}
//----------- End of function FirmHarbor::FirmHarbor -----------//


//--------- Begin of function FirmHarbor::deinit_derived ---------//
//
void FirmHarbor::deinit_derived()
{
	int shipUnitRecno;

	for( int i=ship_count ; i>0 ; i-- )
	{
		shipUnitRecno = ship_recno_array[i-1];

		//---- mobilize ships in the harbor ----//

		sail_ship( shipUnitRecno, COMMAND_AUTO );

		//--- if the ship does not sailed out due to no limit sea space, delete it  ---//

		if( ship_count==i )		
		{
			del_hosted_ship(shipUnitRecno);			
			unit_array.del(shipUnitRecno);
		}
	}
}
//----------- End of function FirmHarbor::deinit_derived() -----------//


//--------- Begin of function FirmHarbor::init ---------//
//
void FirmHarbor::init(int xLoc, int yLoc, int nationRecno, int firmId, const char* buildCode, short builderRecno)
{
	// ignore raceId and find north, south, west or east harbor

	if( world.get_loc(xLoc+1, yLoc+2)->can_build_harbor(1) )
	{
		// check north harbour
		Firm::init(xLoc, yLoc, nationRecno, firmId, "N", builderRecno);
		land_region_id = world.get_loc(xLoc+1, yLoc+2)->region_id;
		sea_region_id = world.get_loc(xLoc+1, yLoc)->region_id;
	}
	else if( world.get_loc(xLoc+1, yLoc)->can_build_harbor(1) )
	{
		// check south harbour
		Firm::init(xLoc, yLoc, nationRecno, firmId, "S", builderRecno);
		land_region_id = world.get_loc(xLoc+1, yLoc)->region_id;
		sea_region_id = world.get_loc(xLoc+1, yLoc+2)->region_id;
	}
	else if( world.get_loc(xLoc+2, yLoc+1)->can_build_harbor(1) )
	{
		// check west harbour
		Firm::init(xLoc, yLoc, nationRecno, firmId, "W", builderRecno);
		land_region_id = world.get_loc(xLoc+2, yLoc+1)->region_id;
		sea_region_id = world.get_loc(xLoc, yLoc+1)->region_id;
	}
	else if( world.get_loc(xLoc, yLoc+1)->can_build_harbor(1) )
	{
		// check east harbour
		Firm::init(xLoc, yLoc, nationRecno, firmId, "E", builderRecno);
		land_region_id = world.get_loc(xLoc, yLoc+1)->region_id;
		sea_region_id = world.get_loc(xLoc+2, yLoc+1)->region_id;
	}
	else
	{
		err_here();
	}

	region_id = land_region_id;		// set region_id to land_region_id

	//------- update the harbor count of the regions ------//

	region_array.update_region_stat();
}
//----------- End of function FirmHarbor::init -----------//


//------- Begin of function FirmHarbor::assign_unit -----------//
//
void FirmHarbor::assign_unit(int unitRecno)
{
	//------- if this is a construction worker -------//

	if( unit_array[unitRecno]->skill.skill_id == SKILL_CONSTRUCTION )
	{
		set_builder(unitRecno);
		return;
	}

	//---------------------------------------//

	//if( ship_count==MAX_SHIP_IN_HARBOR )
	//	return;
	if(ship_count + (build_unit_id>0) == MAX_SHIP_IN_HARBOR)
		return; // leave a room for the building unit

	add_hosted_ship(unitRecno);

	unit_array[unitRecno]->deinit_sprite();

	UnitMarine *unitPtr = (UnitMarine*) unit_array[unitRecno];
	unitPtr->extra_move_in_beach = NO_EXTRA_MOVE;
	unitPtr->deinit_sprite();

	//------------------------------------------------//

	sim_events.object(SIM_FIRM, firm_recno, SIM_RENEWED);
}
//--------- End of function FirmHarbor::assign_unit -----------//


//--------- Begin of function FirmHarbor::next_day ---------//
//
void FirmHarbor::next_day()
{
	//----- call next_day() of the base class -----//

	Firm::next_day();

	//------- process building -------//

	if( build_unit_id )
		process_build();
	else
		process_queue();

	//-*********** simulate ship movement ************-//
	//if(build_unit_id==0)
	//	build_ship(UNIT_CARAVEL, 0);
	//-*********** simulate ship movement ************-//
}
//----------- End of function FirmHarbor::next_day -----------//


//--------- Begin of function FirmHarbor::build_ship ---------//
//

void FirmHarbor::build_ship(int unitId, char)
{
	if(ship_count>=MAX_SHIP_IN_HARBOR)
		return;

	Nation* nationPtr = nation_array[nation_recno];

	if( nationPtr->cash < unit_res[unitId]->build_cost )
		return;

	nationPtr->add_expense( EXPENSE_SHIP, unit_res[unitId]->build_cost);

	build_unit_id  = unitId;
	start_build_frame_no = sys.frame_count;
}

//----------- End of function FirmHarbor::build_ship -----------//


//--------- Begin of function FirmHarbor::sail_ship ---------//
//
void FirmHarbor::sail_ship(int unitRecno, char remoteAction)
{
	if( !remoteAction && remote.is_enable() )
	{
		// packet structure : <firm recno> <browseRecno>
		short *shortPtr = (short *)remote.new_send_queue_msg(MSG_F_HARBOR_SAIL_SHIP, 2*sizeof(short) );
		shortPtr[0] = firm_recno;
		shortPtr[1] = unitRecno;
		return;
	}

	//----- get the browse recno of the ship in the harbor's ship_recno_array[] ----//

	int browseRecno=0;

	for( int i=0 ; i<ship_count ; i++ )
	{
		if( ship_recno_array[i] == unitRecno )
		{
			browseRecno = i+1;
			break;
		}
	}

	err_when( !browseRecno );
	// ###### begin Gilbert 10/11 ########//
	if( !browseRecno )
		return;
	// ###### end Gilbert 10/11 ########//

	//------------------------------------------------------------//

	Unit* unitPtr = unit_array[unitRecno];

	err_when( unitPtr->unit_mode != UNIT_MODE_IN_HARBOR || unitPtr->unit_mode_para != firm_recno );

	SpriteInfo*	spriteInfo = unitPtr->sprite_info;
	int 			xLoc=loc_x1; // xLoc & yLoc are used for returning results
	int 			yLoc=loc_y1;

	if(!world.locate_space(&xLoc, &yLoc, loc_x2, loc_y2, spriteInfo->loc_width, spriteInfo->loc_height, UNIT_SEA, sea_region_id))
		return;

	unitPtr->init_sprite(xLoc, yLoc);

	del_hosted_ship(ship_recno_array[browseRecno-1]);

	//-------- selected the ship --------//

	if( nation_recno == nation_array.player_recno )
		sim_events.select_only(unitPtr->sprite_recno, firm_recno);		// only if this harbor is the selected one
}
//----------- End of function FirmHarbor::sail_ship -----------//


//--------- Begin of function FirmHarbor::process_build ---------//
//
void FirmHarbor::process_build()
{
	int totalBuildDays = unit_res[build_unit_id]->build_days;

	err_when( !build_unit_id );

	if( (int)(sys.frame_count-start_build_frame_no) / FRAMES_PER_DAY >= totalBuildDays )
	{
		int unitRecno = unit_array.add_unit( build_unit_id, nation_recno );

		add_hosted_ship(unitRecno);

		if( own_firm() )
		{
			if( config_adv.news_notify_complete )
				news_array.weapon_ship_built(unitRecno, firm_recno);
			sim_events.far_sound(center_x, center_y, 1, 'F', firm_id, "FINS", 'S', unit_res[build_unit_id]->sprite_id);
		}

		build_unit_id = 0;

		// ##### begin Gilbert 20/9 ########//
		sim_events.object(SIM_FIRM, firm_recno, SIM_CHANGED);
		// ##### end Gilbert 20/9 ########//

		//-*********** simulate ship movement ************-//
		//sail_ship(ship_recno_array[0], 0);
		//-*********** simulate ship movement ************-//
	}
}
//----------- End of function FirmHarbor::process_build -----------//


//--------- Begin of function FirmHarbor::cancel_build_unit ---------//
void FirmHarbor::cancel_build_unit()
{
	build_unit_id = 0;

	sim_events.object(SIM_FIRM, firm_recno, SIM_CHANGED);
}
//----------- End of function FirmHarbor::cancel_build_unit -----------//


//--------- Begin of function FirmHarbor::add_hosted_ship ---------//
//
void FirmHarbor::add_hosted_ship(int shipRecno)
{
	err_when( ship_count == MAX_SHIP_IN_HARBOR );

	ship_recno_array[ship_count++] = shipRecno;

	//---- set the unit_mode of the ship ----//

	err_when( firm_id != FIRM_HARBOR );

	unit_array[shipRecno]->set_mode(UNIT_MODE_IN_HARBOR, firm_recno);

	//---------------------------------------//

	sim_events.object(SIM_FIRM, firm_recno, SIM_UPDATED);
}
//----------- End of function FirmHarbor::add_hosted_ship -----------//


//--------- Begin of function FirmHarbor::del_hosted_ship ---------//
//
void FirmHarbor::del_hosted_ship(int delUnitRecno)
{
	//---- reset the unit_mode of the ship ----//

	unit_array[delUnitRecno]->set_mode(0);

	//-----------------------------------------//

	int i;
	for( i=0 ; i<ship_count ; i++ )
	{
		if( ship_recno_array[i] == delUnitRecno )
		{
			err_when( ship_count > MAX_SHIP_IN_HARBOR );

			misc.del_array_rec( ship_recno_array, ship_count, sizeof(ship_recno_array[0]), i+1 );
			break;
		}
	}

	err_when( i==ship_count );

	ship_count--;

	sim_events.object(SIM_FIRM, firm_recno, SIM_UPDATED);
}
//----------- End of function FirmHarbor::del_hosted_ship -----------//


//--------- Begin of function FirmHarbor::update_linked_firm_info ---------//
// Note: when ai is finished, ai_link_checked may be used as am indicator
//			for link_checked.  Performance should be improved in this way.
//
void FirmHarbor::update_linked_firm_info()
{
	if(link_checked)
		return; // no need to check again
	
	linked_mine_num = linked_factory_num = linked_market_num = 0;
	memset(linked_mine_array, 0, sizeof(short)*MAX_LINKED_FIRM_FIRM);
	memset(linked_factory_array, 0, sizeof(short)*MAX_LINKED_FIRM_FIRM);
	memset(linked_market_array, 0, sizeof(short)*MAX_LINKED_FIRM_FIRM);

	Firm *firmPtr;
	Nation *nationPtr;
	for(int i=linked_firm_count-1; i>=0; i--)
	{
		if(linked_firm_enable_array[i]!=LINK_EE)
			continue;

		firmPtr = firm_array[linked_firm_array[i]];
		if(!nation_array[nation_recno]->get_relation(firmPtr->nation_recno)->trade_treaty)
			continue;

		switch(firmPtr->firm_id)
		{
			case FIRM_MINE:
					nationPtr = nation_array[firmPtr->nation_recno];
					//if(nationPtr->get_relation_status(nation_recno)<=NATION_TENSE)
					//	continue;

					linked_mine_array[linked_mine_num] = firmPtr->firm_recno;
					linked_mine_num++;
					break;

			case FIRM_FACTORY:
					nationPtr = nation_array[firmPtr->nation_recno];
					//if(nationPtr->get_relation_status(nation_recno)<=NATION_TENSE)
					//	continue;

					linked_factory_array[linked_factory_num] = firmPtr->firm_recno;
					linked_factory_num++;
					break;

			case FIRM_MARKET:
					nationPtr = nation_array[firmPtr->nation_recno];
					//if(nationPtr->get_relation_status(nation_recno)<=NATION_TENSE)
					//	continue;

					linked_market_array[linked_market_num] = firmPtr->firm_recno;
					linked_market_num++;
					break;
		}
	}
}
//----------- End of function FirmHarbor::update_linked_firm_info -----------//


//--------- Begin of function FirmHarbor::process_queue ---------//
void FirmHarbor::process_queue()
{
	if(build_queue_count>0)
	{
		build_ship(build_queue_array[0], COMMAND_AUTO);

		// remove the queue no matter build_ship success or not

		misc.del_array_rec( build_queue_array, build_queue_count, sizeof(build_queue_array[0]), 1 );
		build_queue_count--;

		sim_events.object(SIM_FIRM, firm_recno, SIM_CHANGED);
	}
}
//----------- End of function FirmHarbor::process_queue -----------//


//--------- Begin of function FirmHarbor::add_queue ---------//
void FirmHarbor::add_queue(int unitId, int amount)
{
	err_when(amount < 0);
	if (amount < 0) return;

	int queueSpace = MAX_BUILD_SHIP_QUEUE - build_queue_count  - (build_unit_id>0);
	int enqueueAmount = MIN(queueSpace, amount);

	for (int i = 0; i < enqueueAmount; ++i)
		build_queue_array[build_queue_count++] = unitId;
}
//----------- End of function FirmHarbor::add_queue -----------//


//--------- Begin of function FirmHarbor::remove_queue ---------//
void FirmHarbor::remove_queue(int unitId, int amount)
{
	err_when(amount < 1);
	if (amount < 1) return;

	for( int i=build_queue_count-1 ; i>=0 ; i-- )
	{
		if( build_queue_array[i] == unitId )
		{
			err_when( build_queue_count > MAX_BUILD_SHIP_QUEUE );

			misc.del_array_rec( build_queue_array, build_queue_count, sizeof(build_queue_array[0]), i+1 );

			build_queue_count--;
			amount--;

			if (amount <= 0) return;
		}
	}

	// If there were less units of unitId in the queue than were requested to be removed then
	// also cancel build unit
	if(build_unit_id==unitId)
		cancel_build_unit();
}
//----------- End of function FirmHarbor::remove_queue -----------//
