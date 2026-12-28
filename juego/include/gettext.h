/*
 * Seven Kingdoms: Ancient Adversaries
 *
 * Copyright 2015 Jesse Allen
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

//Filename    : gettext.h
//Description : Wrapper to GNU gettext convenience header

#ifndef __GETTEXT_H_WRAPPER
#define __GETTEXT_H_WRAPPER

// gettext-gnu.h won't define LC_MESSAGES when !defined ENABLE_NLS (happens
// when skipping libintl.h) but tries to use LC_MESSAGES anyway.
// gettext-gnu.h assumes we have a good locale.h, but that is not always the
// case.
#if (! defined ENABLE_NLS && ! defined LC_MESSAGES)
  #include <locale.h>
  #if (! defined LC_MESSAGES)
    #define LC_MESSAGES 1729
  #endif
#endif

#include <c99_printf.h>

// The game has its own reader of catalogs, see MoCatalog.h. These replace the
// functions of the C library also inside of gettext-gnu.h. <libintl.h> has to be
// before, because some headers of the C++ library include it.
#ifdef ENABLE_NLS
  #include <libintl.h>
  #include <locale.h>     // LC_MESSAGES, which pgettext() and npgettext() pass
  #ifdef __GNUC__
    #define SK_FORMAT_ARG(n) __attribute__ ((__format_arg__ (n)))
  #else
    #define SK_FORMAT_ARG(n)
  #endif
  const char *translate_text(const char *msgId) SK_FORMAT_ARG(1);
  const char *translate_plural(const char *msgId, const char *msgIdPlural, unsigned long n)
    SK_FORMAT_ARG(1) SK_FORMAT_ARG(2);

  #undef gettext
  #undef dgettext
  #undef dcgettext
  #undef ngettext
  #undef dngettext
  #undef dcngettext
  #define gettext(Msgid) translate_text(Msgid)
  #define dgettext(Domain, Msgid) translate_text(Msgid)
  #define dcgettext(Domain, Msgid, Category) translate_text(Msgid)
  #define ngettext(Msgid1, Msgid2, N) translate_plural(Msgid1, Msgid2, N)
  #define dngettext(Domain, Msgid1, Msgid2, N) translate_plural(Msgid1, Msgid2, N)
  #define dcngettext(Domain, Msgid1, Msgid2, N, Category) translate_plural(Msgid1, Msgid2, N)
#endif

#include "gettext-gnu.h"

#define _(String) gettext(String)
#define N_(String) gettext_noop(String)

#endif
