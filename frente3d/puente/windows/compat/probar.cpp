// El iconv chico contra el de glibc: cada letra de Unicode a cada juego de letras. En Linux. GPL-3.0-or-later.
#include <initializer_list>
#include <iconv.h>		// el del sistema: a éste no se le pasa -Icompat
#include <stdio.h>
#include <string.h>
extern "C" {
iconv_t sk_iconv_open(const char *, const char *);
size_t sk_iconv(iconv_t, char **, size_t *, char **, size_t *);
}

int main()
{
	int distintas = 0;
	for( const char *a : { "ISO-8859-1", "ISO-8859-2", "ISO-8859-3", "ISO-8859-5" } )
	{
		iconv_t uno = iconv_open(a, "UTF-8"), otro = sk_iconv_open(a, "UTF-8"), arma = iconv_open("UTF-8", "UCS-4LE");
		for( unsigned c = 1; c < 0x110000; c++ )
		{
			if( c >= 0xd800 && c < 0xe000 || c >> 7 == 0xe0000 >> 7 )		// a las marcas invisibles, glibc las saltea
				continue;
			char letra[8], *de = (char *) &c, *en = letra, da[2][4] = {};
			size_t quedan = 4, lugar = sizeof(letra), res[2], falta[2];
			iconv(arma, &de, &quedan, &en, &lugar);
			size_t largo = sizeof(letra) - lugar;
			for( int i = 0; i < 2; i++ )
			{
				char *s = letra, *p = da[i];
				size_t l = largo, q = 4;
				if( !i )
					iconv(uno, NULL, NULL, NULL, NULL);
				res[i] = i ? sk_iconv(otro, &s, &l, &p, &q) : iconv(uno, &s, &l, &p, &q);
				falta[i] = l;
			}
			distintas += res[0] != res[1] || falta[0] != falta[1] || memcmp(da[0], da[1], 4);
		}
	}
	printf("iconv: %d letras distintas\n", distintas);
	return distintas != 0;
}
