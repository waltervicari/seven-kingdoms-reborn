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

//Filename    : StateHash.h
//Description : A checksum of each part of the state of the game

#ifndef __STATEHASH_H
#define __STATEHASH_H

#include <stdint.h>
#include <OFILE.h>

// The state of the simulation, split in parts (map, weather, towns...) so that
// two games that differ can tell which part changed. It covers what a saved game
// has, except the random seed, the settings of the player and what is only drawn
// (snow, rocks, dirt, collapsing buildings).
//
// It only reads the simulation.
class StateHash
{
public:
	StateHash();
	~StateHash();

	static int part_count();
	static const char *part_name(int partId);		// 0 is the first one

	// return: 0 if the part could not be read
	int calc(int partId, uint32_t *hash);

private:
	File  file;			// temporary, the parts are written here as in a saved game
	char *buf;
	long  buf_size;
};

#endif
