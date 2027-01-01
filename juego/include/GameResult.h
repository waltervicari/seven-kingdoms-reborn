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

//Filename    : GameResult.h
//Description : How a game has ended, for the ending screens

#ifndef __GAMERESULT_H
#define __GAMERESULT_H

#include <GAMEDEF.h>
#include <OSTR.h>

enum GameGoal
{
	GOAL_NONE,
	GOAL_DESTROY_MONSTER,
	GOAL_POPULATION,
	GOAL_ECONOMIC_SCORE,
	GOAL_TOTAL_SCORE,
	GOAL_DESTROY_NATION,
	GOAL_ALLIED_VICTORY,
};

// Everything that the ending screens show. Game::game_end() takes it in the middle of
// a step of the simulation, because the kingdom of the player is usually deleted right
// after, and Game::show_game_end() displays it when the step is complete.
struct GameResult
{
	enum { RANK_TYPE_COUNT=5 };

	struct Rank
	{
		char   nation_color;
		String nation_name;
		String pos_array[RANK_TYPE_COUNT];
	};

	char   pending;				// the ending screens have not been displayed yet

	//------- how it ended -------//

	char   player_won;
	char   player_destroyed;
	char   retire_flag;
	char   first_time;			// 0 if the player was just staying after another end
	char   out_of_time;			// the goals were not achieved within the time limit
	char   goal;					// which one the winner has achieved, GOAL_NONE if nobody has won
	String winner_name;
	String surrender_to_name;	// empty if the player has not surrendered

	//----- the kingdom of the player -----//

	int    race_id;
	String king_name;
	String duration_str;
	int    game_date;
	int    game_year;
	int    population;
	int    cash;
	int    enemy_soldier_killed;
	int    own_soldier_killed;
	int    enemy_weapon_destroyed;
	int    own_weapon_destroyed;
	int    enemy_ship_destroyed;
	int    own_ship_destroyed;
	int    enemy_firm_destroyed;
	int    own_firm_destroyed;
	int    enemy_civilian_killed;
	int    own_civilian_killed;
	int    cheat_enabled_flag;
	int    rank_score_array[RANK_TYPE_COUNT];

	//----- ranking, the player goes first -----//

	int    rank_count;
	Rank   rank_array[MAX_NATION];

	//----- settings to put back if the player does not stay -----//

	char   blacken_map;
	char   fog_of_war;

	GameResult() { pending = 0; }
};

#endif
