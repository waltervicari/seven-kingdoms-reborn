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

//Filename    : StateHash.cpp
//Description : A checksum of each part of the state of the game

#include <string.h>
#include <OBULLET.h>
#include <OCONFIG.h>
#include <OFIRM.h>
#include <OFIRMRES.h>
#include <OGAME.h>
#include <OGF_REC.h>
#include <OGODRES.h>
#include <OINFO.h>
#include <OMONSRES.h>
#include <ONATION.h>
#include <ONEWS.h>
#include <ORACERES.h>
#include <ORAWRES.h>
#include <OREBEL.h>
#include <OREGION.h>
#include <OSITE.h>
#include <OSPATH.h>
#include <OSPY.h>
#include <OSYS.h>
#include <OTALKRES.h>
#include <OTECHRES.h>
#include <OTORNADO.h>
#include <OTOWN.h>
#include <OTOWNRES.h>
#include <OUNIT.h>
#include <OUNITRES.h>
#include <OWEATHER.h>
#include <OWORLD.h>
#include <StateHash.h>

// Eight bytes at a time: the map alone has half a megabyte
static uint64_t hash_data(const void *data, long size, uint64_t hash)
{
	const char *ptr = (const char*) data;
	uint64_t word;

	for( ; size>=8 ; size-=8, ptr+=8 )
	{
		memcpy(&word, ptr, 8);
		hash = (hash ^ word) * 0x9e3779b97f4a7c15ULL;
		hash ^= hash >> 32;
	}
	if( size > 0 )
	{
		word = 0;
		memcpy(&word, ptr, size);
		hash = (hash ^ word) * 0x9e3779b97f4a7c15ULL;
		hash ^= hash >> 32;
	}
	return hash;
}

// The current record of an array is just where the last one who walked it stopped,
// maybe to draw it, but it is saved with the array. It is left out while writing.
class NoCursor
{
public:
	NoCursor(DynArray& array) : array(array), cur_pos(array.cur_pos) { array.cur_pos = 0; }
	~NoCursor() { array.cur_pos = cur_pos; }

private:
	DynArray& array;
	int       cur_pos;
};

// Dates, goals and the settings that the game changes while it is played
static int write_game(File *filePtr)
{
	filePtr->file_put_long(sys.frame_count);
	filePtr->file_put_long(sys.day_frame_count);
	filePtr->file_put_long(info.game_date);
	filePtr->file_put_long(info.game_day);
	filePtr->file_put_long(info.game_month);
	filePtr->file_put_long(info.game_year);
	filePtr->file_put_long(info.year_day);
	filePtr->file_put_long(info.goal_deadline);
	filePtr->file_put_short(game.game_has_ended);
	filePtr->file_put_short(config.goal_destroy_monster | (config.goal_allied_victory ? 2 : 0));
	filePtr->file_put_short(config.goal_population_flag);
	filePtr->file_put_short(config.goal_economic_score_flag);
	filePtr->file_put_short(config.goal_total_score_flag);
	filePtr->file_put_short(config.goal_year_limit_flag);
	filePtr->file_put_short(config.explore_whole_map);
	return filePtr->file_put_short(config.fog_of_war);
}

// World::write_file() also writes where the camera is and how the lightning is drawn.
// The cells are read directly, which is much faster: they are the same as in a saved game.
static int write_map(File *filePtr)
{
	static_assert( sizeof(Location) == sizeof(LocationGF), "a cell has something that is not saved" );
	uint64_t hash = hash_data(world.loc_matrix, (long) world.max_x_loc*world.max_y_loc*sizeof(Location), 0);
	filePtr->file_write(&hash, sizeof(hash));
	filePtr->file_put_short(world.scan_fire_x);
	filePtr->file_put_short(world.scan_fire_y);
	filePtr->file_put_short(world.lightning_signal);
	filePtr->file_put_long(world.plant_count);
	return filePtr->file_put_long(world.plant_limit);
}

static int write_weather(File *filePtr)
{
	for( int i=0 ; i<MAX_WEATHER_FORECAST ; i++ )
		weather_forecast[i].write_file(filePtr);
	return weather.write_file(filePtr) && magic_weather.write_file(filePtr);
}

static int write_sites(File *filePtr)
{
	NoCursor noCursor(site_array);
	return site_array.write_file(filePtr);
}

static int write_spies(File *filePtr)
{
	NoCursor noCursor(spy_array);
	return spy_array.write_file(filePtr);
}

static int write_talk(File *filePtr)
{
	NoCursor noCursor(talk_res.talk_msg_array);
	return talk_res.write_file(filePtr);
}

static int write_news(File *filePtr)
{
	NoCursor noCursor(news_array);
	return news_array.write_file(filePtr);
}

static int write_firm_list(File *filePtr, DynArray& array)
{
	filePtr->file_put_long(array.size());
	return filePtr->file_put_short_array((int16_t*) array.body_buf, array.size());
}

static int write_raw(File *filePtr)
{
	for( int i=0 ; i<MAX_RAW ; i++ )
	{
		if( !write_firm_list(filePtr, raw_res.raw_info_array[i].raw_supply_firm_array)
			|| !write_firm_list(filePtr, raw_res.raw_info_array[i].product_supply_firm_array) )
			return 0;
	}
	return 1;
}

// What the units share when they look for a path. A part of it is also in their arrays.
static int write_path(File *filePtr)
{
	filePtr->file_put_long(seek_path.total_node_avail);
	filePtr->file_put_long(unit_array.restart_recno);
	filePtr->file_put_long(bullet_array.restart_recno);
	filePtr->file_put_long(unit_array.cur_group_id);
	filePtr->file_put_long(unit_array.cur_team_id);
	filePtr->file_put_long(unit_array.idle_blocked_unit_reset_count);
	filePtr->file_put_long(unit_search_tries);
	return filePtr->file_put_long(unit_search_tries_flag);
}

// The same as NationArray::write_file(), but the camps that are not going to an
// attack are left out: they keep what there was in the stack of the program.
static int write_nations(File *filePtr)
{
	nation_array.write_record(&gf_rec.nation_array);
	filePtr->file_write(&gf_rec, sizeof(NationArrayGF));

	for( int i=1 ; i<=nation_array.size() ; i++ )
	{
		filePtr->file_put_short(!nation_array.is_deleted(i));
		if( nation_array.is_deleted(i) )
			continue;

		Nation *nationPtr = nation_array[i];
		NoCursor noCursor(nationPtr->action_array);
		long recordPos = filePtr->file_pos();
		if( !nationPtr->write_file(filePtr) )
			return 0;
		long endPos = filePtr->file_pos();

		nationPtr->write_record(&gf_rec.nation);
		for( int j=nationPtr->attack_camp_count ; j<MAX_SUITABLE_ATTACK_CAMP ; j++ )
			memset(&gf_rec.nation.attack_camp_array[j], 0, sizeof(AttackCampGF));
		filePtr->file_seek(recordPos);
		filePtr->file_write(&gf_rec, sizeof(NationGF));
		filePtr->file_seek(endPos);
	}
	return nation_array.write_empty_room(filePtr);
}

static int write_names(File *filePtr)
{
	return race_res.write_file(filePtr) && town_res.write_file(filePtr);
}

// The names are the columns of -teststate, which are read by ./sk
static const struct
{
	const char *name;
	int (*write)(File*);
} part_array[] =
{
	{ "partida",     write_game },
	{ "mapa",        write_map },
	{ "clima",       write_weather },
	{ "sitios",      write_sites },
	{ "tecnologias", [](File *filePtr) { return tech_res.write_file(filePtr); } },
	{ "caminos",     write_path },
	{ "unidades",    [](File *filePtr) { return unit_array.write_file(filePtr); } },
	{ "proyectiles", [](File *filePtr) { return bullet_array.write_file(filePtr); } },
	{ "edificios",   [](File *filePtr) { return firm_array.write_file(filePtr); } },
	{ "pueblos",     [](File *filePtr) { return town_array.write_file(filePtr); } },
	{ "reinos",      write_nations },
	{ "rebeldes",    [](File *filePtr) { return rebel_array.write_file(filePtr); } },
	{ "espias",      write_spies },
	{ "tornados",    [](File *filePtr) { return tornado_array.write_file(filePtr); } },
	{ "regiones",    [](File *filePtr) { return region_array.write_file(filePtr); } },
	{ "dioses",      [](File *filePtr) { return god_res.write_file(filePtr); } },
	{ "monstruos",   [](File *filePtr) { return monster_res.write_file(filePtr); } },
	{ "materias",    write_raw },
	{ "tipos_unidad",   [](File *filePtr) { return unit_res.write_file(filePtr); } },
	{ "tipos_edificio", [](File *filePtr) { return firm_res.write_file(filePtr); } },
	{ "nombres",     write_names },
	{ "mensajes",    write_talk },
	{ "noticias",    write_news },
};

StateHash::StateHash()
{
	buf = NULL;
	buf_size = 0;
}

StateHash::~StateHash()
{
	delete [] buf;
}

int StateHash::part_count()
{
	return sizeof(part_array) / sizeof(part_array[0]);
}

const char *StateHash::part_name(int partId)
{
	return part_array[partId].name;
}

int StateHash::calc(int partId, uint32_t *hash)
{
	if( !file.file_handle )
	{
		file.file_handle = tmpfile();
		if( !file.file_handle )
			return 0;
		file.file_name[0] = 0;
		file.file_type = File::FLAT;
		file.handle_error = 0;
	}

	file.file_seek(0);
	if( !part_array[partId].write(&file) )
		return 0;

	long size = file.file_pos();
	if( size > buf_size )
	{
		delete [] buf;
		buf = new char[size];
		buf_size = size;
	}
	file.file_seek(0);
	if( !file.file_read(buf, size) )
		return 0;

	*hash = (uint32_t) hash_data(buf, size, size);
	return 1;
}
