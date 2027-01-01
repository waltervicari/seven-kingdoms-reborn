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
 *
 */

//Filename    : RemoteCheck.cpp
//Description : What the game accepts from the other players
//
// Anybody can write a program that talks like the game, so nothing that arrives is trusted. There are two questions:
//
// - Is it something that the game could have sent? See remote_packet_kind(). If it is not, whoever sent it is out, as if
//   the connection had been cut.
// - Can that kingdom give this order now? See RemoteMsg::is_allowed(). If it cannot, the order is ignored. This happens
//   to honest players too: the unit died while the order was on its way.
//
// Every PC has to answer the same, or they would not be playing the same game any more. So nothing here can depend on
// who is playing on this PC, on the time or on the settings, and misc.random() cannot be used.

#include <ALL.h>
#include <CRC.h>
#include <OCONFIG.h>
#include <OF_CAMP.h>
#include <OF_BASE.h>
#include <OF_FACT.h>
#include <OF_HARB.h>
#include <OF_INN.h>
#include <OF_MARK.h>
#include <OF_RESE.h>
#include <OF_WAR.h>
#include <OFIRMALL.h>
#include <OFIRMRES.h>
#include <OGAME.h>
#include <OGODRES.h>
#include <ONATION.h>
#include <OREMOTE.h>
#include <OSPY.h>
#include <OTALKRES.h>
#include <OTECHRES.h>
#include <OTOWN.h>
#include <OU_CARA.h>
#include <OU_GOD.h>
#include <OU_MARI.h>
#include <OUNIT.h>
#include <OUNITRES.h>
#include <OWORLD.h>

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <vector>

//------------------- the size of each message ------------------//

enum { S = sizeof(short) };

// What the game never sends: orders that it no longer uses, and the ones for a lobby that is not this one
enum { NEVER = -1, TEXT = -2, ANY = -3 };

enum { MAX_SPEED = 99 };

struct MsgShape
{
	short	size;				// of the data. In a list of units, without the units
	short	count_at;		// which <short> says how many units follow, or -1
};

static const MsgShape shape_array[] =
{
	{ sizeof(uint32_t)+S, -1 },	// MSG_QUEUE_HEADER
	{ S, -1 },							// MSG_QUEUE_TRAILER
	{ NEVER, -1 },						// MSG_NEW_NATION
	{ NEVER, -1 },						// MSG_UPDATE_GAME_SETTING
	{ NEVER, -1 },						// MSG_START_GAME
	{ S, -1 },							// MSG_NEXT_FRAME
	{ NEVER, -1 },						// MSG_REQUEST_RESEND
	{ NEVER, -1 },						// MSG_TELL_SEND_TIME
	{ S, -1 },							// MSG_SET_SPEED
	{ S+sizeof(int32_t), -1 },		// MSG_TELL_RANDOM_SEED
	{ sizeof(uint32_t), -1 },		// MSG_REQUEST_SAVE
	{ 2*S, -1 },						// MSG_PLAYER_QUIT

	{ 1*S, 0 },							// MSG_UNIT_STOP
	{ 4*S, 2 },							// MSG_UNIT_MOVE
	{ 1*S, 0 },							// MSG_UNIT_SET_FORCE_MOVE
	{ 5*S, 3 },							// MSG_UNIT_ATTACK
	{ 4*S, 2 },							// MSG_UNIT_ASSIGN
	{ NEVER, -1 },						// MSG_UNIT_CHANGE_NATION
	{ 4*S, -1 },						// MSG_UNIT_BUILD_FIRM
	{ 3*S, -1 },						// MSG_UNIT_BURN
	{ 4*S, 2 },							// MSG_UNITS_SETTLE
	{ NEVER, -1 },						// MSG_UNIT_SET_GUARD
	{ 2*S, -1 },						// MSG_UNIT_SET_RANK
	{ NEVER, -1 },						// MSG_UNIT_DISMOUNT
	{ 2*S, -1 },						// MSG_UNIT_REWARD
	{ NEVER, -1 },						// MSG_UNITS_TRANSFORM
	{ 2*S, -1 },						// MSG_UNIT_RESIGN
	{ 5*S, 3 },							// MSG_UNITS_ASSIGN_TO_SHIP
	{ 4*S, 2 },							// MSG_UNITS_SHIP_TO_BEACH
	{ 2*S, -1 },						// MSG_UNIT_SUCCEED_KING
	{ 1*S, 0 },							// MSG_UNITS_RETURN_CAMP
	{ 3*S, -1 },						// MSG_U_CARA_CHANGE_GOODS
	{ 4*S, -1 },						// MSG_U_CARA_SET_STOP
	{ 2*S, -1 },						// MSG_U_CARA_DEL_STOP
	{ NEVER, -1 },						// MSG_U_CARA_SELECTED
	{ 2*S, -1 },						// MSG_U_SHIP_UNLOAD_UNIT
	{ 1*S, -1 },						// MSG_U_SHIP_UNLOAD_ALL_UNITS
	{ 3*S, -1 },						// MSG_U_SHIP_CHANGE_GOODS
	{ 4*S, -1 },						// MSG_U_SHIP_SET_STOP
	{ 2*S, -1 },						// MSG_U_SHIP_DEL_STOP
	{ 2*S, -1 },						// MSG_U_SHIP_CHANGE_MODE
	{ NEVER, -1 },						// MSG_U_SHIP_SELECTED
	{ 4*S, -1 },						// MSG_U_GOD_CAST
	{ 3*S, -1 },						// MSG_UNIT_SPY_NATION
	{ NEVER, -1 },						// MSG_UNIT_SPY_NOTIFY_CLOAKED_NATION
	{ 2*S, -1 },						// MSG_UNIT_CHANGE_AGGRESSIVE_MODE
	{ 2*S, -1 },						// MSG_SPY_CHANGE_NOTIFY_FLAG
	{ 2*S, -1 },						// MSG_SPY_ASSASSINATE
	{ 3*S, 2 },							// MSG_UNIT_ADD_WAY_POINT

	{ 1*S, -1 },						// MSG_FIRM_SELL
	{ 1*S, -1 },						// MSG_FIRM_CANCEL
	{ 1*S, -1 },						// MSG_FIRM_DESTRUCT
	{ NEVER, -1 },						// MSG_FIRM_SET_REPAIR
	{ NEVER, -1 },						// MSG_FIRM_TRAIN_LEVEL
	{ 2*S, -1 },						// MSG_FIRM_MOBL_WORKER
	{ 1*S, -1 },						// MSG_FIRM_MOBL_ALL_WORKERS
	{ 1*S, -1 },						// MSG_FIRM_MOBL_OVERSEER
	{ 1*S, -1 },						// MSG_FIRM_MOBL_BUILDER
	{ 3*S, -1 },						// MSG_FIRM_TOGGLE_LINK_FIRM
	{ 3*S, -1 },						// MSG_FIRM_TOGGLE_LINK_TOWN
	{ 4*S, -1 },						// MSG_FIRM_PULL_TOWN_PEOPLE
	{ 3*S, -1 },						// MSG_FIRM_SET_WORKER_HOME
	{ 4*S, -1 },						// MSG_FIRM_BRIBE
	{ 2*S, -1 },						// MSG_FIRM_CAPTURE
	{ 2*S, -1 },						// MSG_FIRM_REWARD
	{ 1*S, -1 },						// MSG_F_CAMP_PATROL
	{ 2*S, -1 },						// MSG_F_CAMP_TOGGLE_PATROL
	{ 8*S, -1 },						// MSG_F_INN_HIRE
	{ 2*S, -1 },						// MSG_F_MARKET_SCRAP
	{ 1*S, -1 },						// MSG_F_MARKET_HIRE_CARA
	{ 2*S, -1 },						// MSG_F_RESEARCH_START
	{ 3*S, -1 },						// MSG_F_WAR_BUILD_WEAPON
	{ 3*S, -1 },						// MSG_F_WAR_CANCEL_WEAPON
	{ 1*S, -1 },						// MSG_F_WAR_SKIP_WEAPON
	{ 3*S, -1 },						// MSG_F_HARBOR_BUILD_SHIP
	{ 2*S, -1 },						// MSG_F_HARBOR_SAIL_SHIP
	{ 1*S, -1 },						// MSG_F_HARBOR_SKIP_SHIP
	{ 2*S, -1 },						// MSG_F_FACTORY_CHG_PROD
	{ NEVER, -1 },						// MSG_F_BASE_MOBL_PRAYER
	{ 1*S, -1 },						// MSG_F_BASE_INVOKE_GOD

	{ 4*S, -1 },						// MSG_TOWN_RECRUIT
	{ 1*S, -1 },						// MSG_TOWN_SKIP_RECRUIT
	{ 4*S, -1 },						// MSG_TOWN_MIGRATE
	{ 1*S, -1 },						// MSG_TOWN_COLLECT_TAX
	{ 1*S, -1 },						// MSG_TOWN_REWARD
	{ 3*S, -1 },						// MSG_TOWN_TOGGLE_LINK_FIRM
	{ 3*S, -1 },						// MSG_TOWN_TOGGLE_LINK_TOWN
	{ 2*S, -1 },						// MSG_TOWN_AUTO_TAX
	{ 2*S, -1 },						// MSG_TOWN_AUTO_GRANT
	{ 2*S, -1 },						// MSG_TOWN_GRANT_INDEPENDENT

	{ 3*S, -1 },						// MSG_WALL_BUILD
	{ 3*S, -1 },						// MSG_WALL_DESTRUCT

	{ 1*S, -1 },						// MSG_SPY_CYCLE_ACTION
	{ 1*S, -1 },						// MSG_SPY_LEAVE_TOWN
	{ 1*S, -1 },						// MSG_SPY_LEAVE_FIRM
	{ 1*S, -1 },						// MSG_SPY_CAPTURE_FIRM
	{ 1*S, -1 },						// MSG_SPY_DROP_IDENTITY
	{ 1*S, -1 },						// MSG_SPY_REWARD
	{ 1*S, -1 },						// MSG_SPY_EXPOSED

	{ sizeof(TalkMsg), -1 },		// MSG_SEND_TALK_MSG
	{ sizeof(int32_t)+2, -1 },		// MSG_REPLY_TALK_MSG
	{ 2*S, -1 },						// MSG_NATION_CONTACT
	{ 3*S, -1 },						// MSG_NATION_SET_SHOULD_ATTACK
	{ TEXT, -1 },						// MSG_CHAT

	{ ANY, -1 },						// MSG_COMPARE_NATION
	{ ANY, -1 },						// MSG_COMPARE_UNIT
	{ ANY, -1 },						// MSG_COMPARE_FIRM
	{ ANY, -1 },						// MSG_COMPARE_TOWN
	{ ANY, -1 },						// MSG_COMPARE_BULLET
	{ ANY, -1 },						// MSG_COMPARE_REBEL
	{ ANY, -1 },						// MSG_COMPARE_SPY
	{ ANY, -1 },						// MSG_COMPARE_TALK

	{ 2*S, -1 },						// MSG_U_CARA_COPY_ROUTE
	{ sizeof(CRC_TYPE), -1 },		// MSG_COMPARE_CRC
	{ 2*S, -1 },						// MSG_U_SHIP_COPY_ROUTE
	{ 1*S, -1 },						// MSG_FIRM_REQ_BUILDER
	{ 1*S, -1 },						// MSG_F_MARKET_RESTOCK
	{ 3*S+HUMAN_NAME_LEN+1, -1 },	// MSG_NEW_KINGDOM
};

static_assert( sizeof(shape_array)/sizeof(shape_array[0]) == REMOTE_MSG_TYPE_COUNT, "a message without its size" );
static_assert( sizeof(TalkMsg) == 18 && sizeof(short) == 2 && sizeof(int) == 4, "Windows and Linux have to send the same" );

template <class T> static T take(const char *from)
{
	T value;
	memcpy(&value, from, sizeof(value));
	return value;
}

static int is_known(uint32_t id)
{
	return id >= FIRST_REMOTE_MSG_ID && id < LAST_REMOTE_MSG_ID;
}

// Whether that is a whole message of that type. The ones that are never sent are not.
static int is_well_formed(uint32_t id, const char *data, int size)
{
	if( !is_known(id) || size < 0 )
		return 0;

	const MsgShape &shape = shape_array[id-FIRST_REMOTE_MSG_ID];

	switch( shape.size )
	{
	case NEVER:
		return 0;
	case TEXT:			// <to> <from> and the text, which has to end
		return size > 2*S && size <= int(2*S+CHAT_STR_LEN+1) && !data[size-1];
	case ANY:
		return size >= S;
	}

	if( size < shape.size )
		return 0;
	int count = shape.count_at < 0 ? 0 : take<short>(data + shape.count_at*S);
	return count >= 0 && size == shape.size + count*S;
}

//--------- Begin of function RemoteQueue::validate_queue ---------//
//
// Whether it can be read from start to the end: no message goes further than the queue, or is smaller than what
// it says to be. Messages with id 0 have already been processed.
//
int RemoteQueue::validate_queue(int start)
{
	for( int at = start ; at < queued_size ; )
	{
		if( at < 0 || queued_size - at < int(sizeof(uint16_t) + sizeof(uint32_t)) )
			return 0;

		int size = take<uint16_t>(queue_buf+at);
		at += sizeof(uint16_t);
		if( size < int(sizeof(uint32_t)) || size > queued_size - at )
			return 0;

		uint32_t id = take<uint32_t>(queue_buf+at);
		if( id && !(is_known(id) && shape_array[id-FIRST_REMOTE_MSG_ID].size == NEVER) )		// those are not processed
		{
			if( !is_well_formed(id, queue_buf+at+sizeof(uint32_t), size-sizeof(uint32_t)) )
				return 0;
		}
		at += size;
	}
	return 1;
}
//---------- End of function RemoteQueue::validate_queue ----------//


//--------- Begin of function remote_packet_kind ---------//
//
// What another player has sent:
//
// - the orders of a frame: MSG_QUEUE_HEADER, the orders, MSG_NEXT_FRAME and MSG_QUEUE_TRAILER, all from that player
// - one of the few messages that do not wait for a frame, alone
//
// <char*> data, <int> size - the packet
// <int>   nationRecno      - the kingdom of who has sent it. Nobody can speak for another one
// <uint32_t*> frame        - for the frame it is, if it is one
//
// return : <int> REMOTE_PACKET_BAD, REMOTE_PACKET_FREE or REMOTE_PACKET_FRAME
//
int remote_packet_kind(const char *data, int size, int nationRecno, uint32_t *frame)
{
	enum { START, ORDERS, READY, END } step = START;

	for( int at = 0 ; at < size ; )
	{
		if( size > MAX_REMOTE_PACKET || step == END || size - at < int(sizeof(uint16_t) + sizeof(uint32_t)) )
			return REMOTE_PACKET_BAD;

		int msgSize = take<uint16_t>(data+at);
		at += sizeof(uint16_t);
		if( msgSize < int(sizeof(uint32_t)) || msgSize > size - at )
			return REMOTE_PACKET_BAD;

		uint32_t id = take<uint32_t>(data+at);
		const char *msg = data + at + sizeof(uint32_t);
		if( !is_well_formed(id, msg, msgSize-sizeof(uint32_t)) )
			return REMOTE_PACKET_BAD;
		at += msgSize;

		switch( id )
		{
		case MSG_QUEUE_HEADER:
			if( step != START || take<short>(msg+sizeof(uint32_t)) != nationRecno )
				return REMOTE_PACKET_BAD;
			*frame = take<uint32_t>(msg);
			step = ORDERS;
			break;

		case MSG_NEXT_FRAME:
			if( step != ORDERS || take<short>(msg) != nationRecno )
				return REMOTE_PACKET_BAD;
			step = READY;
			break;

		case MSG_QUEUE_TRAILER:
			if( step != READY || take<short>(msg) != nationRecno )
				return REMOTE_PACKET_BAD;
			step = END;
			break;

		case MSG_SET_SPEED:
			if( take<short>(msg) < 0 || take<short>(msg) > MAX_SPEED )
				return REMOTE_PACKET_BAD;
			if( step == START )
				return at == size ? REMOTE_PACKET_FREE : REMOTE_PACKET_BAD;
			return REMOTE_PACKET_BAD;

		case MSG_PLAYER_QUIT:
			if( take<short>(msg) != nationRecno )
				return REMOTE_PACKET_BAD;
			if( step == START )
				return at == size ? REMOTE_PACKET_FREE : REMOTE_PACKET_BAD;
			// without break: it can also go with the orders

		default:
			if( step != ORDERS )
				return REMOTE_PACKET_BAD;
		}
	}

	return step == END ? REMOTE_PACKET_FRAME : REMOTE_PACKET_BAD;
}
//---------- End of function remote_packet_kind ----------//


//------------------- who can order what ------------------//

static Unit *a_unit(int recno)
{
	return recno >= 1 && recno <= unit_array.size() && !unit_array.is_deleted(recno) ? unit_array[recno] : NULL;
}

static Firm *a_firm(int recno)
{
	return recno >= 1 && recno <= firm_array.size() && !firm_array.is_deleted(recno) ? firm_array[recno] : NULL;
}

static Town *a_town(int recno)
{
	return recno >= 1 && recno <= town_array.size() && !town_array.is_deleted(recno) ? town_array[recno] : NULL;
}

static int is_nation_there(int recno)
{
	return recno >= 1 && recno <= nation_array.size() && !nation_array.is_deleted(recno);
}

static int is_in(int value, int low, int high)
{
	return value >= low && value <= high;
}

static int is_on_map(int x, int y)
{
	return x >= 0 && y >= 0 && x < MAX_WORLD_X_LOC && y < MAX_WORLD_Y_LOC;
}

static int unit_class(Unit *unitPtr)
{
	return unit_res[unitPtr->unit_id]->unit_class;
}

static int is_person(Unit *unitPtr)
{
	return unit_class(unitPtr) == UNIT_CLASS_HUMAN && unitPtr->race_id;
}

// On the map, and it obeys that kingdom. Also its spies, whatever they wear
static Unit *my_unit(int recno)
{
	Unit *unitPtr = a_unit(recno);
	return unitPtr && unitPtr->is_visible() && unitPtr->is_nation(remote.nation_processing) ? unitPtr : NULL;
}

static Firm *my_firm(int recno, int firmId=0)
{
	Firm *firmPtr = a_firm(recno);
	return firmPtr && firmPtr->nation_recno == remote.nation_processing && (!firmId || firmPtr->firm_id == firmId) ? firmPtr : NULL;
}

static Town *my_town(int recno)
{
	Town *townPtr = a_town(recno);
	return townPtr && townPtr->nation_recno == remote.nation_processing ? townPtr : NULL;
}

static Spy *my_spy(int recno)
{
	Spy *spyPtr = recno >= 1 && recno <= spy_array.size() && !spy_array.is_deleted(recno) ? spy_array[recno] : NULL;
	return spyPtr && spyPtr->true_nation_recno == remote.nation_processing ? spyPtr : NULL;
}

static int is_worker(Firm *firmPtr, int workerId)
{
	return firmPtr->worker_array && is_in(workerId, 1, firmPtr->worker_count);
}

static int is_caravan(Unit *unitPtr)
{
	return unitPtr && unit_class(unitPtr) == UNIT_CLASS_CARAVAN;
}

static int is_ship(Unit *unitPtr)
{
	return unitPtr && unit_class(unitPtr) == UNIT_CLASS_SHIP;
}

static int is_trading_ship(Unit *unitPtr)
{
	return is_ship(unitPtr) && unit_res[unitPtr->unit_id]->carry_goods_capacity > 0;
}

static int can_say(const TalkMsg *msg)
{
	int from = msg->from_nation_recno, to = msg->to_nation_recno, para1 = msg->talk_para1, para2 = msg->talk_para2;

	if( from != remote.nation_processing || to == from || !is_nation_there(to) || !is_in(msg->talk_id, 1, MAX_TALK_TYPE) )
		return 0;

	Nation *nationPtr = nation_array[from];
	if( !nationPtr->get_relation(to)->has_contact || !talk_res.can_send_any_msg(to, from) )
		return 0;

	switch( msg->talk_id )
	{
	case TALK_REQUEST_TRADE_EMBARGO:
	case TALK_REQUEST_DECLARE_WAR:
		return is_nation_there(para1) && para1 != from && para1 != to;

	case TALK_REQUEST_BUY_FOOD:
		return is_in(para1, 1, 4000) && is_in(para2, 1, 20);

	case TALK_GIVE_TRIBUTE:
	case TALK_GIVE_AID:
		return is_in(para1, 1, 4000) && nationPtr->cash >= para1;

	case TALK_DEMAND_TRIBUTE:
	case TALK_DEMAND_AID:
		return is_in(para1, 1, 4000);

	case TALK_GIVE_TECH:
		return is_in(para1, 1, tech_res.tech_count) && is_in(para2, 0, tech_res[para1]->get_nation_tech_level(from));

	case TALK_DEMAND_TECH:
		return is_in(para1, 1, tech_res.tech_count) && is_in(para2, 0, 3);

	case TALK_REQUEST_SURRENDER:
		return is_in(para1, 1, 5000) && nationPtr->cash >= para1*10;
	}
	return 1;
}

static int can_answer(int recno, int reply)
{
	if( talk_res.is_talk_msg_deleted(recno) || (reply != REPLY_ACCEPT && reply != REPLY_REJECT) )
		return 0;
	TalkMsg *msg = talk_res.get_talk_msg(recno);
	return msg->to_nation_recno == remote.nation_processing && talk_res.can_reply_talk_msg(recno)
		&& (reply == REPLY_REJECT || msg->can_accept());
}

static int can_cast(Unit *unitPtr, int power)
{
	if( !unitPtr || unit_class(unitPtr) != UNIT_CLASS_GOD )
		return 0;
	int godId = ((UnitGod *)unitPtr)->god_id;
	return is_in(godId, 1, MAX_GOD) && god_res[godId]->can_cast_power && is_in(power, 1, godId == GOD_VIKING ? 2 : 1);
}

//--------- Begin of function RemoteMsg::data_size ---------//
//
// The messages are always in a queue, or in what new_msg() gives: their size is just before them.
//
int RemoteMsg::data_size()
{
	return take<uint16_t>((char *)this - sizeof(uint16_t)) - int(sizeof(uint32_t));
}
//---------- End of function RemoteMsg::data_size ----------//


//--------- Begin of function RemoteMsg::load ---------//
//
// How much work the order can be, more or less: how many units it is for. See Remote::process_receive_queue().
//
int RemoteMsg::load()
{
	if( !is_well_formed(id, data_buf, data_size()) )
		return 1;
	int countAt = shape_array[id-FIRST_REMOTE_MSG_ID].count_at;
	return countAt < 0 ? 1 : 1 + take<short>(data_buf + countAt*S);
}
//---------- End of function RemoteMsg::load ----------//


//--------- Begin of function RemoteMsg::is_allowed ---------//
//
// Whether the kingdom whose orders are being processed can give this one now. It looks at everything that the
// order brings: what does not exist, is not theirs or is not one of the choices cannot reach the rest of the game.
//
int RemoteMsg::is_allowed()
{
	if( !is_well_formed(id, data_buf, data_size()) )
		return 0;

	const int nationRecno = remote.nation_processing;
	const short *p = (short *)data_buf;

	//------ these do not need a kingdom -------//

	switch( id )
	{
	case MSG_NEXT_FRAME:
		return is_in(p[0], 1, MAX_NATION);		// the first ones come before the kingdoms: see init_receive_queue()
	case MSG_SET_SPEED:
		return is_in(p[0], 0, MAX_SPEED);
	case MSG_PLAYER_QUIT:
		return is_nation_there(p[0]) && (!nationRecno || p[0] == nationRecno);
	case MSG_REQUEST_SAVE:
		return 1;
	case MSG_NEW_KINGDOM:
		return remote.is_open && is_nation_there(nationRecno) && Remote::can_order_kingdoms(nationRecno) && is_in(p[0], 2, int(sizeof(remote.had_kingdom))-1) && !remote.had_kingdom[p[0]]
			&& is_in(p[1], 1, MAX_RACE) && is_in(p[2], 1, MAX_COLOR_SCHEME) && !data_buf[3*S+HUMAN_NAME_LEN];
	}

	if( !is_nation_there(nationRecno) )
		return 0;

	Nation *nationPtr = nation_array[nationRecno];
	Unit   *unitPtr;
	Firm   *firmPtr;
	Town   *townPtr;
	Spy    *spyPtr;

	switch( id )
	{
	//------------- units ------------//

	case MSG_UNIT_STOP:						// what is in the lists: see validate_selected_unit_array()
	case MSG_UNIT_SET_FORCE_MOVE:
	case MSG_UNITS_RETURN_CAMP:
		return 1;

	case MSG_UNIT_MOVE:
	case MSG_UNIT_ASSIGN:
	case MSG_UNITS_SETTLE:
	case MSG_UNITS_SHIP_TO_BEACH:
	case MSG_UNIT_ADD_WAY_POINT:
		return is_on_map(p[0], p[1]);

	case MSG_UNIT_ATTACK:
		return is_on_map(p[0], p[1]) && p[2] >= 0;

	case MSG_UNITS_ASSIGN_TO_SHIP:
		unitPtr = my_unit(p[2]);
		return is_on_map(p[0], p[1]) && is_ship(unitPtr) && unit_res[unitPtr->unit_id]->carry_unit_capacity > 0;

	case MSG_UNIT_BUILD_FIRM:
		unitPtr = my_unit(p[0]);
		if( !unitPtr || unitPtr->nation_recno != nationRecno || !is_person(unitPtr) || !is_in(p[3], 1, MAX_FIRM_TYPE) )
			return 0;
		return is_on_map(p[1], p[2]) && is_on_map(p[1]+firm_res[p[3]]->loc_width-1, p[2]+firm_res[p[3]]->loc_height-1)
			&& firm_res[p[3]]->can_build(p[0]);

	case MSG_UNIT_BURN:
		unitPtr = my_unit(p[0]);
		return unitPtr && is_person(unitPtr) && is_on_map(p[1], p[2]);

	case MSG_UNIT_SET_RANK:
		unitPtr = my_unit(p[0]);
		return unitPtr && unitPtr->nation_recno == nationRecno && is_person(unitPtr)
			&& (unitPtr->rank_id == RANK_GENERAL || (unitPtr->rank_id == RANK_SOLDIER && unitPtr->skill.skill_id == SKILL_LEADING));

	case MSG_UNIT_REWARD:
		unitPtr = my_unit(p[0]);
		return unitPtr && p[1] == nationRecno && is_person(unitPtr) && unitPtr->rank_id != RANK_KING;

	case MSG_UNIT_RESIGN:
		unitPtr = my_unit(p[0]);
		return unitPtr && p[1] == nationRecno && unitPtr->can_resign();

	case MSG_UNIT_SUCCEED_KING:
		unitPtr = my_unit(p[0]);
		return unitPtr && p[1] == nationRecno && unitPtr->nation_recno == nationRecno && is_person(unitPtr) && !nationPtr->king_unit_recno;

	case MSG_U_GOD_CAST:
		return is_on_map(p[1], p[2]) && can_cast(my_unit(p[0]), p[3]);

	case MSG_UNIT_SPY_NATION:
		unitPtr = my_unit(p[0]);
		if( !unitPtr || p[2] || (p[1] && !is_nation_there(p[1])) )
			return 0;
		return unitPtr->spy_recno && my_spy(unitPtr->spy_recno) && (p[1] == nationRecno || unitPtr->can_spy_change_nation());

	case MSG_UNIT_CHANGE_AGGRESSIVE_MODE:
		return my_unit(p[0]) && is_in(p[1], 0, 1);

	//------------- caravans and ships ------------//

	case MSG_U_CARA_CHANGE_GOODS:
		return is_caravan(my_unit(p[0])) && is_in(p[1], 1, MAX_STOP_FOR_CARAVAN) && is_in(p[2], AUTO_PICK_UP, NO_PICK_UP);

	case MSG_U_CARA_SET_STOP:
		return is_caravan(my_unit(p[0])) && is_in(p[1], 1, MAX_STOP_FOR_CARAVAN) && is_on_map(p[2], p[3]);

	case MSG_U_CARA_DEL_STOP:
		return is_caravan(my_unit(p[0])) && is_in(p[1], 1, MAX_STOP_FOR_CARAVAN);

	case MSG_U_CARA_COPY_ROUTE:
		return is_caravan(my_unit(p[0])) && is_caravan(my_unit(p[1]));

	case MSG_U_SHIP_CHANGE_GOODS:
		return is_trading_ship(my_unit(p[0])) && is_in(p[1], 1, MAX_STOP_FOR_SHIP) && is_in(p[2], AUTO_PICK_UP, NO_PICK_UP);

	case MSG_U_SHIP_SET_STOP:
		return is_trading_ship(my_unit(p[0])) && is_in(p[1], 1, MAX_STOP_FOR_SHIP) && is_on_map(p[2], p[3]);

	case MSG_U_SHIP_DEL_STOP:
		return is_trading_ship(my_unit(p[0])) && is_in(p[1], 1, MAX_STOP_FOR_SHIP);

	case MSG_U_SHIP_COPY_ROUTE:
		return is_trading_ship(my_unit(p[0])) && is_trading_ship(my_unit(p[1]));

	case MSG_U_SHIP_CHANGE_MODE:
		return is_ship(my_unit(p[0])) && is_in(p[1], 0, 1);

	case MSG_U_SHIP_UNLOAD_UNIT:
		unitPtr = my_unit(p[0]);
		return is_ship(unitPtr) && is_in(p[1], 1, ((UnitMarine *)unitPtr)->unit_count) && ((UnitMarine *)unitPtr)->can_unload_unit();

	case MSG_U_SHIP_UNLOAD_ALL_UNITS:
		unitPtr = my_unit(p[0]);
		return is_ship(unitPtr) && ((UnitMarine *)unitPtr)->can_unload_unit();

	//------------- any building ------------//

	case MSG_FIRM_SELL:
		firmPtr = my_firm(p[0]);
		return firmPtr && !firmPtr->under_construction && firmPtr->can_sell();

	case MSG_FIRM_CANCEL:
		firmPtr = my_firm(p[0]);
		return firmPtr && firmPtr->under_construction;

	case MSG_FIRM_DESTRUCT:
	case MSG_FIRM_REQ_BUILDER:
		return my_firm(p[0]) != NULL;

	case MSG_FIRM_MOBL_WORKER:
		firmPtr = my_firm(p[0]);
		return firmPtr && is_worker(firmPtr, p[1]);

	case MSG_FIRM_MOBL_ALL_WORKERS:
		firmPtr = my_firm(p[0]);
		return firmPtr && firmPtr->worker_array;

	case MSG_FIRM_MOBL_OVERSEER:
		firmPtr = my_firm(p[0]);
		return firmPtr && firmPtr->overseer_recno;

	case MSG_FIRM_MOBL_BUILDER:
		firmPtr = my_firm(p[0]);
		return firmPtr && firmPtr->builder_recno && !firmPtr->under_construction;

	case MSG_FIRM_TOGGLE_LINK_FIRM:
		firmPtr = my_firm(p[0]);
		return firmPtr && is_in(p[1], 1, firmPtr->linked_firm_count) && a_firm(firmPtr->linked_firm_array[p[1]-1])
			&& firmPtr->can_toggle_firm_link(firmPtr->linked_firm_array[p[1]-1]);

	case MSG_FIRM_TOGGLE_LINK_TOWN:
		firmPtr = my_firm(p[0]);
		return firmPtr && is_in(p[1], 1, firmPtr->linked_town_count) && a_town(firmPtr->linked_town_array[p[1]-1])
			&& firmPtr->can_toggle_town_link();

	case MSG_FIRM_PULL_TOWN_PEOPLE:
		firmPtr = my_firm(p[0]);
		if( !firmPtr || !firmPtr->worker_array || !my_town(p[1]) || !is_in(p[2], 0, MAX_RACE) )
			return 0;
		for( int i=0 ; i<firmPtr->linked_town_count ; i++ )
		{
			if( firmPtr->linked_town_array[i] == p[1] )
				return 1;
		}
		return 0;

	case MSG_FIRM_SET_WORKER_HOME:
		firmPtr = my_firm(p[0]);
		return firmPtr && a_town(p[1]) && is_worker(firmPtr, p[2]) && firm_res[firmPtr->firm_id]->live_in_town;

	case MSG_FIRM_BRIBE:
		firmPtr = a_firm(p[0]);
		spyPtr  = my_spy(p[1]);
		return firmPtr && spyPtr && spyPtr->spy_place == SPY_FIRM && spyPtr->spy_place_para == p[0]
			&& (p[2] ? is_worker(firmPtr, p[2]) : firmPtr->overseer_recno != 0) && is_in(p[3], 1, 4000) && nationPtr->cash >= p[3];

	case MSG_FIRM_CAPTURE:
		firmPtr = a_firm(p[0]);
		return firmPtr && p[1] == nationRecno && firmPtr->can_worker_capture(nationRecno);

	case MSG_FIRM_REWARD:
		firmPtr = my_firm(p[0]);
		return firmPtr && (p[1] ? is_worker(firmPtr, p[1]) : firmPtr->overseer_recno != 0) && nationPtr->cash >= REWARD_COST;

	//------------- each building ------------//

	case MSG_F_CAMP_PATROL:
		firmPtr = my_firm(p[0], FIRM_CAMP);
		return firmPtr && (firmPtr->overseer_recno || firmPtr->worker_count > 0);

	case MSG_F_CAMP_TOGGLE_PATROL:
		return my_firm(p[0], FIRM_CAMP) && is_in(p[1], 0, 1);

	case MSG_F_INN_HIRE:
		return my_firm(p[0], FIRM_INN) && p[7] == nationRecno;

	case MSG_F_MARKET_SCRAP:
		return my_firm(p[0], FIRM_MARKET) && is_in(p[1], 0, MAX_MARKET_GOODS-1);

	case MSG_F_MARKET_HIRE_CARA:
	case MSG_F_MARKET_RESTOCK:
		return my_firm(p[0], FIRM_MARKET) != NULL;

	case MSG_F_RESEARCH_START:
		return my_firm(p[0], FIRM_RESEARCH) && is_in(p[1], 1, tech_res.tech_count) && tech_res[p[1]]->can_research(nationRecno);

	case MSG_F_WAR_BUILD_WEAPON:
		return my_firm(p[0], FIRM_WAR_FACTORY) && is_in(p[1], 1, MAX_UNIT_TYPE) && p[2] > 0
			&& unit_res[p[1]]->unit_class == UNIT_CLASS_WEAPON && unit_res[p[1]]->get_nation_tech_level(nationRecno) > 0;

	case MSG_F_WAR_CANCEL_WEAPON:
		return my_firm(p[0], FIRM_WAR_FACTORY) && is_in(p[1], 1, MAX_UNIT_TYPE) && p[2] > 0;

	case MSG_F_WAR_SKIP_WEAPON:
		return my_firm(p[0], FIRM_WAR_FACTORY) != NULL;

	case MSG_F_HARBOR_BUILD_SHIP:		// with a minus, to take it out of the queue
		if( !my_firm(p[0], FIRM_HARBOR) || !p[1] || !is_in(p[1], -MAX_UNIT_TYPE, MAX_UNIT_TYPE) || p[2] <= 0 )
			return 0;
		return p[1] < 0 || (unit_res[p[1]]->unit_class == UNIT_CLASS_SHIP && unit_res[p[1]]->get_nation_tech_level(nationRecno) > 0);

	case MSG_F_HARBOR_SAIL_SHIP:			// whether it is there: see FirmHarbor::sail_ship()
	case MSG_F_HARBOR_SKIP_SHIP:
		return my_firm(p[0], FIRM_HARBOR) != NULL;

	case MSG_F_FACTORY_CHG_PROD:
		return my_firm(p[0], FIRM_FACTORY) && is_in(p[1], 1, MAX_PRODUCT+2);		// see RemoteMsg::factory_change_product()

	case MSG_F_BASE_INVOKE_GOD:
		return my_firm(p[0], FIRM_BASE) != NULL;

	//------------- towns ------------//

	case MSG_TOWN_RECRUIT:		// <skill> <race> <amount>. Skill -1: as it is. Race -1: take it out of the queue
		townPtr = my_town(p[0]);
		if( !townPtr || p[3] <= 0 )
			return 0;
		if( p[2] == -1 )
			return is_in(p[1], 1, MAX_TRAINABLE_SKILL);
		return is_in(p[2], 1, MAX_RACE) && (p[1] == -1 ? townPtr->can_recruit(p[2]) : is_in(p[1], 1, MAX_TRAINABLE_SKILL));

	case MSG_TOWN_SKIP_RECRUIT:
	case MSG_TOWN_COLLECT_TAX:
	case MSG_TOWN_REWARD:
		return my_town(p[0]) != NULL;

	case MSG_TOWN_MIGRATE:
		return my_town(p[0]) && my_town(p[1]) && p[0] != p[1] && is_in(p[2], 1, MAX_RACE) && is_in(p[3], 1, MAX_TOWN_POPULATION);

	case MSG_TOWN_TOGGLE_LINK_FIRM:
		townPtr = my_town(p[0]);
		return townPtr && is_in(p[1], 1, townPtr->linked_firm_count) && a_firm(townPtr->linked_firm_array[p[1]-1])
			&& townPtr->can_toggle_firm_link(townPtr->linked_firm_array[p[1]-1]);

	case MSG_TOWN_TOGGLE_LINK_TOWN:
		townPtr = my_town(p[0]);
		return townPtr && is_in(p[1], 1, townPtr->linked_town_count);

	case MSG_TOWN_AUTO_TAX:			// <town, or the kingdom with a minus> <loyalty>
	case MSG_TOWN_AUTO_GRANT:
		return (p[0] > 0 ? my_town(p[0]) != NULL : p[0] == -nationRecno) && is_in(p[1], 0, 100);

	case MSG_TOWN_GRANT_INDEPENDENT:
		return a_town(p[0]) && p[1] == nationRecno;

	case MSG_WALL_BUILD:
	case MSG_WALL_DESTRUCT:
		return p[0] == nationRecno && is_on_map(p[1], p[2]);

	//------------- spies ------------//

	case MSG_SPY_CHANGE_NOTIFY_FLAG:
		return my_spy(p[0]) && is_in(p[1], 0, 1);

	case MSG_SPY_ASSASSINATE:
		return my_spy(p[0]) && a_unit(p[1]);

	case MSG_SPY_CYCLE_ACTION:
		spyPtr = my_spy(p[0]);
		return spyPtr && (spyPtr->spy_place == SPY_TOWN || spyPtr->spy_place == SPY_FIRM);

	case MSG_SPY_LEAVE_TOWN:
	case MSG_SPY_LEAVE_FIRM:
	case MSG_SPY_CAPTURE_FIRM:
	case MSG_SPY_DROP_IDENTITY:
	case MSG_SPY_REWARD:
	case MSG_SPY_EXPOSED:
		return my_spy(p[0]) != NULL;

	//------------- kingdoms ------------//

	case MSG_SEND_TALK_MSG:
		return can_say((TalkMsg *)data_buf);

	case MSG_REPLY_TALK_MSG:
		return can_answer(take<int32_t>(data_buf), data_buf[sizeof(int32_t)]);

	case MSG_NATION_CONTACT:
		return p[0] == nationRecno && is_nation_there(p[1]) && p[1] != nationRecno;

	case MSG_NATION_SET_SHOULD_ATTACK:
		return p[0] == nationRecno && is_nation_there(p[1]) && p[1] != nationRecno && is_in(p[2], 0, 1);

	case MSG_CHAT:				// to: a kingdom, 0 for everybody or -1 for the allies
		return p[1] == nationRecno && is_in(p[0], -1, MAX_NATION);

	case MSG_TELL_RANDOM_SEED:
		return p[0] == nationRecno;

	case MSG_COMPARE_NATION:
	case MSG_COMPARE_UNIT:
	case MSG_COMPARE_FIRM:
	case MSG_COMPARE_TOWN:
	case MSG_COMPARE_BULLET:
	case MSG_COMPARE_REBEL:
	case MSG_COMPARE_SPY:
	case MSG_COMPARE_TALK:
	case MSG_COMPARE_CRC:
		return 1;
	}
	return 0;
}
//---------- End of function RemoteMsg::is_allowed ----------//


//--------- Begin of function remote_msg_shape ---------//
//
// For the tests: the size of the data of a message, without the units of its list, or a negative number if it has
// none. In countAt, which <short> says how many units there are, or -1.
//
int remote_msg_shape(uint32_t id, int *countAt)
{
	*countAt = is_known(id) ? shape_array[id-FIRST_REMOTE_MSG_ID].count_at : -1;
	return is_known(id) ? shape_array[id-FIRST_REMOTE_MSG_ID].size : int(NEVER);
}
//---------- End of function remote_msg_shape ----------//
