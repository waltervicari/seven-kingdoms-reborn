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

//Filename    : SimView.h
//Description : The 2D interface, as a client of the events of the simulation

#ifndef __SIMVIEW_H
#define __SIMVIEW_H

#include <vector>
#include <SimFront.h>

struct SimEvent;

//--------- Define class SimView ----------//

class SimView : public SimFront
{
private:
	char is_processing;
	char redraw_panel;				// what the info panel needs after the events, see PANEL_??? in SimView.cpp
	char close_report;				// 1 - go back to the map
	char player_nation_deleted;	// 1 - the player has just lost his kingdom

	std::vector<char> selected_array;		// by unit recno, whether it was selected when the last events were processed

	short wait_count;				// for the waiting cursor, see SimViewGame.cpp
	int  wait_old_icon;
	char load_power_flag;

public:
	SimView();

	void process();

	//--- what the simulation asks for, see SimFront.h ---//

	void game_init_begin(int isLoading) override;
	void game_init_end(int isLoading) override;
	void game_deinit_begin(int isLoading) override;
	void game_deinit_end(int isLoading) override;
	void create_progress(int curStep, int maxStep, int section) override;
	void map_ready() override;
	void load_begin() override;
	void load_end() override;
	void file_progress() override;
	void store_view() override;
	void restore_view() override;
	void view_center(int* xLoc, int* yLoc) override;
	int  wav_volume() override;
	const SDL_Color* palette() override;
	void label_cut(const char* text) override;
	void language_changed() override;
	int  bind_key(KeyEventType keyEvent, const char* key) override;
	uint64_t text_hash() override;

private:
	void wait_begin();
	void wait_end();

	void process_event(SimEvent& event);
	void process_unit(SimEvent& event);
	void process_firm(SimEvent& event);
	void process_town(SimEvent& event);
	void process_nation(SimEvent& event);

	void play_sound(SimEvent& event);
	void select_unit(int unitRecno, int isLeader);
	void unselect_unit(int unitRecno);
	int  is_unit_selected(int unitRecno);
	void need_panel(int redrawMode);
	void check_selection();
	void remember_selection();
};

extern SimView sim_view;

//--------------------------------------------//

#endif
