// Los textos traducidos piden los datos por su número, "%2$d %1$s", porque cada idioma los ordena a su manera. La printf de mingw no lo entiende y lo deja escrito
// tal cual. windows.mk la envuelve (--wrap): si el texto trae un «%N$» se arma acá, pieza por pieza, y si no, va a la de siempre. GPL-3.0-or-later. Parte de 7k-moderno.
#include <cstdarg>
#include <cstdio>
#include <cstring>

extern "C" int __real___mingw_vsnprintf(char *a, size_t n, const char *f, va_list d);

static bool numerados(const char *f)
{
	for( ; (f = strchr(f, '%')) ; f++ )
	{
		if( f[1] == '%' ) { f++; continue; }
		const char *p = f + 1;
		while( *p >= '0' && *p <= '9' ) p++;
		if( p > f + 1 && *p == '$' )
			return true;
	}
	return false;
}

static int uno(char *a, size_t n, const char *f, ...)
{
	va_list d;
	va_start(d, f);
	int r = __real___mingw_vsnprintf(a, n, f, d);
	va_end(d);
	return r;
}

extern "C" int __wrap___mingw_vsnprintf(char *a, size_t n, const char *f, va_list d)
{
	enum { CUANTOS = 16 };
	if( !numerados(f) )
		return __real___mingw_vsnprintf(a, n, f, d);

	int mayor = 0;		// en Windows de 64 bits cada dato ocupa ocho bytes, sea lo que sea
	for( const char *p = f; (p = strchr(p, '%')); )
	{
		int i = 0;
		for( p++; *p >= '0' && *p <= '9'; p++ )
			if( i <= CUANTOS )
				i = i*10 + *p - '0';
		if( *p == '$' && i > mayor )
			mayor = i;
		else if( *p == '%' )
			p++;
	}
	if( mayor > CUANTOS )
		return -1;
	unsigned long long dato[CUANTOS] = {};
	for( int i = 0; i < mayor; i++ )
		dato[i] = va_arg(d, unsigned long long);

	size_t van = 0;
	#define LUGAR (a && van < n ? a + van : NULL), (van < n ? n - van : 0)
	while( *f )
	{
		if( *f != '%' || f[1] == '%' )
		{
			if( van + 1 < n )
				a[van] = *f;
			van++;
			f += *f == '%' ? 2 : 1;
			continue;
		}
		int cual = 0;
		for( f++; *f >= '0' && *f <= '9'; f++ )
			cual = cual*10 + *f - '0';
		if( *f++ != '$' || cual < 1 )
			return -1;		// mezclar numerados y sin número no vale en ningún lado
		char pide[32] = "%";
		size_t largo = strcspn(f, "diouxXcspfFeEgGaA");
		if( !f[largo] || largo > sizeof(pide) - 3 )
			return -1;
		memcpy(pide + 1, f, largo + 1);
		pide[largo + 2] = 0;
		char letra = f[largo];
		f += largo + 1;
		unsigned long long v = dato[cual - 1];
		int r;
		if( strchr("fFeEgGaA", letra) )
		{
			double x;
			memcpy(&x, &v, sizeof(x));
			r = uno(LUGAR, pide, x);
		}
		else
			r = uno(LUGAR, pide, v);	// el que lee toma de los ocho bytes los que le tocan
		if( r < 0 )
			return r;
		van += r;
	}
	if( n )
		a[van < n ? van : n - 1] = 0;
	return int(van);
}

extern "C" int __wrap___mingw_vsprintf(char *a, const char *f, va_list d) { return __wrap___mingw_vsnprintf(a, 0x7fffffff, f, d); }

#ifdef PROBAR
static int prueba(const char *quiere, size_t n, const char *f, ...)
{
	char a[200];
	va_list d;
	va_start(d, f);
	int r = vsnprintf(a, n, f, d);
	va_end(d);
	bool bien = !strcmp(a, quiere);
	printf("%s \"%s\" %d\n", bien ? "ok   " : "FALLA", a, r);
	return !bien;
}

int main()
{
	int f = prueba("28 mar 1001", 200, "%2$d %1$s %3$d", "mar", 28, 1001) + prueba("28 mar", 7, "%2$d %1$s %3$d", "mar", 28, 1001);
	f += prueba("-3 50% ab -3", 200, "%2$d 50%% %1$.2s %2$d", "abcd", -3) + prueba("a 5 2.50", 200, "%s %d %.2f", "a", 5, 2.5) + prueba("2.50 x", 200, "%2$.2f %1$s", "x", 2.5);
	f += prueba("004294967296", 200, "%1$012lld", 4294967296LL);
	return f;
}
#endif
