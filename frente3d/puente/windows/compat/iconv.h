/* Lo que el juego usa de iconv: de UTF-8 a ISO-8859-1, -2, -3 y -5, los de sus letras. GPL-2.0-or-later. Parte de 7k-moderno. */
#ifndef SK_ICONV_H
#define SK_ICONV_H
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef void *iconv_t;
iconv_t sk_iconv_open(const char *to, const char *from);
size_t sk_iconv(iconv_t cd, char **in, size_t *in_left, char **out, size_t *out_left);
int sk_iconv_close(iconv_t cd);
#ifdef __cplusplus
}
#endif
#define iconv_open sk_iconv_open
#define iconv sk_iconv
#define iconv_close sk_iconv_close
#endif
