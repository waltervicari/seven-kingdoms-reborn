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

//Filename    : PanelText.cpp
//Description : Texts of the panels that are also shown by whoever has its own panels

#include <GAMEDEF.h>
#include <ORAWRES.h>
#include "gettext.h"

extern const char *producing_product_msg[];
extern const char *mining_raw_msg[];
extern const char *restocking_msg[];

const char *producing_product_msg[MAX_RAW] =
{
	N_("Producing Clay Products"),
	N_("Producing Copper Products"),
	N_("Producing Iron Products"),
};

const char *mining_raw_msg[MAX_RAW] =
{
	N_("Mining Clay"),
	N_("Mining Copper"),
	N_("Mining Iron"),
};

const char *restocking_msg[] =
{
	N_("Any"),
	N_("Factory"),
	N_("Mine"),
	N_("None"),
};
