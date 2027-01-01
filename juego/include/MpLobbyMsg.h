/*
 * Seven Kingdoms: Ancient Adversaries
 *
 * Copyright 2018 Jesse Allen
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

//Filename    : MpLobbyMsg.h
//Description : Messages exchanged between the players before a multiplayer game starts

#ifndef __MPLOBBYMSG_H
#define __MPLOBBYMSG_H

#include <ConfigAdv.h>
#include <MPTYPES.h>
#include <OCONFIG.h>
#include <OGF_REC.h>
#include <ONATION.h>
#include <multiplayer.h>
#include <version.h>

#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define FORCE_MAX_FRAME_DELAY 5

enum
{
	MPMSG_START_GAME = 0x1f5a0001,
	MPMSG_ABORT_GAME,
	MPMSG_RANDOM_SEED,			// see MpStructSeed
	MPMSG_RANDOM_SEED_STR,
	MPMSG_DECLARE_NATION,		// see MpStructNation
	MPMSG_END_SETTING,
	MPMSG_START_LOAD_GAME,
	MPMSG_ACCEPT_DECLARE_NATION,		// used in loading multiplayer game
	MPMSG_REFUSE_DECLARE_NATION,
	MPMSG_SEND_CONFIG,

	MPMSG_NEW_PLAYER,
	MPMSG_ACCEPT_NEW_PLAYER,
	MPMSG_REFUSE_NEW_PLAYER,
	MPMSG_ACQUIRE_COLOR,
	MPMSG_ACCEPT_COLOR,
	MPMSG_REFUSE_COLOR,
	MPMSG_ACQUIRE_RACE,
	MPMSG_ACCEPT_RACE,
	MPMSG_REFUSE_RACE,
	MPMSG_PLAYER_READY,
	MPMSG_PLAYER_UNREADY,
	MPMSG_LOAD_GAME_NEW_PLAYER,
	MPMSG_SEND_CHAT_MSG,

	// ### patch begin Gilbert 22/1 ######//
	// introduced since version 111
	MPMSG_SEND_SYNC_TEST_LEVEL,
	// ### patch begin Gilbert 22/1 ######//
	MPMSG_TEST_LATENCY_SEND,
	MPMSG_TEST_LATENCY_ECHO,
	MPMSG_SET_PROCESS_FRAME_DELAY,

	MPMSG_PLAYER_ID,
	MPMSG_PLAYER_DISCONNECT,
	MPMSG_VERSION_CHECKSUM,
	MPMSG_SPEED_RANGE,
	MPMSG_OPEN_GAME,
};

struct MpStructBase
{
	uint32_t msg_id;
	MpStructBase(uint32_t msgId) : msg_id(msgId) {}
};

struct MpStructSeed : public MpStructBase
{
	int32_t seed;
	MpStructSeed(int32_t s) : MpStructBase(MPMSG_RANDOM_SEED), seed(s) {}
};

struct MpStructSeedStr : public MpStructBase
{
	enum { RANDOM_SEED_MAX_LEN = 11 };
	char	seed_str[RANDOM_SEED_MAX_LEN+1];
	MpStructSeedStr(char *s) : MpStructBase(MPMSG_RANDOM_SEED_STR)
	{
		memset(seed_str, 0, sizeof(seed_str));		// all of it is sent
		if(s)
			strncpy(seed_str, s, RANDOM_SEED_MAX_LEN);
	}

	MpStructSeedStr(int32_t l) : MpStructBase(MPMSG_RANDOM_SEED_STR)
	{
		memset(seed_str, 0, sizeof(seed_str));
		snprintf(seed_str, sizeof(seed_str), "%d", l);
	}
};

struct MpStructNation : public MpStructBase
{
	short nation_recno;
	uint32_t dp_player_id;
	short color_scheme;
	short race_id;
	char  player_name[HUMAN_NAME_LEN+1];

	MpStructNation() : MpStructBase(MPMSG_DECLARE_NATION) {}
	MpStructNation(short n, uint32_t playerId, short scheme, short race,
		char *playerName):
		MpStructBase(MPMSG_DECLARE_NATION), nation_recno(n),
		dp_player_id(playerId), color_scheme(scheme), race_id(race)
		{
			strncpy(this->player_name, playerName, HUMAN_NAME_LEN);
			this->player_name[HUMAN_NAME_LEN] = '\0';
		}
	void init(short n, uint32_t playerId, short scheme, short race,
		char *playerName)
	{
		msg_id = MPMSG_DECLARE_NATION;
		nation_recno = n;
		dp_player_id = playerId;
		color_scheme = scheme;
		race_id = race;
		strncpy(player_name, playerName, HUMAN_NAME_LEN);		// it comes from the network, where it can be longer
		player_name[HUMAN_NAME_LEN] = '\0';
	}
};

struct MpStructConfig : public MpStructBase
{
	ConfigGF game_config;
	ConfigAdvGF adv_config;

	MpStructConfig(Config &c, ConfigAdv &a) : MpStructBase(MPMSG_SEND_CONFIG)
	{
		c.write_record(&game_config);
		a.write_record(&adv_config);
	}
};


struct MpStructNewPlayer : public MpStructBase
{
	uint32_t ver1;
	uint32_t ver2;
	uint32_t ver3;
	uint32_t flags;
	char name[MP_FRIENDLY_NAME_LEN+1];
	char pass[MP_FRIENDLY_NAME_LEN+1];

	MpStructNewPlayer(char *name, char *pass) : MpStructBase(MPMSG_NEW_PLAYER),
		ver1(SKVERMAJ), ver2(SKVERMED), ver3(SKVERMIN), flags(config_adv.flags)
	{
		strncpy(this->name, name, MP_FRIENDLY_NAME_LEN);
		strncpy(this->pass, pass, MP_FRIENDLY_NAME_LEN);
	}
};

struct MpStructAcceptNewPlayer : public MpStructBase
{
	PID_TYPE player_id;
	char player_name[MP_FRIENDLY_NAME_LEN+1];
	ENetAddress address;
	char make_contact;
	MpStructAcceptNewPlayer(PID_TYPE p, char *name, const ENetAddress& address, char contact) : MpStructBase(MPMSG_ACCEPT_NEW_PLAYER), player_id(p), address(address), make_contact(contact)
	{
		strncpy(player_name, name, MP_FRIENDLY_NAME_LEN);
		player_name[MP_FRIENDLY_NAME_LEN] = '\0';
	}
};

struct MpStructRefuseNewPlayer : public MpStructBase
{
	uint32_t reason;
	MpStructRefuseNewPlayer(uint32_t r) : MpStructBase(MPMSG_REFUSE_NEW_PLAYER), reason(r) {}
};
enum {
	REFUSE_REASON_SKVER_MISMATCH = 1,
	REFUSE_REASON_GAME_FULL,
	REFUSE_REASON_NOT_AUTHORIZED,
	REFUSE_REASON_SAVEFILE_REQUIRED,
	REFUSE_REASON_SAVEFILE_NOT_REQUIRED,
	REFUSE_REASON_SAVEFILE_MISMATCH,
};

struct MpStructAcquireColor : public MpStructBase
{
	short	color_scheme_id;
	MpStructAcquireColor(short c) : MpStructBase(MPMSG_ACQUIRE_COLOR), color_scheme_id(c) {}
};

struct MpStructAcceptColor : public MpStructBase
{
	PID_TYPE  request_player_id;
	short	color_scheme_id;
	MpStructAcceptColor(PID_TYPE p,short c) : MpStructBase(MPMSG_ACCEPT_COLOR),
		request_player_id(p), color_scheme_id(c) {}
};

struct MpStructRefuseColor : public MpStructBase
{
	PID_TYPE  request_player_id;
	short	color_scheme_id;
	MpStructRefuseColor(PID_TYPE p, short c) : MpStructBase(MPMSG_REFUSE_COLOR), 
		request_player_id(p), color_scheme_id(c) {}
};

struct MpStructAcquireRace : public MpStructBase
{
	short	race_id;
	MpStructAcquireRace(short raceId) : MpStructBase(MPMSG_ACQUIRE_RACE), race_id(raceId) {}
};

struct MpStructAcceptRace : public MpStructBase
{
	PID_TYPE  request_player_id;
	short	race_id;
	MpStructAcceptRace(PID_TYPE p,short raceId) : MpStructBase(MPMSG_ACCEPT_RACE),
		request_player_id(p), race_id(raceId) {}
};

struct MpStructRefuseRace : public MpStructBase
{
	PID_TYPE  request_player_id;
	short	race_id;
	MpStructRefuseRace(PID_TYPE p, short raceId) : MpStructBase(MPMSG_REFUSE_RACE), 
		request_player_id(p), race_id(raceId) {}
};

struct MpStructPlayerReady : public MpStructBase
{
	PID_TYPE player_id;
	MpStructPlayerReady(PID_TYPE p) : MpStructBase(MPMSG_PLAYER_READY), player_id(p) {}
};

struct MpStructPlayerUnready : public MpStructBase
{
	PID_TYPE player_id;
	MpStructPlayerUnready(PID_TYPE p) : MpStructBase(MPMSG_PLAYER_UNREADY), player_id(p) {}
};

struct MpStructLoadGameNewPlayer : public MpStructBase
{
	uint32_t ver1;
	uint32_t ver2;
	uint32_t ver3;
	uint32_t flags;
	short nation_recno;
	short color_scheme_id;
	short race_id;
	uint32_t frame_count;			// detail to test save game from the same game
	int32_t random_seed;
	char  name[MP_FRIENDLY_NAME_LEN+1];
	char  pass[MP_FRIENDLY_NAME_LEN+1];

	MpStructLoadGameNewPlayer(Nation *n, uint32_t frame, int32_t seed, char *name, char *pass) :
		MpStructBase(MPMSG_LOAD_GAME_NEW_PLAYER),
		nation_recno(n->nation_recno), color_scheme_id(n->color_scheme_id),
		race_id(n->race_id), frame_count(frame), random_seed(seed),
		ver1(SKVERMAJ), ver2(SKVERMED), ver3(SKVERMIN), flags(config_adv.flags)
	{
		strncpy(this->name, name, MP_FRIENDLY_NAME_LEN);
		strncpy(this->pass, pass, MP_FRIENDLY_NAME_LEN);
	}
};

struct MpStructChatMsg : public MpStructBase
{
	enum { MSG_LENGTH = 60 };
	char sender[MP_FRIENDLY_NAME_LEN+1];
	char content[MSG_LENGTH+1];
	MpStructChatMsg(char *fromName, char *message) : MpStructBase(MPMSG_SEND_CHAT_MSG)
	{
		memset(sender, 0, sizeof(sender));		// all of it is sent
		memset(content, 0, sizeof(content));
		if( fromName )
			strncpy(sender, fromName, MP_FRIENDLY_NAME_LEN);
		if( message )
			strncpy(content, message, MSG_LENGTH);
	}
};

struct MpStructSyncLevel : public MpStructBase
{
	char sync_test_level;
	MpStructSyncLevel(char syncLevel) : MpStructBase(MPMSG_SEND_SYNC_TEST_LEVEL), sync_test_level(syncLevel)
	{
	}
};

struct MpStructProcessFrameDelay : public MpStructBase
{
	int	common_process_frame_delay;
	MpStructProcessFrameDelay(int newFrameDelay) : MpStructBase(MPMSG_SET_PROCESS_FRAME_DELAY),
		common_process_frame_delay(newFrameDelay)
	{
	}
};

struct MpStructPlayerId : public MpStructBase
{
        PID_TYPE your_id;
        MpStructPlayerId(PID_TYPE id) : MpStructBase(MPMSG_PLAYER_ID),
                your_id(id) {}
};

struct MpStructPlayerDisconnect : public MpStructBase
{
	PID_TYPE lost_player_id;
	MpStructPlayerDisconnect(PID_TYPE lost_player) : MpStructBase(MPMSG_PLAYER_DISCONNECT),
		lost_player_id(lost_player) {}
};

struct MpStructVersionChecksum : public MpStructBase
{
	uint32_t checksum;
	MpStructVersionChecksum(uint32_t cksum) : MpStructBase(MPMSG_VERSION_CHECKSUM),
		checksum(cksum) {}
};

// What speeds the players can choose during the game: with only one, it cannot be changed
struct MpStructSpeedRange : public MpStructBase
{
	int16_t speed_min, speed_max;
	MpStructSpeedRange(int a, int b) : MpStructBase(MPMSG_SPEED_RANGE), speed_min(a), speed_max(b) {}
};

// Whether others can come when the game has started
struct MpStructOpenGame : public MpStructBase
{
	int32_t is_open;
	MpStructOpenGame(int a) : MpStructBase(MPMSG_OPEN_GAME), is_open(a) {}
};

#endif
