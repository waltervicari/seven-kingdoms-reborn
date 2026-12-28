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


//Filename    : SimViewGame.cpp
//Description : The 2D interface while a game is created, loaded or saved, its settings, and what the sounds and the letters need

#include <string.h>
#include <ALL.h>
#include <AutoTest.h>
#include <IconInitial.h>
#include <OAUDIO.h>
#include <OCONFIG.h>
#include <OEXPMASK.h>
#include <OFIRM.h>
#include <OFONT.h>
#include <OGAME.h>
#include <OIMGRES.h>
#include <OINFO.h>
#include <OMOUSE.h>
#include <OMOUSECR.h>
#include <OMUSIC.h>
#include <OPOWER.h>
#include <OSE.h>
#include <OSERES.h>
#include <OSYS.h>
#include <OTALKRES.h>
#include <OTERRAIN.h>
#include <OTOWNRES.h>
#include <OTUTOR.h>
#include <OVGA.h>
#include <OWORLD.h>
#include <SimView.h>
#include <TextCheck.h>
#include "gettext.h"


//--------- Begin of function SimView::wait_begin ---------//
//
// Show the waiting cursor until wait_end(). A game is initialized while another is
// being loaded, so they may be called again in between.
//
void SimView::wait_begin()
{
	if( !wait_count++ )
		wait_old_icon = mouse_cursor.get_icon();

	mouse_cursor.set_icon(CURSOR_WAITING);
}
//---------- End of function SimView::wait_begin ----------//


//--------- Begin of function SimView::wait_end ---------//
//
void SimView::wait_end()
{
	if( !--wait_count )
		mouse_cursor.restore_icon(wait_old_icon);
}
//---------- End of function SimView::wait_end ----------//


//--------- Begin of function SimView::game_init_begin ---------//
//
void SimView::game_init_begin(int isLoading)
{
	music.stop();

	wait_begin();
}
//---------- End of function SimView::game_init_begin ----------//


//--------- Begin of function SimView::game_init_end ---------//
//
void SimView::game_init_end(int isLoading)
{
	//------ resources that are only for drawing and sounds, while the game set is open ------//

	char tpictFile[] = DIR_RES"I_TPICT?.RES";
	*(strstr( tpictFile, "?")) = '0' + config.terrain_set;
	image_tpict.init(tpictFile,1,0);		// config.terrain_set dependent

	terrain_res.init_map_tile();
	town_res.init_ground_bitmap();

	explored_mask.init(vga.vga_color_table);
	se_res.init1();
	se_res.init2(&se_ctrl);

	//------ what is displayed ------//

	power.init();
	world.map_matrix->init_para();
	world.zoom_matrix->init_para();

	if( !isLoading )
		info.close_menu_flag = 1;		// a sub-menu may have been left opened in the last game

	wait_end();
}
//---------- End of function SimView::game_init_end ----------//


//--------- Begin of function SimView::game_deinit_begin ---------//
//
void SimView::game_deinit_begin(int isLoading)
{
	power.disable();     // disable power, which handle mouse inputs

	music.stop();
	audio.stop_wav();

	wait_begin();
}
//---------- End of function SimView::game_deinit_begin ----------//


//--------- Begin of function SimView::game_deinit_end ---------//
//
void SimView::game_deinit_end(int isLoading)
{
	if( !isLoading )
		info.deinit();

	image_tpict.deinit();
	explored_mask.deinit();
	se_res.deinit();

	wait_end();
}
//---------- End of function SimView::game_deinit_end ----------//


//--------- Begin of function SimView::create_progress ---------//
//
// Draw the progress bar and show it at once.
//
void SimView::create_progress(int curStep, int maxStep, int section)
{
	game.disp_gen_map_status(curStep, maxStep, section);

	vga_front.unlock_buf();
	vga_front.lock_buf();
}
//---------- End of function SimView::create_progress ----------//


//--------- Begin of function SimView::map_ready ---------//
//
void SimView::map_ready()
{
	world.assign_map();
}
//---------- End of function SimView::map_ready ----------//


//--------- Begin of function SimView::load_begin ---------//
//
void SimView::load_begin()
{
	power.win_opened = 1;				// to disable power.mouse_handler()

	wait_begin();

	load_power_flag = power.enable_flag;		// initializing the game disables it
}
//---------- End of function SimView::load_begin ----------//


//--------- Begin of function SimView::load_end ---------//
//
void SimView::load_end()
{
	power.enable_flag = load_power_flag;

	wait_end();

	power.win_opened = 0;
}
//---------- End of function SimView::load_end ----------//


//--------- Begin of function SimView::file_progress ---------//
//
void SimView::file_progress()
{
	sys.yield();
	vga.flip();			// show the waiting cursor meanwhile
}
//---------- End of function SimView::file_progress ----------//


//--------- Begin of function SimView::store_view ---------//
//
void SimView::store_view()
{
	MapMatrix*  mapMatrix  = world.map_matrix;
	ZoomMatrix* zoomMatrix = world.zoom_matrix;

	mapMatrix->last_map_mode = -1;

	saved_view.map_mode       = mapMatrix->map_mode;
	saved_view.power_mode     = mapMatrix->power_mode;
	saved_view.cur_x_loc      = mapMatrix->cur_x_loc;
	saved_view.cur_y_loc      = mapMatrix->cur_y_loc;

	saved_view.init_lightning = zoomMatrix->init_lightning;
	saved_view.vibration      = zoomMatrix->vibration;
	saved_view.lightning_x1   = zoomMatrix->lightning_x1;
	saved_view.lightning_y1   = zoomMatrix->lightning_y1;
	saved_view.lightning_x2   = zoomMatrix->lightning_x2;
	saved_view.lightning_y2   = zoomMatrix->lightning_y2;

	saved_view.command_id         = power.command_id;
	saved_view.command_unit_recno = power.command_unit_recno;
	saved_view.command_para       = power.command_para;
	saved_view.win_opened         = power.win_opened;
	saved_view.enable_flag        = power.enable_flag;
	memcpy( saved_view.key_str_pos, power.key_str_pos, sizeof(power.key_str_pos) );

	saved_view.cur_tutor_id      = tutor.cur_tutor_id;
	saved_view.cur_text_block_id = tutor.cur_text_block_id;
}
//---------- End of function SimView::store_view ----------//


//--------- Begin of function SimView::restore_view ---------//
//
void SimView::restore_view()
{
	MapMatrix*  mapMatrix  = world.map_matrix;
	ZoomMatrix* zoomMatrix = world.zoom_matrix;

	mapMatrix->last_map_mode = -1;

	mapMatrix->map_mode   = saved_view.map_mode;
	mapMatrix->power_mode = saved_view.power_mode;
	mapMatrix->cur_x_loc  = saved_view.cur_x_loc;
	mapMatrix->cur_y_loc  = saved_view.cur_y_loc;

	zoomMatrix->top_x_loc = saved_view.cur_x_loc;
	zoomMatrix->top_y_loc = saved_view.cur_y_loc;

	sys.zoom_need_redraw = 1;

	zoomMatrix->init_lightning = saved_view.init_lightning;
	zoomMatrix->vibration      = saved_view.vibration;
	zoomMatrix->lightning_x1   = saved_view.lightning_x1;
	zoomMatrix->lightning_y1   = saved_view.lightning_y1;
	zoomMatrix->lightning_x2   = saved_view.lightning_x2;
	zoomMatrix->lightning_y2   = saved_view.lightning_y2;

	//--- win_opened and enable_flag are left as they are: load_end() sets them ---//

	power.command_id         = saved_view.command_id;
	power.command_unit_recno = saved_view.command_unit_recno;
	power.command_para       = saved_view.command_para;
	memcpy( power.key_str_pos, saved_view.key_str_pos, sizeof(power.key_str_pos) );

	if( saved_view.cur_tutor_id > 0 )
		tutor.load(saved_view.cur_tutor_id);		// load() will reset cur_text_block_id

	tutor.cur_text_block_id  = saved_view.cur_text_block_id;
	tutor.last_text_block_id = 0;

	//--- the list of workers in the panel of the selected firm ---//

	if( firm_array.selected_recno && !firm_array.is_deleted(firm_array.selected_recno) )
		firm_array[firm_array.selected_recno]->sort_worker();

	//-- if the player is in the diplomatic message screen, rebuild the talk choice list --//

	if( sys.view_mode==MODE_NATION && info.nation_report_mode==NATION_REPORT_TALK )
		talk_res.set_talk_choices();

	info.reset_nation_talk();

	mouse_cursor.set_frame(0);		// to fix a frame bug with loading game

	// reflect the effect of config.music_flag, config.wav_music_volume
	audio.set_wav_volume(config.sound_effect_volume);
	if( config.music_flag )
	{
		if( music.is_playing() )
		{
			music.change_volume(config.wav_music_volume);
		}
	}
	else
	{
		music.stop();
	}
}
//---------- End of function SimView::restore_view ----------//


//--------- Begin of function SimView::view_center ---------//
//
void SimView::view_center(int* xLoc, int* yLoc)
{
	*xLoc = world.zoom_matrix->top_x_loc + world.zoom_matrix->disp_x_loc/2;
	*yLoc = world.zoom_matrix->top_y_loc + world.zoom_matrix->disp_y_loc/2;
}
//---------- End of function SimView::view_center ----------//


//--------- Begin of function SimView::wav_volume ---------//
//
int SimView::wav_volume()
{
	return audio.get_wav_volume();
}
//---------- End of function SimView::wav_volume ----------//


//--------- Begin of function SimView::palette ---------//
//
const SDL_Color* SimView::palette()
{
	return vga.active_pal();
}
//---------- End of function SimView::palette ----------//


//--------- Begin of function SimView::label_cut ---------//
//
void SimView::label_cut(const char* text)
{
	if( text_check.is_on )
		text_check.add_cut_label(text);
}
//---------- End of function SimView::label_cut ----------//


//--------- Begin of function SimView::language_changed ---------//
//
void SimView::language_changed()
{
	// the fonts keep a copy of the converter
	if( font_std.init_flag )
	{
		sys.init_fonts();
		write_icon_initials();
		sys.need_redraw_flag = 1;
	}
}
//---------- End of function SimView::language_changed ----------//


//--------- Begin of function SimView::bind_key ---------//
//
int SimView::bind_key(KeyEventType keyEvent, const char* key)
{
	return mouse.bind_key(keyEvent, key);
}
//---------- End of function SimView::bind_key ----------//


//--------- Begin of function SimView::text_hash ---------//
//
// Over the image of a word that has accents in most of the languages.
//
uint64_t SimView::text_hash()
{
	enum { WIDTH = 300, FONT_HEIGHT = 40 };
	Font *font_array[] = { &font_san, &font_std, &font_small, &font_mid, &font_news, &font_bible, &font_bard };
	static char image[sizeof(font_array) / sizeof(font_array[0])][FONT_HEIGHT][WIDTH];

	memset(image, 0, sizeof(image));
	for( unsigned i = 0; i < sizeof(font_array) / sizeof(font_array[0]); i++ )
		font_array[i]->put_to_buffer(image[i][0], WIDTH, 0, 0, _("Population"));
	return AutoTest::hash_data(image, sizeof(image));
}
//---------- End of function SimView::text_hash ----------//
