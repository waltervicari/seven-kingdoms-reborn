/*
 * Seven Kingdoms: Ancient Adversaries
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

//Filename    : Relay.h
//Description : Multiplayer games through a server, instead of player to player
//
// The server hands every message to everybody in the same order, and nothing is lost: what was on its way when a
// connection broke is sent again when it is back, and what had arrived already is skipped here. Somebody who leaves
// is one more message in that order, so everybody stops hearing from them at the same point of the game.
//
// The game uses the first half. The other half belongs to whoever has the connection, and can be called from another
// thread. The format is in servidor/sala/sala.js.

#ifndef __RELAY_H
#define __RELAY_H

#include <deque>
#include <map>
#include <mutex>
#include <stdint.h>
#include <string>

class Relay
{
public:
	enum Role { CLOSED, GUEST, HOST, WATCHER, NEWCOMER };		// NEWCOMER: who enters a game that has started. Like WATCHER, until it is up to date

	//--------- for the game ---------//

	void	open(Role role, uint32_t myId);
	void	close();								// what is waiting to be sent still goes
	Role	get_role();
	void	start_game();						// from now on the server keeps it for whoever watches
	void	send(uint32_t to, const void *data, uint32_t size);		// 0-everybody

	// event: 0-a message, 1-somebody arrived, -1-somebody left. Returns 0 if there is nothing. What comes from one
	// player is always in order. A message that does not fit yet stops only that player: after a long cut, everything
	// from one of them can come before what the others said meanwhile
	int	receive(uint32_t *from, std::string *data, int *event);
	bool	(*fits)(uint32_t from, const std::string &message) = nullptr;		// only for who calls receive()
	int	is_over();							// a watcher has seen everything there was, or a newcomer has lost the connection
	uint32_t	player_id();						// who I am: a newcomer does not know until it stops being one

	//--------- for the connection ---------//

	std::string	take();						// what has to be sent, or nothing. If it is a lot, only the first part
	void	put(const char *data, size_t size);
	void	reconnected();						// send the latest again
	void	give_up();							// it does not come back: everybody left
	int	waiting();							// messages that arrived and the game has not read
	int	next_batch();						// which one a watcher or a newcomer needs, or -1

private:
	enum { DATA = 1, LEFT, ARRIVED, STARTS, BATCH = 6, MAX_ID = 256, RING = 600, TAKE_MAX = 60000, HELD_MAX = 32 << 20 };

	struct Event { int event; uint64_t order; std::string data; };

	std::mutex			lock;
	Role					role = CLOSED;
	uint32_t				my_id = 0;
	uint32_t				last_sent = 0;
	uint32_t				last_got[MAX_ID] = {};
	bool					present[MAX_ID] = {};
	std::map<uint32_t, std::deque<Event>>	in;		// from whom
	std::map<uint32_t, size_t>	held;		// bytes of it
	uint64_t				order = 0;
	int					waits = 0;
	std::string			out;
	std::deque<std::string>	ring;
	int					batch = -1;
	bool					last_batch = false;
	bool					was_newcomer = false;	// it gets late everything that the others have said meanwhile

	bool	is_reading() { return role == WATCHER || role == NEWCOMER; }

	void	add(uint32_t from, int event, const std::string &data);
	void	arrived(uint32_t id);
	void	left(uint32_t id);
};

extern Relay mp_relay;

#endif
