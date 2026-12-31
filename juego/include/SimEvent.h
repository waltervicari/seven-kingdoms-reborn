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

//Filename    : SimEvent.h
//Description : What the simulation tells to whoever is showing it
//
// The rules of the game don't draw, don't play sounds and don't touch what the
// player has selected: they add an event to this queue. Whoever shows the game
// empties it after each step (Sys::process) and after the orders which are applied
// between two steps. For the 2D interface it is SimView.
//
// The queue is not a part of the game: it is not saved, it is not in the checksums
// and it never uses a random number. If nobody empties it, or if there is no room,
// the events are lost and the game goes on in the same way.

#ifndef __SIMEVENT_H
#define __SIMEVENT_H

//--------- Define constant ----------//

enum { SIM_EVENT_MAX  = 4096,
		 SIM_EVENT_ROOM = 512,			// the sounds leave this room for the other events
		 SIM_SOUND_NAME_LEN = 8,
	  };

//------- Define types of event -------//

enum SimEventType
{
	SIM_OBJECT,				// something has happened to an object
	SIM_SOUND,
	SIM_SELECT_NONE,		// some units of the player are coming out: forget what was selected, and select them
	SIM_SELECT_UNIT,		// one of them
	SIM_SELECT_ONLY,		// a ship has sailed out: select it, if the player was looking at its harbor
	SIM_GROUND,				// the ground of an area has changed: a building has been added or removed
	SIM_POWER,				// the kingdoms have influence over other places
	SIM_EXPLORED,			// some locations have been explored, all in a row
	SIM_VIEW_NORMAL,		// the report cannot be displayed any more: go back to the map
	SIM_PACKET_TIME,		// multiplayer: how long a packet has taken
	SIM_PACKET_RESENT,	// multiplayer: a lost packet has been sent again
};

//------- Define types of object -------//

enum SimObjectType
{
	SIM_UNIT,
	SIM_FIRM,
	SIM_TOWN,
	SIM_SITE,
	SIM_NATION,
};

//------- Define what may happen to an object -------//

enum SimChange
{
	SIM_UPDATED,			// some of its values are different
	SIM_CHANGED,			// what it has, or what it is doing, is different
	SIM_RENEWED,			// it is not what it was, as when it belongs to another kingdom. [para] SIM_UNIT: its former kingdom
	SIM_DELETED,			// it doesn't exist any more. Its recno may be used again in the same step. [para] SIM_NATION: 1 if it was the player's

	SIM_HIDDEN,				// SIM_UNIT: it is not on the map any more
	SIM_ARRIVED,			// SIM_UNIT: it has got into the place where it was going, or it has tried to
	SIM_WORKERS,			// SIM_FIRM: the workers or their skills
	SIM_WORKER_LEFT,		// SIM_FIRM: a worker is no longer there. <para> its worker id. <para2> how many there were
	SIM_HIRE_LEFT,			// SIM_FIRM: some people have left the inn. <para> bit 0 is the first record of the list, before any of them left
	SIM_BRIBED,				// SIM_FIRM: a spy has tried to bribe somebody there. <para> BRIBE_SUCCEED or BRIBE_FAIL
	SIM_ASSASSINATED,		// SIM_FIRM: a spy of the player has tried to kill the overseer. <para> ASSASSINATE_???
	SIM_RESIGNED,			// SIM_UNIT: a player has disbanded it while it was on the map. SIM_DELETED comes next
	SIM_FRIGHTENED,		// SIM_UNIT: the power of a god has just lowered its loyalty. <para> recno of the god
};

//--------- Define types of sound ----------//

enum SimSoundType
{
	SIM_SOUND_NEAR,		// heard if it is near the view
	SIM_SOUND_FAR,			// always heard, louder if it is near
	SIM_SOUND_AMBIENT,	// as SIM_SOUND_FAR, and the name is the one of the effect
	SIM_SOUND_NOTICE,		// it has no location, and the name is the one of the effect
};

//--------- Define struct SimEvent ----------//

struct SimEvent
{
	char type;

	union
	{
		struct					// SIM_OBJECT, SIM_SELECT_UNIT (para: 1 - the one that leads them) and SIM_SELECT_ONLY (para: recno of the harbor)
		{
			char  type;
			char  change;
			short recno;
			short para;
			short para2;
		} object;

		struct					// SIM_SOUND, see SERes::sound()
		{
			char  type;
			char  subject_type;
			char  object_type;
			short subject_id;
			short object_id;
			short x_loc, y_loc;
			short frame;
			char  name[SIM_SOUND_NAME_LEN+1];
		} sound;

		struct					// SIM_GROUND, in pixels of the world. SIM_EXPLORED, in locations
		{
			short x1, y1, x2, y2;
		} area;

		struct					// SIM_PACKET_TIME, in milliseconds
		{
			unsigned long delivery_time;
			unsigned long cur_time;
		} packet;
	};
};

//--------- Define class SimEventQueue ----------//

class SimEventQueue
{
public:
	int   event_count;
	int   lost_count;			// how many events have been lost since it was emptied, without the sounds

private:
	SimEvent event_array[SIM_EVENT_MAX];

public:
	void  clear()							{ event_count = 0; lost_count = 0; }
	SimEvent& operator[](int i)		{ return event_array[i]; }		// from 0

	static void store_result(const SimEvent& event);

	//------- functions for the rules --------//

	void  object(SimObjectType objectType, int objectRecno, SimChange change, int para=0, int para2=0);

	void  sound(int xLoc, int yLoc, int frame, char subjectType, int subjectId, const char* action, char objectType=0, int objectId=0);
	void  far_sound(int xLoc, int yLoc, int frame, char subjectType, int subjectId, const char* action, char objectType=0, int objectId=0);
	void  ambient_sound(int xLoc, int yLoc, const char* effectName);
	void  notice_sound(const char* effectName);

	void  select_none();
	void  select_unit(int unitRecno, int isLeader=0);
	void  select_only(int unitRecno, int harborRecno);

	void  ground_changed(int x1, int y1, int x2, int y2);
	void  power_changed();
	void  explored(int xLoc1, int xLoc2, int yLoc);
	void  view_normal();

	void  packet_time(unsigned long deliveryTime, unsigned long curTime);
	void  packet_resent();

private:
	SimEvent* add(SimEventType eventType);
	void  add_sound(SimSoundType soundType, int xLoc, int yLoc, int frame, char subjectType, int subjectId, const char* name, char objectType, int objectId);
};

extern SimEventQueue sim_events;

//--------------------------------------------//

#endif
