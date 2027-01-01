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

//Filename    : OGAMEND.CPP
//Description : Game ending screen

#include <OVGA.h>
#include <vga_util.h>
#include <OVGALOCK.h>
#include <ODATE.h>
#include <ODIR.h>
#include <OFILE.h>
#include <OINFO.h>
#include <OGF_REC.h>
#include <OREMOTE.h>
#include <OBOX.h>
#include <OCONFIG.h>
#include <OSTR.h>
#include <OSYS.h>
#include <OFONT.h>
#include <OMOUSE.h>
#include <OIMGRES.h>
#include <ORACERES.h>
#include <OGAME.h>
#include <OGAMHALL.h>
#include <ONATION.h>
#include <TextFit.h>
#include <OMOUSECR.h>
#include <OMUSIC.h>
#include <OOPTMENU.h>
#include <OINGMENU.h>
#include <PlayerStats.h>
#include <CmdLine.h>
#include <HandOver.h>
#include <posix_string_compat.h>
// ####### begin Gilbert 29/10 ########//
#include <OPOWER.h>
// ####### end Gilbert 29/10 ########//
#include "gettext.h"



//-------- Declare static vars & functions ---------//

static void find_scenario_file_name();
static void take_result(GameResult& result, int winNationRecno, int surrenderToNationRecno);
static void take_rank(GameResult& result, int nationRecno);

static int  disp_score();
static void disp_goal_str();
static void disp_losing_str();
static void disp_retire_str();
static void disp_ranking();
static void disp_stat();

static void put_stat(int y, const char* desStr, const char* dispStr);
static void put_stat(int y, const char* desStr, int dispValue);
static void put_ranking(int y, GameResult::Rank& rank);
static void put_heading(char justify, int x1, int y1, int x2, int y2, const char *textPtr);
static void split_line(char *line);

//---------- Begin of static function is_from_scenario --------//
//
// Return whether the current game was started from this scenario file: the date
// on which a game began and its map id. are in the Info of every saved game, never
// change, and a scenario is a saved game. Info is one of the first records.
//
// <const char*> filePath - the scenario file
//
static int is_from_scenario(const char* filePath)
{
	enum { SEARCH_SIZE = 0x2000 };

	File file;
	char buffer[SEARCH_SIZE];

	if( !file.file_open(filePath, 0) || file.file_size() < SEARCH_SIZE || !file.file_read(buffer, SEARCH_SIZE) )
		return 0;

	for( int i=0 ; i+sizeof(InfoGF)<=SEARCH_SIZE ; i++ )
	{
		if( !memcmp(buffer+i+offsetof(InfoGF, game_start_date), &info.game_start_date, sizeof(int32_t)) &&
			 !memcmp(buffer+i+offsetof(InfoGF, random_seed), &info.random_seed, sizeof(int32_t)) )
		{
			return 1;
		}
	}

	return 0;
}
//----------- End of static function is_from_scenario ----------//


//---------- Begin of static function find_scenario_file_name --------//
//
// Set scenario_file_name to the scenario that is being played, or empty it if the
// current game is not one. run_scenario() has already set it, but not if the
// scenario was saved and loaded again: then it has the name of the saved game.
//
// Only scenarios have a goal_difficulty, so a game that was started with
// the map id. of a scenario is not taken for it.
//
static void find_scenario_file_name()
{
	int nameLen = strlen(scenario_file_name);

	if( nameLen > 4 && !strcmpi(scenario_file_name+nameLen-4, ".SCN") )
		return;

	scenario_file_name[0] = 0;

	if( !info.goal_difficulty )
		return;

	for( int dirId=0 ; dirId<MAX_SCENARIO_PATH ; dirId++ )
	{
		if( !DIR_SCENARIO_PATH(dirId)[0] )
			continue;

		Directory scenarioDir;
		String	 str;

		str  = DIR_SCENARIO_PATH(dirId);
		str += "*.SCN";
		scenarioDir.read( str, 1 );

		for( int i=1 ; i<=scenarioDir.size() ; i++ )
		{
			str  = DIR_SCENARIO_PATH(dirId);
			str += scenarioDir[i]->name;

			if( !is_from_scenario(str) )
				continue;

			if( scenario_file_name[0] && strcmp(scenario_file_name, scenarioDir[i]->name) )		// two scenarios with the same map: there is no way to know which
			{
				scenario_file_name[0] = 0;
				return;
			}

			strcpy( scenario_file_name, scenarioDir[i]->name );
		}
	}
}
//----------- End of static function find_scenario_file_name ----------//


//---------- Begin of function Game::game_end --------//
//
// The game ends for the player. This is called in the middle of a step of the
// simulation, so it only takes note of the result and applies what the rules need:
// the main loop calls show_game_end() afterwards.
//
// <int> winNationRecno - the recno of the nation that won the game.
//								  0 - if you are just defeated or surrender
//										to another kingdom, and no other kingdom
//									   has won yet.
// [int] playerDestroyed - whether the player's nation has been destroyed or not. 
//									(default: 0)
// [int] surrenderToNationRecno - the nation your surrender to.
// [int] retireFlag		 - 1 if the player retires
//
void Game::game_end(int winNationRecno, int playerDestroyed, int surrenderToNationRecno, int retireFlag)
{
	//--- set scenario as complete if the player wins ---//
	if( nation_array.player_recno && winNationRecno == nation_array.player_recno )
	{
		err_when( playerDestroyed || surrenderToNationRecno || retireFlag );
		find_scenario_file_name();
		playerStats.set_scenario_play_status(scenario_file_name, nsPlayerStats::PlayStatus::COMPLETED);
	}

	//--- skip all game ending screens if in demo mode ---//

	if( game_mode == GAME_DEMO )
	{
		sys.signal_exit_flag = 2;
		return;
	}

	//--- if the player has already won/lost the game and is just staying/observing the game ---//

	if( game_has_ended && !retireFlag )		// don't repeat displaying the winning/losing screen
		return;

	//------- take note of the result, before it changes -------//

	result.pending          = 1;
	result.player_destroyed = playerDestroyed;
	result.retire_flag      = retireFlag;
	result.first_time       = !game_has_ended;

	take_result(result, winNationRecno, surrenderToNationRecno);

	//--------- set game_has_ended to 1 --------//

	game_has_ended = 1;

	//----------- reset all goals -----------//

	config.goal_destroy_monster     = 0;
	config.goal_allied_victory      = 0;
	config.goal_population_flag     = 0;
	config.goal_economic_score_flag = 0;
	config.goal_total_score_flag 	  = 0;
	config.goal_year_limit_flag     = 0;

	//---- reveal the whole world for staying in the game after being destroyed ----//
	//
	// Whether the player is going to stay is not known yet. If not, the settings
	// are restored in show_game_end() and the world does not matter any more.
	//
	//------------------------------------------------------------------------------//

	result.blacken_map = config.blacken_map;
	result.fog_of_war  = config.fog_of_war;

	if( playerDestroyed && !retireFlag && !remote.is_enable() )
	{
		world.unveil(0, 0, MAX_WORLD_X_LOC-1, MAX_WORLD_Y_LOC-1);
		world.visit(0, 0, MAX_WORLD_X_LOC-1, MAX_WORLD_Y_LOC-1, 0, 0);

		config.blacken_map = 0;
		config.fog_of_war  = 0;
	}
}
//----------- End of function Game::game_end ---------//


//---------- Begin of function Game::show_game_end --------//
//
// If the game has just ended, display the ending screens and ask the player whether
// to stay. It waits for the player, so it cannot be called from inside the simulation.
//
void Game::show_game_end()
{
	if( !result.pending )
		return;

	result.pending = 0;

	//--- without the interface nobody can see the screens nor choose to stay ---//

	if( !cmd_line.enable_if )
	{
		sys.signal_exit_flag = 2;
		config.blacken_map = result.blacken_map;
		config.fog_of_war  = result.fog_of_war;
		return;
	}

	// ------ quit any menu mode ------//
	if( option_menu.is_active() )
	{
		option_menu.abort();
	}
	if( ::in_game_menu.is_active() )
	{
		::in_game_menu.abort();
	}

	//------ set the quit siginal -------//

	sys.signal_exit_flag = 2;		// set it first to disable Power::mouse.handler()
	mouse_cursor.set_frame(0);
	// ####### begin Gilbert 29/10 #######//
	mouse_cursor.set_icon(CURSOR_NORMAL);
	// ####### end Gilbert 29/10 #######//

	info.save_game_scr();

	int useBackBuf = vga.use_back_buf;

	vga.use_front();

	//------- display the winning/losing picture -------//

	int songId = 10;

	if( !result.retire_flag )		// don't display this when retire
	{
		const char* fileName;

		if( result.player_won )
		{
			fileName = race_res[result.race_id]->code;
			songId = 9;
		}
		else
			fileName = "LOSEGAME";

		vga_util.disp_image_file(fileName);

		music.play(songId, sys.cdrom_drive ? MUSIC_CD_THEN_WAV : 0);
		mouse.wait_press(60);		// 60 seconds to time out
	}
	else
	{
		music.play(songId, sys.cdrom_drive ? MUSIC_CD_THEN_WAV : 0);
	}

	//------- display the statistic -------//

	vga_util.disp_image_file("RESULTS");

	if( result.goal != GOAL_NONE )
	{
		disp_goal_str();
	}
	else if( result.retire_flag )
	{
		disp_retire_str();
	}
	else
	{
		disp_losing_str();
	}

	disp_stat();

	mouse.wait_press(60);		// 60 seconds to time out

	//-------- display ranking and score ----------//

	vga_util.disp_image_file("RESULTS");

	disp_ranking();

	int totalScore = disp_score();

	mouse.wait_press(60);		// 60 seconds to time out

	//--- if the player has managed to get into the hall of fame ---//

	if( result.first_time )
	{
		if( !hall_of_fame.add_hall_of_fame(totalScore) )
			vga_util.finish_disp_image_file();		// if add_hall_of_fame() has displayed the bitmap, it should have called vga_util.finish_disp_image_file() already
	}
	else
	{
		vga_util.finish_disp_image_file();
	}

	music.stop();

	//--- otherwise, ask if the player wants to stay in the game ---//

	#ifndef DEMO		// cannot continue to stay in the game in the demo version

	if( !result.retire_flag && !remote.is_enable() )		// can't stay in the game in a multiplayer game
	{
		vga_front.bar( 0, 0, VGA_WIDTH-1, VGA_HEIGHT-1, V_BLACK );		// clear the screen

		// ###### begin Gilbert 29/10 ######//
		char powerWinFlag = power.win_opened;
		power.win_opened = 1;
		if( box.ask( _("Do you want to continue to stay in the game?"), _("Yes"), _("No") ) )
			sys.signal_exit_flag = 0;
		power.win_opened = powerWinFlag;
		// ###### end Gilbert 29/10 ######//
	}

	#endif

	//-------- if it quits now ----------//

	if( sys.signal_exit_flag )
	{
		hand_over.game_left_flag = 1;		// also if the player closes the program in these screens

		info.free_game_scr();

		vga.use_back_buf = useBackBuf;

		config.blacken_map = result.blacken_map;
		config.fog_of_war  = result.fog_of_war;
	}
	else
	{
		//---- otherwise restore the screen and continue to play ----//

		info.rest_game_scr();

		vga.use_back_buf = useBackBuf;
	}
}
//----------- End of function Game::show_game_end ---------//


//----------- Begin of static function take_result -----------//
//
// <int> winNationRecno, surrenderToNationRecno - see Game::game_end()
//
static void take_result(GameResult& result, int winNationRecno, int surrenderToNationRecno)
{
	result.player_won  = winNationRecno && winNationRecno == nation_array.player_recno;
	result.out_of_time = config.goal_year_limit_flag && info.game_date >= info.goal_deadline;

	//---- if one of the goals has been achieved ----//

	result.goal = GOAL_NONE;
	result.winner_name = "";

	if( winNationRecno )
	{
		Nation* winNation = nation_array[winNationRecno];

		result.winner_name = winNation->king_name(1);

		if( winNation->goal_destroy_monster_achieved() )
			result.goal = GOAL_DESTROY_MONSTER;
		else if( winNation->goal_population_achieved() )
			result.goal = GOAL_POPULATION;
		else if( winNation->goal_economic_score_achieved() )
			result.goal = GOAL_ECONOMIC_SCORE;
		else if( winNation->goal_total_score_achieved() )
			result.goal = GOAL_TOTAL_SCORE;
		else if( winNation->goal_allied_victory_achieved() )
		{
			result.goal = GOAL_ALLIED_VICTORY;
			result.player_won = nation_array.player_recno != 0;		// everybody who is left has won
		}
		else			// ( winNation->goal_destroy_nation_achieved() )
			result.goal = GOAL_DESTROY_NATION;
	}

	result.surrender_to_name = "";
	if( surrenderToNationRecno )
		result.surrender_to_name = nation_array[surrenderToNationRecno]->king_name(1);

	//----- the kingdom of the player -----//

	Nation* nationPtr = ~nation_array;

	result.race_id      = nationPtr->race_id;
	result.king_name    = nationPtr->king_name();
	result.duration_str = info.game_duration_str();
	result.game_date    = info.game_date;
	result.game_year    = info.game_year;

	result.population = nationPtr->all_population();
	result.cash       = (int) nationPtr->cash;

	result.enemy_soldier_killed   = nationPtr->enemy_soldier_killed;
	result.own_soldier_killed     = nationPtr->own_soldier_killed;
	result.enemy_weapon_destroyed = nationPtr->enemy_weapon_destroyed;
	result.own_weapon_destroyed   = nationPtr->own_weapon_destroyed;
	result.enemy_ship_destroyed   = nationPtr->enemy_ship_destroyed;
	result.own_ship_destroyed     = nationPtr->own_ship_destroyed;
	result.enemy_firm_destroyed   = nationPtr->enemy_firm_destroyed;
	result.own_firm_destroyed     = nationPtr->own_firm_destroyed;
	result.enemy_civilian_killed  = nationPtr->enemy_civilian_killed;
	result.own_civilian_killed    = nationPtr->own_civilian_killed;
	result.cheat_enabled_flag     = nationPtr->cheat_enabled_flag;

	//----- ranking and score -----//

	info.set_rank_data(0);		// count all nations, not only those that have contact with the player

	for( int i=0 ; i<GameResult::RANK_TYPE_COUNT ; i++ )
		result.rank_score_array[i] = info.get_rank_score(i+1, nation_array.player_recno);

	result.rank_count = 0;
	take_rank(result, nation_array.player_recno);

	for( int i=1 ; i<=nation_array.size() ; i++ )
	{
		if( nation_array.is_deleted(i) || i==nation_array.player_recno )
			continue;

		take_rank(result, i);
	}
}
//----------- End of static function take_result -----------//


//----------- Begin of static function take_rank -----------//

static void take_rank(GameResult& result, int nationRecno)
{
	Nation* nationPtr = nation_array[nationRecno];
	GameResult::Rank& rank = result.rank_array[result.rank_count++];

	rank.nation_color = nationPtr->nation_color;
	rank.nation_name  = nationPtr->nation_name();

	for( int i=0 ; i<GameResult::RANK_TYPE_COUNT ; i++ )
		rank.pos_array[i] = info.get_rank_pos_str(i+1, nationRecno);
}
//----------- End of static function take_rank -----------//


//----------- Begin of static function disp_goal_str -----------//

static void disp_goal_str()
{
	GameResult& result = game.result;
	String  str, str2;

	str = "";

	if( !result.player_won )
	{
		str += _("You Have Lost the Game !");
		str += "\n";
	}

	//---- if the player has achieved one of its goals ----//

	if( result.goal == GOAL_DESTROY_MONSTER )
	{
		str += _("All Fryhtans have been Destroyed !");
		if( result.player_won )
		{
			str += "\n";
			str += _("Your Kingdom has Achieved the Highest Fryhtan Battling Score !");
		}
		else
		{
			str += "\n";
			// TRANSLATORS: <King>'s Kingdom has Achieved the Highest Fryhtan Battling Score !
			str.catf(_("%s's Kingdom has Achieved the Highest Fryhtan Battling Score !"), (char*) result.winner_name);
		}
	}

	//-----------------------------------//

	else if( result.goal == GOAL_POPULATION )
	{
		if( result.player_won )
		{
			// TRANSLATORS: Your Kingdom has Reached its Population/Economic Score/Total Score Goal of <Number> !
			snprintf(str2, MAX_STR_LEN+1, _("Your Kingdom has Reached its Population Goal of %s !"), misc.format(config.goal_population));
		}
		else
		{
			// TRANSLATORS: <King>'s Kingdom has Reached its Population/Economic Score/Total Score Goal of <Number> !
			snprintf(str2, MAX_STR_LEN+1, _("%s's Kingdom has Reached its Population Goal of %s !"), (char*) result.winner_name, misc.format(config.goal_population));
		}
		split_line(str2);
		str += str2;
	}

	//-----------------------------------//

	else if( result.goal == GOAL_ECONOMIC_SCORE )
	{
		if( result.player_won )
		{
			// TRANSLATORS: Your Kingdom has Reached its Population/Economic Score/Total Score Goal of <Number> !
			snprintf(str2, MAX_STR_LEN+1, _("Your Kingdom has Reached its Economic Score Goal of %s !"), misc.format(config.goal_economic_score));
		}
		else
		{
			// TRANSLATORS: <King>'s Kingdom has Reached its Population/Economic Score/Total Score Goal of <Number> !
			snprintf(str2, MAX_STR_LEN+1, _("%s's Kingdom has Reached its Economic Score Goal of %s !"), (char*) result.winner_name, misc.format(config.goal_economic_score));
		}
		split_line(str2);
		str += str2;
	}

	//-----------------------------------//

	else if( result.goal == GOAL_TOTAL_SCORE )
	{
		if( result.player_won )
		{
			// TRANSLATORS: Your Kingdom has Reached its Population/Economic Score/Total Score Goal of <Number> !
			snprintf(str2, MAX_STR_LEN+1, _("Your Kingdom has Reached its Total Score Goal of %s !"), misc.format(config.goal_total_score));
		}
		else
		{
			// TRANSLATORS: <King>'s Kingdom has Reached its Population/Economic Score/Total Score Goal of <Number> !
			snprintf(str2, MAX_STR_LEN+1, _("%s's Kingdom has Reached its Total Score Goal of %s !"), (char*) result.winner_name, misc.format(config.goal_total_score));
		}
		split_line(str2);
		str += str2;
	}

	//-----------------------------------//

	else if( result.goal == GOAL_ALLIED_VICTORY )
	{
		if( result.player_won )
			str += _("You and Your Allies have Defeated All Other Kingdoms !");
		else
			str.catf(_("%s's Kingdom and its Allies have Defeated All Other Kingdoms !"), (char*) result.winner_name);
	}

	//-----------------------------------//

	else			// ( result.goal == GOAL_DESTROY_NATION )
	{
		if( result.player_won )
		{
			str += _("Your Kingdom has Defeated All Other Kingdoms !");
		}
		else
		{
			// TRANSLATORS: <King>'s Kingdom has Defeated All Other Kingdoms !
			str.catf(_("%s's Kingdom has Defeated All Other Kingdoms !"), (char*) result.winner_name);
		}
	}

	//-----------------------------------//

	int y=30;
	int dispLines, totalLines;

	font_bible.count_line(0, y, VGA_WIDTH-1, y+90, str, 10, dispLines, totalLines);
	if( totalLines < 3 )
		y=40;

	font_bible.put_paragraph(0, y, VGA_WIDTH-1, y+90, str, 10, 1, 1, Font::CENTER_JUSTIFY);
}
//----------- End of static function disp_goal_str -----------//


//----------- Begin of static function disp_losing_str -----------//

static void disp_losing_str()
{
	GameResult& result = game.result;
	String str;

	if( result.surrender_to_name.len() )		// you surrender to another kingdom
	{
		// TRANSLATORS: You Surrendered to <King>'s Kingdom on <Date>.
		snprintf(str, MAX_STR_LEN+1, _("You Surrendered to %s's Kingdom on %s."), (char*) result.surrender_to_name, date.date_str(result.game_date));
	}

	// You failed to achieve the goal within the time limit

	else if( result.out_of_time )
	{
		str = _("Your Kingdom has Failed to Achieve its Goal Within the Time Limit.");
	}
	else		// you're defeated by another kingdom
	{
		str = _("Your Kingdom has Gone Down to Ignominious Defeat !");
	}

	font_bible.center_put(0, 0, VGA_WIDTH-1, 139, str );
}
//----------- End of static function disp_losing_str -----------//


//----------- Begin of static function disp_retire_str -----------//

static void disp_retire_str()
{
	String str;

	// TRANSLATORS: You Retired on <Date>.
	snprintf(str, MAX_STR_LEN+1, _("You Retired on %s."), date.date_str( game.result.game_date ));

	font_bible.center_put(0, 0, VGA_WIDTH-1, 139, str );
}
//----------- End of static function disp_retire_str -----------//


//-------- Begin of static function disp_stat --------//
//
static void disp_stat()
{
	int y=140;

	GameResult& result = game.result;

	put_stat( y		, _("Duration of Your Rule"), (char*) result.duration_str );
	put_stat( y+=20, _("Total Gaming Time"), info.play_time_str() );

	put_stat( y+=30, _("Final Population"), result.population );
	put_stat( y+=20, _("Final Treasure")  , misc.format(result.cash,2) );

	put_stat( y+=30, _("Enemy Soldiers Dispatched"), result.enemy_soldier_killed );
	put_stat( y+=20, _("King's Soldiers Martyred")  , result.own_soldier_killed );

	put_stat( y+=30, _("Enemy Weapons Destroyed")		  , result.enemy_weapon_destroyed );
	put_stat( y+=20, _("King's Weapons Rendered Obsolete"), result.own_weapon_destroyed );

	put_stat( y+=30, _("Enemy Ships Sunk")   , result.enemy_ship_destroyed );
	put_stat( y+=20, _("King's Ships Missing"), result.own_ship_destroyed );

	put_stat( y+=30, _("Enemy Buildings Destroyed")   , result.enemy_firm_destroyed );
	put_stat( y+=20, _("King's Buildings Cleared"), result.own_firm_destroyed );

	put_stat( y+=30, _("Enemy Civilians Collaterally Damaged"), result.enemy_civilian_killed );
	put_stat( y+=20, _("King's Civilians Cruelly Murdered")    , result.own_civilian_killed );
}
//----------- End of static function disp_stat -----------//


//-------- Begin of static function put_stat --------//
//
static void put_stat(int y, const char* desStr, const char* dispStr)
{
	font_bible.put( 140, y, desStr );
	font_bible.put( 570, y, dispStr );
}
//----------- End of static function put_stat -----------//


//-------- Begin of static function put_stat --------//
//
static void put_stat(int y, const char* desStr, int dispValue)
{
	font_bible.put( 140, y, desStr );
	font_bible.put( 570, y, misc.format(dispValue) );
}
//----------- End of static function put_stat -----------//


//-------- The columns of the ranking: where each one starts and ends --------//

static const short rank_x_array[GameResult::RANK_TYPE_COUNT][2] =
{
	{ 280, 360 }, { 390, 455 }, { 490, 560 }, { 582, 660 }, { 690, 750 },
};


// A title goes where the column starts, unless it is so short or so long that it would not be over the ranks.
static void put_rank_title(int columnId, int y, const char* title)
{
	enum { MAX_TITLE_OFFSET=7 };
	int x1 = rank_x_array[columnId][0], x2 = rank_x_array[columnId][1];

	font_bible.put( title_x1(x1, font_bible.text_width(title), (x1+x2)/2, MAX_TITLE_OFFSET), y, title );
}


//-------- Begin of static function disp_ranking --------//
//
static void disp_ranking()
{
	//--------- display descriptions ---------//

	int x=20, y=76;

	font_bible.put( x+20 , y+7, _("Kingdom") );
	put_rank_title( 0, y+7, _("Population") );
	put_rank_title( 1, y+7, _("Military") );
	put_rank_title( 2, y+7, _("Economy") );
	put_rank_title( 3, y+7, _("Reputation") );

	put_heading( Font::LEFT_JUSTIFY, x+670, y, x+760, y+42, _("Fryhtan Battling") );

	//--------- display rankings -----------//

	put_ranking(y+=36, game.result.rank_array[0]);

	for( int i=1 ; i<game.result.rank_count ; i++ )
		put_ranking( y+=30, game.result.rank_array[i] );
}
//----------- End of static function disp_ranking -----------//


//-------- Begin of static function put_ranking --------//
//
static void put_ranking(int y, GameResult::Rank& rank)
{
	int x=20;

	vga.active_buf->bar( x, y+3, x+12, y+15, rank.nation_color );			// the same as NationBase::disp_nation_color()
	vga.active_buf->rect( x, y+3, x+12, y+15, 1, rank.nation_color+2 );

	font_bible.put( x+20, y, rank.nation_name );

	int y2 = y+font_bible.height()-1;

	for( int i=0 ; i<GameResult::RANK_TYPE_COUNT ; i++ )
		font_bible.center_put( rank_x_array[i][0], y, rank_x_array[i][1], y2, rank.pos_array[i] );
}
//----------- End of static function put_ranking -----------//


//--------- Begin of static function disp_score ---------//
//
static int disp_score()
{
	GameResult& result = game.result;
	int x=200, y=360;

	static const char* rankStrArray[] =
	{ N_("Population Score"), N_("Military Score"), N_("Economic Score"),
	  N_("Reputation Score"), N_("Fryhtan Battling Score") };

	//------ display individual scores ---------//

	int rankScore, totalScore=0;

	for( int i=0 ; i<MAX_RANK_TYPE ; i++, y+=22 )
	{
		rankScore   = result.rank_score_array[i];
		totalScore += rankScore;

		font_bible.put( x    , y, _(rankStrArray[i]) );
		font_bible.put( x+300, y, rankScore );
	}

	vga_front.bar( x, y, x+340, y+1, V_BLACK );
	y+=7;

	//-------- display thte total score --------//

	font_bible.put( x    , y+2, _("Total Score") );
	font_bible.put( x+300, y+2, totalScore );
	y+=28;

	vga_front.bar( x, y, x+340, y+1, V_BLACK );
	y+=4;

	//-------- display the final score ---------//

	int	 difficultyRating = config.difficulty_rating;
	int	 finalScore = totalScore * difficultyRating / 100;
	String str;

	str  = _("Final Score");
	str += ":  ";
	str += misc.format(totalScore);
	str += " X ";

	x = font_bible.put( x, y+20, str )+5;

	str  = misc.format(difficultyRating);
	str += " ";
	str += _("(Difficulty Rating)");

	font_bible.center_put( x, y+4, x+170, y+1+font_bible.height(), str );
	vga_front.bar( x, y+27, x+170, y+28, V_BLACK );
	font_bible.put( x+70, y+30, 100 );

	//---- if this is a scenario and there are score bonus ----//

	str = "";

	if( info.goal_score_bonus && result.player_won &&
		 !result.cheat_enabled_flag )		// if cheated, don't display bonus score, as there is no space for displaying both
	{
		str += "+  ";
		str += info.goal_score_bonus;
		str += " ";
		str += _("(Bonus)");
		str += "  ";
		finalScore += info.goal_score_bonus;
	}

	//------- if the player has cheated -------//

	if( result.cheat_enabled_flag )
	{
		str  = "X  0 ";
		str += _("(Cheated)");
		str += "  ";

		finalScore = 0;
	}

	str += "=  ";
	str += finalScore;

	font_bible.put( x+180, y+18, str);

	return finalScore;
}
//----------- End of static function disp_score -----------//


//-------- Begin of static function put_heading --------//
//
static void put_heading(char justify, int x1, int y1, int x2, int y2, const char *textPtr)
{
	int dispLines=0;
	int totalLines=0;
	int lineSpacing=-7;
	font_bible.count_line(x1,y1,x2,y2,textPtr,lineSpacing,dispLines,totalLines);
	if( dispLines > 1 )
		font_bible.put_paragraph(x1,y1,x2,y2,textPtr,lineSpacing,1,1,justify);
	else if( y1+7<y2 )
		font_bible.put_paragraph(x1,y1+7,x2,y2,textPtr,lineSpacing,1,1,justify);
}
//----------- End of static function put_heading -----------//


//-------- Begin of static function split_line --------//
//
// splits a line with a line break
//
static void split_line(char *line)
{
	size_t len = strlen(line);
	if( len < 3 )
		return;

	size_t mid = len/2;

	line += mid;
	while( *line )
	{
		if( *line == ' ' )
		{
			*line = '\n';
			break;
		}
		line++;
	}
}
//----------- End of static function split_heading -----------//
