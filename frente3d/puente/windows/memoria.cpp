// La memoria nace en cero. El juego suma en el estado lugares que nunca llena ni usa (MEMORIA_EN_CERO, en sk): así dos partidas iguales dan las mismas sumas también en
// Windows, donde no hay cómo pedírselo al sistema. GPL-3.0-or-later. Parte de 7k-moderno.
#include <new>
#include <stdlib.h>

void *operator new(size_t n)
{
	void *p = calloc(1, n ? n : 1);
	if( !p )
		throw std::bad_alloc();
	return p;
}
void *operator new[](size_t n) { return operator new(n); }
void operator delete(void *p) noexcept { free(p); }
void operator delete[](void *p) noexcept { free(p); }
void operator delete(void *p, size_t) noexcept { free(p); }
void operator delete[](void *p, size_t) noexcept { free(p); }
