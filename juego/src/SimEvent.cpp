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

//Filename    : SimEvent.cpp
//Description : What the simulation tells to whoever is showing it

#include <string.h>
#include <ALL.h>
#include <OFIRM.h>
#include <SimEvent.h>

//------- Define the queue ---------//

SimEventQueue sim_events;		// it starts with zeros, as it has no constructor


//------- Begin of function SimEventQueue::add --------//
//
// Return the event to be filled, NULL if there is no room for it.
//
SimEvent* SimEventQueue::add(SimEventType eventType)
{
	if( event_count >= (eventType==SIM_SOUND ? SIM_EVENT_MAX-SIM_EVENT_ROOM : SIM_EVENT_MAX) )
	{
		if( eventType != SIM_SOUND )
			lost_count++;

		return NULL;
	}

	SimEvent* eventPtr = event_array + event_count++;

	eventPtr->type = eventType;

	return eventPtr;
}
//-------- End of function SimEventQueue::add ---------//


//------- Begin of function SimEventQueue::object --------//
//
// Something has happened to an object.
//
// <SimObjectType> objectType  - what it is
// <int>           objectRecno - its recno
// <SimChange>     change      - what has happened
// [int]           para, para2 - see SimChange (default: 0)
//
void SimEventQueue::object(SimObjectType objectType, int objectRecno, SimChange change, int para, int para2)
{
	//--- some functions do the same change several times in a row ---//

	if( event_count > 0 )
	{
		SimEvent& lastEvent = event_array[event_count-1];

		if( lastEvent.type==SIM_OBJECT && lastEvent.object.type==objectType && lastEvent.object.recno==objectRecno &&
			 lastEvent.object.change==change && lastEvent.object.para==para && lastEvent.object.para2==para2 )
		{
			return;
		}
	}

	SimEvent* eventPtr = add(SIM_OBJECT);

	if( !eventPtr )
		return;

	eventPtr->object.type   = objectType;
	eventPtr->object.recno  = objectRecno;
	eventPtr->object.change = change;
	eventPtr->object.para   = para;
	eventPtr->object.para2  = para2;
}
//-------- End of function SimEventQueue::object ---------//


//------- Begin of function SimEventQueue::sound --------//
//
// The sound of an action, which is only heard if it is near the view. Whether that
// action has a sound in that frame, and how loud it is, is not known here.
//
// <int>   xLoc, yLoc  - where it is
// <int>   frame       - the frame of the action
// <char>  subjectType - who does it: 'S'=sprite, 'U'=unit, 'R'=race, 'F'=firm, 'T'=town
// <int>   subjectId   - sprite_id, unit_id, race_id, firm_id...
// <char*> action      - name of the action
// [char]  objectType  - what it is done to (default: 0)
// [int]   objectId    - (default: 0)
//
void SimEventQueue::sound(int xLoc, int yLoc, int frame, char subjectType, int subjectId, const char* action, char objectType, int objectId)
{
	add_sound(SIM_SOUND_NEAR, xLoc, yLoc, frame, subjectType, subjectId, action, objectType, objectId);
}
//-------- End of function SimEventQueue::sound ---------//


//------- Begin of function SimEventQueue::far_sound --------//
//
// The same, but it is always heard. For the acknowledge voices.
//
void SimEventQueue::far_sound(int xLoc, int yLoc, int frame, char subjectType, int subjectId, const char* action, char objectType, int objectId)
{
	add_sound(SIM_SOUND_FAR, xLoc, yLoc, frame, subjectType, subjectId, action, objectType, objectId);
}
//-------- End of function SimEventQueue::far_sound ---------//


//------- Begin of function SimEventQueue::ambient_sound --------//
//
void SimEventQueue::ambient_sound(int xLoc, int yLoc, const char* effectName)
{
	add_sound(SIM_SOUND_AMBIENT, xLoc, yLoc, 0, 0, 0, effectName, 0, 0);
}
//-------- End of function SimEventQueue::ambient_sound ---------//


//------- Begin of function SimEventQueue::notice_sound --------//
//
// A sound that calls the attention of the player, as the gong of the messages.
//
void SimEventQueue::notice_sound(const char* effectName)
{
	add_sound(SIM_SOUND_NOTICE, 0, 0, 0, 0, 0, effectName, 0, 0);
}
//-------- End of function SimEventQueue::notice_sound ---------//


//------- Begin of function SimEventQueue::add_sound --------//
//
void SimEventQueue::add_sound(SimSoundType soundType, int xLoc, int yLoc, int frame, char subjectType, int subjectId, const char* name, char objectType, int objectId)
{
	SimEvent* eventPtr = add(SIM_SOUND);

	if( !eventPtr )
		return;

	eventPtr->sound.type         = soundType;
	eventPtr->sound.x_loc        = xLoc;
	eventPtr->sound.y_loc        = yLoc;
	eventPtr->sound.frame        = frame;
	eventPtr->sound.subject_type = subjectType;
	eventPtr->sound.subject_id   = subjectId;
	eventPtr->sound.object_type  = objectType;
	eventPtr->sound.object_id    = objectId;

	err_when( strlen(name) > SIM_SOUND_NAME_LEN );

	strncpy( eventPtr->sound.name, name, SIM_SOUND_NAME_LEN );
	eventPtr->sound.name[SIM_SOUND_NAME_LEN] = 0;
}
//-------- End of function SimEventQueue::add_sound ---------//


//------- Begin of function SimEventQueue::select_none --------//
//
// The player has ordered some units to come out. They will be the ones selected.
//
void SimEventQueue::select_none()
{
	add(SIM_SELECT_NONE);
}
//-------- End of function SimEventQueue::select_none ---------//


//------- Begin of function SimEventQueue::select_unit --------//
//
// One of the units that have come out, after select_none().
//
// <int> unitRecno - recno of the unit
// [int] isLeader  - 1 if it is the one that leads them (default: 0)
//
void SimEventQueue::select_unit(int unitRecno, int isLeader)
{
	SimEvent* eventPtr = add(SIM_SELECT_UNIT);

	if( !eventPtr )
		return;

	eventPtr->object.recno = unitRecno;
	eventPtr->object.para  = isLeader;
}
//-------- End of function SimEventQueue::select_unit ---------//


//------- Begin of function SimEventQueue::select_only --------//
//
// A ship of the player has sailed out.
//
// <int> unitRecno   - recno of the ship
// <int> harborRecno - recno of the harbor. If the player is looking at something else, he goes on with it.
//
void SimEventQueue::select_only(int unitRecno, int harborRecno)
{
	SimEvent* eventPtr = add(SIM_SELECT_ONLY);

	if( !eventPtr )
		return;

	eventPtr->object.recno = unitRecno;
	eventPtr->object.para  = harborRecno;
}
//-------- End of function SimEventQueue::select_only ---------//


//------- Begin of function SimEventQueue::ground_changed --------//
//
// <int> x1, y1, x2, y2 - the area, in pixels of the world
//
void SimEventQueue::ground_changed(int x1, int y1, int x2, int y2)
{
	SimEvent* eventPtr = add(SIM_GROUND);

	if( !eventPtr )
		return;

	eventPtr->area.x1 = x1;
	eventPtr->area.y1 = y1;
	eventPtr->area.x2 = x2;
	eventPtr->area.y2 = y2;
}
//-------- End of function SimEventQueue::ground_changed ---------//


//------- Begin of function SimEventQueue::power_changed --------//
//
void SimEventQueue::power_changed()
{
	if( event_count==0 || event_array[event_count-1].type != SIM_POWER )		// once is enough
		add(SIM_POWER);
}
//-------- End of function SimEventQueue::power_changed ---------//


//------- Begin of function SimEventQueue::explored --------//
//
// <int> xLoc1, xLoc2, yLoc - the locations that have just been explored
//
void SimEventQueue::explored(int xLoc1, int xLoc2, int yLoc)
{
	SimEvent* eventPtr = add(SIM_EXPLORED);

	if( !eventPtr )
		return;

	eventPtr->area.x1 = xLoc1;
	eventPtr->area.x2 = xLoc2;
	eventPtr->area.y1 = eventPtr->area.y2 = yLoc;
}
//-------- End of function SimEventQueue::explored ---------//


//------- Begin of function SimEventQueue::view_normal --------//
//
void SimEventQueue::view_normal()
{
	add(SIM_VIEW_NORMAL);
}
//-------- End of function SimEventQueue::view_normal ---------//


//------- Begin of function SimEventQueue::packet_time --------//
//
void SimEventQueue::packet_time(unsigned long deliveryTime, unsigned long curTime)
{
	SimEvent* eventPtr = add(SIM_PACKET_TIME);

	if( !eventPtr )
		return;

	eventPtr->packet.delivery_time = deliveryTime;
	eventPtr->packet.cur_time      = curTime;
}
//-------- End of function SimEventQueue::packet_time ---------//


//------- Begin of function SimEventQueue::packet_resent --------//
//
void SimEventQueue::packet_resent()
{
	add(SIM_PACKET_RESENT);
}
//-------- End of function SimEventQueue::packet_resent ---------//


//------- Begin of function SimEventQueue::store_result --------//
//
// Two things that only matter to a panel are saved with the game, even if nobody is
// looking at it: the worker who is highlighted in each firm, and the result of the last
// bribe. Whoever empties the queue has to call this function with each event.
//
void SimEventQueue::store_result(const SimEvent& event)
{
	if( event.type != SIM_OBJECT || event.object.type != SIM_FIRM )
		return;

	//--- each firm remembers the worker who is highlighted, even if it is not the selected one ---//

	if( event.object.change == SIM_WORKER_LEFT && !firm_array.is_deleted(event.object.recno) )
	{
		Firm* firmPtr = firm_array[event.object.recno];

		if( firmPtr->selected_worker_id > event.object.para || firmPtr->selected_worker_id == event.object.para2 )
			firmPtr->selected_worker_id--;
	}

	if( event.object.change == SIM_BRIBED )
		Firm::bribe_result = event.object.para;
}
//-------- End of function SimEventQueue::store_result ---------//
