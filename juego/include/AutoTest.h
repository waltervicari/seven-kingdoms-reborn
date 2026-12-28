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

//Filename    : AutoTest.h
//Description : Automated test support: simulation state report and frame limit

#ifndef __AUTOTEST_H
#define __AUTOTEST_H

#include <stdint.h>
#include <stdio.h>

class StateHash;

// Enabled with -testframes, -testreport, -teststate, -testsave and/or -testlanguage
// (see CmdLine.cpp).
//
// It only reads the simulation: it must never call misc.random() nor change
// any object, otherwise the reference states in pruebas/referencia are useless.
class AutoTest
{
public:
	AutoTest();
	~AutoTest();

	// Called by Sys::main_loop before the first frame, with the game created or loaded.
	void before_loop();

	// Called by Sys::main_loop after each processed frame.
	void after_frame();

	static uint64_t hash_data(const void *dataPtr, int size);

private:
	void change_language();
	void write_state(int isLast);
	void write_parts();
	void save_game();
	uint64_t state_hash();

	FILE    *report;
	FILE    *parts;
	StateHash *state_hash_ptr;
	int      frames_done;
	int      language_steps;
	uint32_t start_ticks;
};

extern AutoTest auto_test;

#endif
