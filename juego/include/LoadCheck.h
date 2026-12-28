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

//Filename    : LoadCheck.h
//Description : Try a saved game in another process before leaving the current one

#ifndef __LOADCHECK_H
#define __LOADCHECK_H

// A damaged file can end the program while it is read, or some frames later, and
// load_game() removes the current game before it knows. So this program first runs
// itself, without screen nor sound, to load that file: "7kaa -checkload FILE". It
// writes nothing. Only in Linux; in the others every file is accepted, as before.

enum { LOAD_CHECK_BAD = 3 };		// the exit code. Any other but 0 is that it could not be tried

int  load_check(const char *filePath);		// return: 0 if that file cannot be loaded
void run_load_check(const char *filePath);	// in the other process. It never returns

#endif
