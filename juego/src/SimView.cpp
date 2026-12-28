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

//Filename    : SimView.cpp
//Description : The 2D interface, as a client of the events of the simulation
//
// The rules only take note of what they do (SimEvent.h). Here the interface does its
// part, when the step or the order is complete: it plays the sounds, it selects units
// or forgets those that no longer exist, and it draws the panel again.

#include <ALL.h>
#include <CmdLine.h>
#include <OCONFIG.h>
#include <OF_INN.h>
#include <OFIRM.h>
#include <OFONT.h>
#include <OINFO.h>
#include <ONATION.h>
#include <OPOWER.h>
#include <OSE.h>
#include <OSERES.h>
#include <OSITE.h>
#include <OSYS.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OVGA.h>
#include <OVOLUME.h>
#include <OWORLD.h>
#include <SimEvent.h>
#include <SimView.h>

//---------- Define constant ------------//

enum { PANEL_NONE,
		 PANEL_UPDATE,				// refresh the values
		 PANEL_REPAINT,			// draw it again. If a sub-menu is opened, it stays opened
		 PANEL_REPAINT_MAIN,		// draw it again, back in its main menu
	  };

//-------- Define the client ------------//

SimView sim_view;


//--------- Begin of function SimView::SimView ---------//
//
SimView::SimView()
{
	is_processing         = 0;
	redraw_panel          = PANEL_NONE;
	close_report          = 0;
	player_nation_deleted = 0;
	wait_count            = 0;
}
//---------- End of function SimView::SimView ----------//


//--------- Begin of function SimView::process ---------//
//
// Process all the events and empty the queue. It is called after each step, after the
// orders of the player and of the network, and before drawing the panel.
//
// By then an object may have been deleted, and its recno may even be of another one. So
// the selection is brought up to date with all the events before anything is drawn.
//
void SimView::process()
{
	if( is_processing )			// drawing the panel calls it
		return;

	is_processing = 1;

	for( int i=0 ; i<sim_events.event_count ; i++ )
		process_event( sim_events[i] );

	//------ if some events have been lost, look at everything again ------//

	if( sim_events.lost_count )
	{
		sys.zoom_need_redraw = 1;
		sys.map_need_redraw  = 1;
		need_panel(PANEL_REPAINT_MAIN);

		if( nation_array.is_deleted(info.viewing_nation_recno) )
			close_report = 1;
	}

	sim_events.clear();

	check_selection();

	//------------- draw ---------------//

	if( cmd_line.enable_if && !sys.signal_exit_flag )
	{
		if( close_report )
			sys.set_view_mode(MODE_NORMAL);

		if( player_nation_deleted )
			sys.disp_view_mode(1);			// darken the buttons of the reports

		if( redraw_panel == PANEL_UPDATE )
			info.update();

		else if( redraw_panel != PANEL_NONE )
			info.disp( redraw_panel==PANEL_REPAINT );
	}

	redraw_panel          = PANEL_NONE;
	close_report          = 0;
	player_nation_deleted = 0;

	remember_selection();

	is_processing = 0;
}
//---------- End of function SimView::process ----------//


//--------- Begin of function SimView::process_event ---------//
//
void SimView::process_event(SimEvent& event)
{
	switch( event.type )
	{
		case SIM_OBJECT:
			switch( event.object.type )
			{
				case SIM_UNIT:
					process_unit(event);
					break;

				case SIM_FIRM:
					process_firm(event);
					break;

				case SIM_TOWN:
					process_town(event);
					break;

				case SIM_NATION:
					process_nation(event);
					break;

				case SIM_SITE:
					if( event.object.change==SIM_DELETED && site_array.selected_recno==event.object.recno )
						site_array.selected_recno = 0;
					break;
			}
			break;

		case SIM_SOUND:
			if( cmd_line.enable_if )
				play_sound(event);
			break;

		case SIM_SELECT_NONE:
			power.reset_selection();
			selected_array.clear();
			need_panel(PANEL_REPAINT_MAIN);
			break;

		case SIM_SELECT_UNIT:
			select_unit(event.object.recno, event.object.para);
			break;

		case SIM_SELECT_ONLY:
			if( firm_array.selected_recno == event.object.para )
			{
				power.reset_selection();
				selected_array.clear();
				select_unit(event.object.recno, 1);
			}
			break;

		case SIM_GROUND:
		{
			int x1 = world.zoom_matrix->top_x_loc * ZOOM_LOC_WIDTH;
			int y1 = world.zoom_matrix->top_y_loc * ZOOM_LOC_HEIGHT;

			if( misc.is_touch( x1, y1, x1+ZOOM_WIDTH-1, y1+ZOOM_HEIGHT-1, event.area.x1, event.area.y1, event.area.x2, event.area.y2 ) )
				sys.zoom_need_redraw = 1;		// set the flag on so it will be redrawn in the next frame
			break;
		}

		case SIM_POWER:
			sys.map_need_redraw = 1;			// request redrawing the map next time
			break;

		case SIM_EXPLORED:
			if( cmd_line.enable_if )
				world.map_matrix->draw_explored(event.area.x1, event.area.x2, event.area.y1);
			break;

		case SIM_VIEW_NORMAL:
			close_report = 1;
			break;

		case SIM_PACKET_TIME:
			if( cmd_line.enable_if )
			{
				String str;

				str  = "Packet Delivery Time: ";
				str += event.packet.delivery_time;
				str += " ms ";
				str += event.packet.cur_time;

				font_san.disp( ZOOM_X1, 4, str, ZOOM_X1+249);
			}
			break;

		case SIM_PACKET_RESENT:
			if( cmd_line.enable_if )
				font_san.disp( ZOOM_X2-100, 4, "", ZOOM_X2);
			break;
	}
}
//---------- End of function SimView::process_event ----------//


//--------- Begin of function SimView::process_unit ---------//
//
void SimView::process_unit(SimEvent& event)
{
	int unitRecno = event.object.recno;

	switch( event.object.change )
	{
		case SIM_UPDATED:
			if( unit_array.selected_recno == unitRecno )
				need_panel(PANEL_UPDATE);
			break;

		case SIM_RENEWED:
			//-- if the player is giving a command to this unit, cancel the command --//

			if( event.object.para==nation_array.player_recno && unit_array.selected_recno==unitRecno )
				power.command_id = 0;

		case SIM_CHANGED:			// no break
			if( unit_array.selected_recno==unitRecno || is_unit_selected(unitRecno) )
				need_panel(PANEL_REPAINT_MAIN);
			break;

		case SIM_ARRIVED:
			unselect_unit(unitRecno);
			break;

		case SIM_HIDDEN:
		case SIM_DELETED:
			if( unit_array.selected_recno == unitRecno )
			{
				unit_array.selected_recno = 0;
				need_panel(PANEL_REPAINT_MAIN);
			}

			if( power.command_unit_recno == unitRecno )
				power.command_id = 0;
			break;
	}
}
//---------- End of function SimView::process_unit ----------//


//--------- Begin of function SimView::process_firm ---------//
//
void SimView::process_firm(SimEvent& event)
{
	sim_events.store_result(event);

	if( firm_array.selected_recno != event.object.recno )
		return;

	if( event.object.change == SIM_DELETED )
	{
		firm_array.selected_recno = 0;
		need_panel(PANEL_REPAINT_MAIN);
		return;
	}

	if( firm_array.is_deleted(event.object.recno) )		// that event comes later in the queue
		return;

	Firm* firmPtr = firm_array[event.object.recno];

	switch( event.object.change )
	{
		case SIM_UPDATED:
			need_panel(PANEL_UPDATE);
			break;

		case SIM_CHANGED:
			need_panel(PANEL_REPAINT);
			break;

		case SIM_RENEWED:
		case SIM_BRIBED:
			need_panel(PANEL_REPAINT_MAIN);
			break;

		case SIM_WORKERS:
			firmPtr->sort_worker();
			break;

		case SIM_HIRE_LEFT:
			if( firmPtr->firm_id == FIRM_INN )
				((FirmInn*) firmPtr)->hire_list_left(event.object.para);
			break;

		case SIM_ASSASSINATED:
			Firm::assassinate_result = event.object.para;
			Firm::firm_menu_mode     = FIRM_MENU_ASSASSINATE_RESULT;
			need_panel(PANEL_REPAINT_MAIN);
			break;
	}
}
//---------- End of function SimView::process_firm ----------//


//--------- Begin of function SimView::process_town ---------//
//
void SimView::process_town(SimEvent& event)
{
	if( town_array.selected_recno != event.object.recno )
		return;

	switch( event.object.change )
	{
		case SIM_UPDATED:
			need_panel(PANEL_UPDATE);
			break;

		case SIM_CHANGED:
			need_panel(PANEL_REPAINT);
			break;

		case SIM_DELETED:
			town_array.selected_recno = 0;

		case SIM_RENEWED:			// no break
			need_panel(PANEL_REPAINT_MAIN);
			break;
	}
}
//---------- End of function SimView::process_town ----------//


//--------- Begin of function SimView::process_nation ---------//
//
void SimView::process_nation(SimEvent& event)
{
	if( event.object.change != SIM_DELETED )
		return;

	//-------- if the viewing nation is this nation -------//

	if( info.default_viewing_nation_recno == event.object.recno )
	{
		if( nation_array.player_recno )
			info.default_viewing_nation_recno = nation_array.player_recno;

		close_report = 1;
	}

	else if( info.viewing_nation_recno == event.object.recno )
		close_report = 1;				// it will set viewing_nation_recno to default_viewing_nation_recno

	//---- if it is the player's nation, go back to the map to prevent possible problems ----//

	if( event.object.para )
	{
		close_report = 1;
		player_nation_deleted = 1;
	}
}
//---------- End of function SimView::process_nation ----------//


//--------- Begin of function SimView::play_sound ---------//
//
void SimView::play_sound(SimEvent& event)
{
	switch( event.sound.type )
	{
		case SIM_SOUND_NEAR:
			se_res.sound( event.sound.x_loc, event.sound.y_loc, event.sound.frame, event.sound.subject_type, event.sound.subject_id,
				event.sound.name, event.sound.object_type, event.sound.object_id );
			break;

		case SIM_SOUND_FAR:
			se_res.far_sound( event.sound.x_loc, event.sound.y_loc, event.sound.frame, event.sound.subject_type, event.sound.subject_id,
				event.sound.name, event.sound.object_type, event.sound.object_id );
			break;

		case SIM_SOUND_AMBIENT:
		{
			ZoomMatrix* zoomMatrix = world.zoom_matrix;
			PosVolume p( event.sound.x_loc - (zoomMatrix->top_x_loc + zoomMatrix->disp_x_loc/2),
							 event.sound.y_loc - (zoomMatrix->top_y_loc + zoomMatrix->disp_y_loc/2) );
			RelVolume relVolume(p, 200, MAX_MAP_WIDTH);

			if( relVolume.rel_vol < 80)
				relVolume.rel_vol = 80;

			se_ctrl.request(event.sound.name, relVolume);
			break;
		}

		case SIM_SOUND_NOTICE:
			se_ctrl.immediate_sound(event.sound.name);
			break;
	}
}
//---------- End of function SimView::play_sound ----------//


//--------- Begin of function SimView::select_unit ---------//
//
// Add an unit to the selection.
//
// <int> unitRecno - recno of the unit
// <int> isLeader  - 1 if the panel has to show this one. Otherwise it shows the first one.
//
void SimView::select_unit(int unitRecno, int isLeader)
{
	need_panel(PANEL_REPAINT_MAIN);

	if( unit_array.is_truly_deleted(unitRecno) )
		return;

	unit_array[unitRecno]->selected_flag = 1;
	unit_array.selected_count++;

	if( isLeader || !unit_array.selected_recno )
		unit_array.selected_recno = unitRecno;

	if( unitRecno >= (int) selected_array.size() )
		selected_array.resize(unitRecno+1);

	selected_array[unitRecno] = 1;
}
//---------- End of function SimView::select_unit ----------//


//--------- Begin of function SimView::unselect_unit ---------//
//
// Take an unit out of the selection. If the panel is showing it, it goes on.
//
void SimView::unselect_unit(int unitRecno)
{
	if( !is_unit_selected(unitRecno) )
		return;

	selected_array[unitRecno] = 0;
	unit_array.selected_count--;

	if( !unit_array.is_truly_deleted(unitRecno) )
		unit_array[unitRecno]->selected_flag = 0;
}
//---------- End of function SimView::unselect_unit ----------//


//--------- Begin of function SimView::is_unit_selected ---------//
//
// The unit may no longer exist: it cannot be asked.
//
int SimView::is_unit_selected(int unitRecno)
{
	return unitRecno < (int) selected_array.size() && selected_array[unitRecno];
}
//---------- End of function SimView::is_unit_selected ----------//


//--------- Begin of function SimView::need_panel ---------//
//
void SimView::need_panel(int redrawMode)
{
	if( redraw_panel < redrawMode )
		redraw_panel = redrawMode;
}
//---------- End of function SimView::need_panel ----------//


//--------- Begin of function SimView::check_selection ---------//
//
// Nothing that no longer exists can stay selected. The events have already seen to
// it, unless some have been lost.
//
void SimView::check_selection()
{
	if( firm_array.selected_recno && firm_array.is_deleted(firm_array.selected_recno) )
		firm_array.selected_recno = 0;

	if( town_array.selected_recno && !town_array.get_ptr(town_array.selected_recno) )		// is_deleted() is also true when there is nobody in it
		town_array.selected_recno = 0;

	if( site_array.selected_recno && site_array.is_deleted(site_array.selected_recno) )
		site_array.selected_recno = 0;

	if( unit_array.selected_recno && unit_array.is_truly_deleted(unit_array.selected_recno) )
		unit_array.selected_recno = 0;

	if( power.command_id && power.command_unit_recno && unit_array.is_truly_deleted(power.command_unit_recno) )
		power.command_id = 0;
}
//---------- End of function SimView::check_selection ----------//


//--------- Begin of function SimView::remember_selection ---------//
//
void SimView::remember_selection()
{
	selected_array.clear();

	if( !unit_array.selected_count )
		return;

	selected_array.resize(unit_array.size()+1);

	for( int i=unit_array.size() ; i>0 ; i-- )
	{
		if( !unit_array.is_truly_deleted(i) )
			selected_array[i] = unit_array[i]->selected_flag;
	}
}
//---------- End of function SimView::remember_selection ----------//
