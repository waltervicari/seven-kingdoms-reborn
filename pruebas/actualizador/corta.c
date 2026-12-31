/* Para pruebas/actualizador/probar.py, con LD_PRELOAD: mata el juego justo antes del cambio de archivo número CORTA_EN, o hace fallar los que nombran FALLA y,
 * desde el número FALLA_DESDE, todos. Con LENTA, tarda esos milisegundos en cada uno. Cuenta sólo los de .actualizacion. GPL-3.0-or-later. Parte de 7k-moderno. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <signal.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int rename(const char *de, const char *a)
{
	static int van;
	static int (*verdad)(const char *, const char *);
	const char *corta = getenv("CORTA_EN"), *falla = getenv("FALLA"), *desde = getenv("FALLA_DESDE"), *lenta = getenv("LENTA");
	if( !verdad )
		verdad = (int (*)(const char *, const char *))dlsym(RTLD_NEXT, "rename");
	if( strstr(de, ".actualizacion") || strstr(a, ".actualizacion") )
	{
		van++;
		if( lenta )
			usleep(atoi(lenta) * 1000);
		if( corta && atoi(corta) == van )
			kill(getpid(), SIGKILL);
		if( (falla && strstr(de, "/nuevo/") && strstr(a, falla)) || (desde && van >= atoi(desde)) )
		{
			errno = EBUSY;
			return -1;
		}
	}
	return verdad(de, a);
}
