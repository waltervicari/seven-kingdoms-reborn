/* El juego tiene su propio lector de catálogos (juego/include/MoCatalog.h) y de esta biblioteca sólo pide que exista la cabecera. GPL-2.0-or-later. */
#ifndef _LIBINTL_H
#define _LIBINTL_H 1
#include <locale.h>
#ifndef LC_MESSAGES
#define LC_MESSAGES 1729		/* Windows no la tiene; es el número que usa GNU, y acá nadie lo mira */
#endif
#ifdef __cplusplus
extern "C" {
#endif
char *gettext(const char *);
char *dgettext(const char *, const char *);
char *dcgettext(const char *, const char *, int);
char *ngettext(const char *, const char *, unsigned long);
char *dngettext(const char *, const char *, const char *, unsigned long);
char *dcngettext(const char *, const char *, const char *, unsigned long, int);
char *textdomain(const char *);
char *bindtextdomain(const char *, const char *);
char *bind_textdomain_codeset(const char *, const char *);
#ifdef __cplusplus
}
#endif
#endif
