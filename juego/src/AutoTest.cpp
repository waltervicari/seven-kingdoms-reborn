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

//Filename    : AutoTest.cpp
//Description : Automated test support: simulation state report and frame limit

#include <AutoTest.h>
#include <CmdLine.h>
#include <LocaleRes.h>
#include <OCRC_STO.h>
#include <OGFILE.h>
#include <OFIRM.h>
#include <OINFO.h>
#include <OMISC.h>
#include <ONATION.h>
#include <OSYS.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <SimFront.h>
#include <StateHash.h>
#include <gettext.h>

#define STATE_INTERVAL 100

AutoTest auto_test;

AutoTest::AutoTest()
{
	report = NULL;
	parts = NULL;
	state_hash_ptr = NULL;
	frames_done = 0;
	language_steps = 0;
	start_ticks = 0;
}

AutoTest::~AutoTest()
{
	if( report )
		fclose(report);
	if( parts )
		fclose(parts);
	delete state_hash_ptr;
}

void AutoTest::before_loop()
{
	if( cmd_line.test_state && !parts )
	{
		parts = fopen(cmd_line.test_state, "w");
		if( !parts )
			return;
		state_hash_ptr = new StateHash;
		fprintf(parts, "cuadro\tfecha\tsemilla");
		for( int i = 0; i < StateHash::part_count(); i++ )
			fprintf(parts, "\t%s", StateHash::part_name(i));
		fprintf(parts, "\n");
		write_parts();
	}
}

void AutoTest::after_frame()
{
	if( !cmd_line.test_frames && !cmd_line.test_report && !cmd_line.test_language && !parts && !cmd_line.test_save )
		return;

	if( !frames_done )
	{
		start_ticks = misc.get_time();
		if( cmd_line.test_report )
			report = fopen(cmd_line.test_report, "w");
	}

	frames_done++;

	if( cmd_line.test_language )
		change_language();

	int isLast = cmd_line.test_frames && frames_done >= cmd_line.test_frames;

	if( isLast || frames_done == 1 || frames_done % STATE_INTERVAL == 0 )
		write_state(isLast);

	if( parts && (isLast || frames_done % cmd_line.test_interval == 0) )
		write_parts();

	if( cmd_line.test_save )
		save_game();

	if( isLast )
		sys.signal_exit_flag = 1;
}

// The steps of -testlanguage have to be in ascending order of frame.
void AutoTest::change_language()
{
	const char *step = cmd_line.test_language;
	for( int i = 0; step && i < language_steps; i++ )
	{
		step = strchr(step, ',');
		if( step )
			step++;
	}

	char locale[32];
	int frame;
	if( !step || sscanf(step, "%d:%31[^,]", &frame, locale) != 2 || frames_done < frame )
		return;

	locale_res.set_language(locale);
	language_steps++;
}

// One JSON object per line. Everything up to "ms" is part of the simulation and
// has to be identical between two runs with the same seed. The rest is about the
// language: "texto" is a translated word and "letras" is how the fonts draw one,
// so it shows whether the codeset and the fonts are the right ones.
void AutoTest::write_state(int isLast)
{
	if( !report )
		return;

	int nationCount = 0, townCount = 0, population = 0, firmCount = 0, unitCount = 0;
	int i;

	for( i = 1; i <= nation_array.size(); i++ )
	{
		if( !nation_array.is_deleted(i) )
			nationCount++;
	}
	for( i = 1; i <= town_array.size(); i++ )
	{
		if( town_array.is_deleted(i) )
			continue;
		townCount++;
		population += town_array[i]->population;
	}
	for( i = 1; i <= firm_array.size(); i++ )
	{
		if( !firm_array.is_deleted(i) )
			firmCount++;
	}
	for( i = 1; i <= unit_array.size(); i++ )
	{
		if( !unit_array.is_deleted(i) )
			unitCount++;
	}

	fprintf(report,
		"{\"cuadro\": %d, \"fecha\": \"%04d-%02d-%02d\", \"semilla\": %d, \"hash\": \"%016llx\", "
		"\"reinos\": %d, \"pueblos\": %d, \"poblacion\": %d, \"edificios\": %d, \"unidades\": %d, "
		"\"ms\": %u, \"idioma\": \"%s\", \"texto\": \"%s\", \"letras\": \"%016llx\", \"fin\": %s}\n",
		frames_done, info.game_year, info.game_month, info.game_day,
		(int) misc.get_random_seed(), (unsigned long long) state_hash(),
		nationCount, townCount, population, firmCount, unitCount,
		(unsigned) (misc.get_time() - start_ticks), locale_res.language, _("King"),
		(unsigned long long) sim_front->text_hash(), isLast ? "true" : "false");
	fflush(report);
}

// One line with the checksum of each part of the state, see StateHash.h
void AutoTest::write_parts()
{
	fprintf(parts, "%d\t%04d-%02d-%02d\t%08x", frames_done, info.game_year, info.game_month, info.game_day,
		(unsigned) misc.get_random_seed());
	for( int i = 0; i < StateHash::part_count(); i++ )
	{
		uint32_t hash;
		if( state_hash_ptr->calc(i, &hash) )
			fprintf(parts, "\t%08x", hash);
		else
			fprintf(parts, "\terror");
	}
	fprintf(parts, "\n");
	fflush(parts);
}

void AutoTest::save_game()
{
	char fileName[FilePath::MAX_FILE_PATH+1];
	int frame;
	if( sscanf(cmd_line.test_save, "%d:%260s", &frame, fileName) != 2 || frames_done != frame )
		return;

	if( !game_file.save_game(fileName) )
		fprintf(stderr, "-testsave: %s\n", game_file.status_str());
}

// FNV-1a
uint64_t AutoTest::hash_data(const void *dataPtr, int size)
{
	const unsigned char *data = (const unsigned char *) dataPtr;
	uint64_t hash = 14695981039346656037ULL;

	for( int i = 0; i < size; i++ )
	{
		hash ^= data[i];
		hash *= 1099511628211ULL;
	}
	return hash;
}

// Over the per-object checksums the multiplayer code already uses.
uint64_t AutoTest::state_hash()
{
	static CrcStore own_store;		// in crc_store there is what the players of a multiplayer game are comparing

	own_store.record_all();
	return hash_data(own_store.all_crc.queue_buf, own_store.all_crc.length());
}
