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
//Filename    : RemoteJoin.cpp
//Description : Somebody who comes to a multiplayer game that has already started
//
// Whoever comes gets first everything that was said since the beginning, and plays it on their own, without a kingdom, until
// they are up to date. Then:
//
// - They ask everybody for a kingdom: send_request(). It is not an order, as orders belong to a kingdom.
// - The first person who still has a kingdom puts MSG_NEW_KINGDOM among their orders: order_kingdoms(). If they leave before,
//   the next one does it.
// - So everybody creates it in the same frame: RemoteMsg::new_kingdom(). For the next frames it gives no orders, as it
//   happens to everybody when a game starts, and after them it is one more.
//
// What they order can arrive here before their kingdom exists: see ErrorControl::relay_fits().

#include <ALL.h>
#include <OBATTLE.h>
#include <OERRCTRL.h>
#include <OFIRM.h>
#include <OFIRMA.h>
#include <OINFO.h>
#include <OMISC.h>
#include <ONATION.h>
#include <ONEWS.h>
#include <ORACERES.h>
#include <OREGION.h>
#include <OREMOTE.h>
#include <OSYS.h>
#include <OTOWN.h>
#include <OWORLD.h>
#include <multiplayer.h>

enum { REQUEST_ID = 0x4d4f444b };		// not one of MpLobbyMsg.h, nor the start of a message of the game

enum { ORDER_AGAIN_FRAMES = 40 };
enum { NO_REUSE_DAYS = 10 };				// orders of the previous kingdom with that number can be still on their way

struct KingdomRequest
{
	uint32_t	id;
	short		race_id, color_scheme;
	char		name[HUMAN_NAME_LEN+1];
	char		end[3];
};

static_assert( sizeof(KingdomRequest) == 32, "Windows and Linux have to send the same" );

//-------- Begin of function Remote::init_newcomers ---------//
void Remote::init_newcomers(int isOpen)
{
	is_open = isOpen;
	is_arriving = 0;
	turned_away = 0;
	memset(had_kingdom, 0, sizeof(had_kingdom));
	memset((void *)newcomer_array, 0, sizeof(newcomer_array));
}
//--------- End of function Remote::init_newcomers ----------//


//-------- Begin of function Remote::is_newcomer ---------//
//
// Whether that player has never had a kingdom here, and can still have one.
//
int Remote::is_newcomer(uint32_t playerId)
{
	return is_open && playerId && playerId < sizeof(had_kingdom) && !had_kingdom[playerId];
}
//--------- End of function Remote::is_newcomer ----------//


//-------- Begin of function Remote::is_request ---------//
int Remote::is_request(const char *data, int size)
{
	uint32_t id;
	if( size != int(sizeof(KingdomRequest)) )
		return 0;
	memcpy(&id, data, sizeof(id));
	return id == REQUEST_ID;
}
//--------- End of function Remote::is_request ----------//


//-------- Begin of function Remote::send_request ---------//
//
// Ask for a kingdom for this player.
//
void Remote::send_request(int raceId, int colorScheme, const char *name)
{
	KingdomRequest request;
	memset(&request, 0, sizeof(request));
	request.id = REQUEST_ID;
	request.race_id = raceId;
	request.color_scheme = colorScheme;
	strncpy(request.name, name, HUMAN_NAME_LEN);
	mp_ptr->send(BROADCAST_PID, &request, sizeof(request));
}
//--------- End of function Remote::send_request ----------//


//-------- Begin of function Remote::hear_request ---------//
//
// Something from somebody without a kingdom. It comes from outside: nothing in it is trusted.
//
void Remote::hear_request(uint32_t playerId, const char *data, int size)
{
	if( !is_newcomer(playerId) || !is_request(data, size) )
		return;

	KingdomRequest request;
	memcpy(&request, data, sizeof(request));
	if( request.race_id < 1 || request.race_id > MAX_RACE || request.color_scheme < 1 || request.color_scheme > MAX_COLOR_SCHEME )
		return;

	Newcomer *freePtr = NULL;
	for( Newcomer &n : newcomer_array )
	{
		if( n.player_id == playerId )
			return;
		if( !n.player_id && !freePtr )
			freePtr = &n;
	}
	if( !freePtr )
		return;

	freePtr->player_id = playerId;
	freePtr->race_id = request.race_id;
	freePtr->color_scheme = request.color_scheme;
	freePtr->order_again = 0;
	memset(freePtr->name, 0, sizeof(freePtr->name));
	for( int i=0 ; i<HUMAN_NAME_LEN && request.name[i] ; i++ )
		freePtr->name[i] = (unsigned char)request.name[i] < ' ' ? ' ' : request.name[i];
}
//--------- End of function Remote::hear_request ----------//


//-------- Begin of function Remote::can_order_kingdoms ---------//
//
// Only the first of the players orders the kingdoms of those who arrive. From anybody else it is refused: otherwise, one
// of them could fill the game with kingdoms of nobody.
//
int Remote::can_order_kingdoms(int nationRecno)
{
	for( int i=1 ; i<=nation_array.size() ; i++ )
	{
		if( !nation_array.is_deleted(i) && nation_array[i]->nation_type != NATION_AI )
			return i == nationRecno;
	}
	return 0;
}
//--------- End of function Remote::can_order_kingdoms ----------//


//-------- Begin of function Remote::order_kingdoms ---------//
//
// Called when the orders of this player for a frame are about to be sent.
//
void Remote::order_kingdoms()
{
	if( !is_open )
		return;

	if( !can_order_kingdoms(nation_array.player_recno) )		// somebody before me does it
		return;

	for( Newcomer &n : newcomer_array )
	{
		if( !n.player_id )
			continue;
		if( had_kingdom[n.player_id] )
		{
			n.player_id = 0;
			continue;
		}
		if( sys.frame_count < n.order_again )
			continue;
		n.order_again = sys.frame_count + ORDER_AGAIN_FRAMES;

		// packet structure : <player id> <race id> <color scheme> <name>
		char *dataPtr = new_send_queue_msg(MSG_NEW_KINGDOM, 3*sizeof(short)+HUMAN_NAME_LEN+1);
		short *shortPtr = (short *)dataPtr;
		shortPtr[0] = n.player_id;
		shortPtr[1] = n.race_id;
		shortPtr[2] = n.color_scheme;
		memcpy(dataPtr+3*sizeof(short), n.name, HUMAN_NAME_LEN+1);
	}
}
//--------- End of function Remote::order_kingdoms ----------//


//-------- Begin of function Remote::start_sending ---------//
//
// The kingdom that has just been created gives its first orders when everybody has had time to hear of it, as it happens
// to everybody when a game starts: until then, its orders are none. See init_receive_queue().
//
void Remote::start_sending(int nationRecno, int isSelf)
{
	err_when( process_frame_delay >= RECEIVE_QUEUE_BACKUP );

	for( int n = 1; n <= process_frame_delay; ++n )
		put_empty_frame(n, nationRecno);
	if( isSelf )
		init_send_queue(receive_frame_count[0]+1, nationRecno);
}
//--------- End of function Remote::start_sending ----------//


//-------- Begin of static function find_base_loc ---------//
//
// Where the town and the fort of a new kingdom fit. Later in a game there is hardly anywhere as empty as what
// TownArray::think_town_loc() asks for, so it is the place that is the furthest from everybody. From far enough on
// it makes no difference, and it is one of them at random.
//
// return: <int> 1 - found
//               0 - there is none
//
static int find_base_loc(int &xLoc, int &yLoc)
{
	enum { WIDTH = 11, HEIGHT = 6,		// the town, two free squares, the fort, and one square around them
			 FAR_ENOUGH = 24, TOO_CLOSE = 5, MIN_REGION_SIZE = 400 };

	static unsigned char score[MAX_MAP_HEIGHT][MAX_MAP_WIDTH];
	int x, y, i, best = 0, bestCount = 0;

	memset(score, 0, sizeof(score));

	for( y=2 ; y+HEIGHT<=MAX_WORLD_Y_LOC ; y++ )		// the first row is not used: the flag would be out of the map
	{
		for( x=0 ; x+WIDTH<=MAX_WORLD_X_LOC ; x++ )
		{
			int regionId = world.get_loc(x, y)->region_id;
			if( !regionId || region_array[regionId]->region_size < MIN_REGION_SIZE )
				continue;

			int isFree = 1;
			for( int yy=y ; isFree && yy<y+HEIGHT ; yy++ )
				for( int xx=x ; isFree && xx<x+WIDTH ; xx++ )
					isFree = world.get_loc(xx, yy)->can_build_town();
			if( !isFree )
				continue;

			int distance = FAR_ENOUGH;
			for( i=town_array.size() ; i>0 && distance>=TOO_CLOSE ; i-- )
				if( !town_array.is_deleted(i) )
				{
					Town *townPtr = town_array[i];
					distance = MIN(distance, misc.rects_distance(x+1, y+1, x+WIDTH-2, y+HEIGHT-2, townPtr->loc_x1, townPtr->loc_y1, townPtr->loc_x2, townPtr->loc_y2));
				}
			for( i=firm_array.size() ; i>0 && distance>=TOO_CLOSE ; i-- )
				if( !firm_array.is_deleted(i) )
				{
					Firm *firmPtr = firm_array[i];
					distance = MIN(distance, misc.rects_distance(x+1, y+1, x+WIDTH-2, y+HEIGHT-2, firmPtr->loc_x1, firmPtr->loc_y1, firmPtr->loc_x2, firmPtr->loc_y2));
				}
			if( distance < TOO_CLOSE )
				continue;

			score[y][x] = distance;
			if( distance > best )
				best = distance, bestCount = 0;
			bestCount += distance == best;
		}
	}

	if( !best )
		return 0;

	int picked = misc.random(bestCount);
	for( y=0 ; y<MAX_WORLD_Y_LOC ; y++ )
	{
		for( x=0 ; x<MAX_WORLD_X_LOC ; x++ )
		{
			if( score[y][x] == best && picked-- == 0 )
			{
				xLoc = x+1;
				yLoc = y+1;
				return 1;
			}
		}
	}
	return 0;
}
//--------- End of static function find_base_loc ----------//


//-------- Begin of function RemoteMsg::new_kingdom ---------//
//
// A town, a fort and its king appear somewhere. Everything here has to be the same for everybody.
//
void RemoteMsg::new_kingdom()
{
	err_when( id != MSG_NEW_KINGDOM );
	// packet structure : <player id> <race id> <color scheme> <name>
	short *shortPtr = (short *)data_buf;
	char  *name = data_buf + 3*sizeof(short);
	int    playerId = shortPtr[0], raceId = shortPtr[1], colorScheme = shortPtr[2];
	int    xLoc, yLoc;

	if( nation_array.last_del_nation_date && info.game_date <= nation_array.last_del_nation_date + NO_REUSE_DAYS )
		return;		// it is ordered again

	remote.had_kingdom[playerId] = 1;

	for( char *c=name ; *c ; c++ )		// whoever ordered it may not have looked
	{
		if( (unsigned char)*c < ' ' )
			*c = ' ';
	}

	if( nation_array.nation_count >= MAX_NATION || !find_base_loc(xLoc, yLoc) )
	{
		remote.turned_away = playerId;
		return;
	}

	for( int i=nation_array.size() ; i>0 ; i-- )
	{
		if( !nation_array.is_deleted(i) && nation_array[i]->color_scheme_id == colorScheme )
		{
			colorScheme = nation_array.random_unused_color();
			break;
		}
	}

	NewNationPara nationPara;
	nationPara.init(0, playerId, colorScheme, raceId, name);
	int nationRecno = nation_array.new_nation(nationPara);
	int isSelf = nation_array[nationRecno]->nation_type == NATION_OWN;
	nation_array.set_human_name(nationRecno, name);

	if( isSelf )
		remote.is_arriving = 0;

	ec_remote.add_player(nationRecno, isSelf ? 0 : playerId, remote.current_frame());
	remote.start_sending(nationRecno, isSelf);

	if( !battle.create_base(nationRecno, xLoc, yLoc) )
	{
		nation_array.del_nation(nationRecno);
		remote.turned_away = playerId;
		return;
	}

	news_array.new_nation(nationRecno, 1);		// 1-even if the player does not know them yet
}
//--------- End of function RemoteMsg::new_kingdom ----------//
