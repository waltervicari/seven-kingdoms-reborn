/* El principio del instalador de Linux: un programa chico que le pasa el guion instalar.sh a /bin/sh. Es un programa y no un guion suelto porque los
 * administradores de archivos abren un programa con doble clic, y un guion lo muestran como texto (y éste pesa un giga).
 * El archivo es: este programa, el paquete .tar.xz y, al final, 64 letras con dónde empieza el paquete y cuánto mide. GPL-3.0-or-later. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static const char guion[] = {
#include "instalar.inc"
	, 0 };

int main(int argc, char **argv)
{
	static char yo[4096], cola[65], desde[24], mide[24];
	char **con = calloc(argc + 8, sizeof *con);
	ssize_t n = readlink("/proc/self/exe", yo, sizeof yo - 1);
	FILE *f = n > 0 ? fopen(yo, "rb") : NULL;
	if( !con || !f || fseek(f, -64, SEEK_END) || fread(cola, 1, 64, f) != 64 || sscanf(cola, "7KMODERNO %23s %23s", desde, mide) != 2 )
	{
		fputs("El archivo no llegó entero: hay que bajarlo o copiarlo de nuevo.\n", stderr);
		return 1;
	}
	fclose(f);
	int k = 0;
	con[k++] = "sh"; con[k++] = "-c"; con[k++] = (char *)guion; con[k++] = "instalar"; con[k++] = yo; con[k++] = desde; con[k++] = mide;
	for( int i = 1; i < argc; i++ )
		con[k++] = argv[i];
	execv("/bin/sh", con);
	perror("/bin/sh");
	return 1;
}
