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


//Filename    : RuleTrig.h
//Description : Sine and cosine of the rules

#ifndef __RULETRIG_H
#define __RULETRIG_H

// sin() and cos() come from the C library, and that of Windows can give another last
// digit. The rules cut the result to an integer, so that digit could change a game. These
// give the same in all systems. Every integer that the rules (weather, fire and tornados)
// make with them is the one made with the library of Linux: ./sk probar simulacion
//
// They need the 80 bit numbers of the 387, as the rest of the rules. For angles of a few
// turns, not for any number.

static inline long double rule_sin_series(long double r)		// |r| <= pi/4
{
	long double square = r*r, term = r, sum = 0.0L;

	for( int n = 1; n < 27; n += 2 )
	{
		sum += term;
		term = -term * square / ((n+1)*(n+2));
	}
	return sum;
}

static inline long double rule_cos_series(long double r)
{
	long double square = r*r, term = 1.0L, sum = 0.0L;

	for( int n = 0; n < 26; n += 2 )
	{
		sum += term;
		term = -term * square / ((n+1)*(n+2));
	}
	return sum;
}

static inline double rule_sin(double angle, int quarters=0)
{
	// the turns are taken out by quarters. Half of pi goes in two parts: the first one has
	// 53 bits, so its product is exact

	int n = (int) (angle / 1.5707963267948966 + (angle < 0 ? -0.5 : 0.5));
	long double r = ((long double) angle - n * (long double) 1.5707963267948966) - n * 6.123233995736766035868820147292e-17L;

	n = (n + quarters) & 3;
	long double value = n & 1 ? rule_cos_series(r) : rule_sin_series(r);
	return (double) (n & 2 ? -value : value);
}

static inline double rule_cos(double angle)
{
	return rule_sin(angle, 1);
}

#endif
