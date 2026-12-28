// Los trece monstruos contra gente de varios pueblos, en cuatro grupos, para filmarlos (7k-moderno, GPL-2.0-or-later). Lo arma y lo filma pruebas/unidades/batalla_monstruos.sh.
// Deja BATALLA.SAV, y en QUIENES el casillero del medio de cada grupo.
#define preparar preparar_escenas
#include "pelea_monstruo.cpp"
#undef preparar

struct Puesto { int grupo, tipo, x, y, mira, vida, contra; };		// contra: a cuál del mismo grupo, contando desde 0, ataca
static const int MUCHA = 900;
static const Puesto PUESTOS[] = {
	// Haubudam, Rattus, Deezboanz e Ick
	{ 0, UNIT_GIANT_ETTIN, 0, 0, 2, MUCHA, 4 }, { 0, UNIT_LYW, 0, 2, 2, MUCHA, 5 }, { 0, UNIT_SKELETON, 0, -3, 2, MUCHA, 6 }, { 0, UNIT_GOBLIN, -2, 1, 6, MUCHA, 7 },
	{ 0, UNIT_NORMAN, 1, 0, 6, 20, 0 }, { 0, UNIT_VIKING, 1, 2, 6, MUCHA, 1 }, { 0, UNIT_GREEK, 1, -3, 6, MUCHA, 2 }, { 0, UNIT_CHINESE, -3, 1, 2, MUCHA, 3 }, { 0, UNIT_PERSIAN, 4, 0, 6, MUCHA, 0 }, { 0, UNIT_NORMAN, 5, 1, 6, MUCHA, 0 },
	// Rokken, Droog y Pfith
	{ 1, UNIT_ROCKMAN, 0, 0, 2, MUCHA, 3 }, { 1, UNIT_GNOLL, 0, 2, 2, MUCHA, 4 }, { 1, UNIT_GITH, 0, -3, 2, MUCHA, 5 },
	{ 1, UNIT_VIKING, 1, 0, 6, MUCHA, 0 }, { 1, UNIT_JAPANESE, 1, 2, 6, 16, 1 }, { 1, UNIT_ZULU, 1, -3, 6, MUCHA, 2 }, { 1, UNIT_GREEK, 4, 2, 6, MUCHA, 1 }, { 1, UNIT_NORMAN, -1, 0, 2, MUCHA, 0 },
	// Wyrm, Karrotten y Sauroid
	{ 2, UNIT_FIREKIN, 0, 0, 2, MUCHA, 3 }, { 2, UNIT_MAN, 0, 2, 2, MUCHA, 4 }, { 2, UNIT_LIZARDMAN, 0, -2, 2, MUCHA, 5 },
	{ 2, UNIT_GREEK, 1, 0, 6, MUCHA, 0 }, { 2, UNIT_NORMAN, 1, 2, 6, MUCHA, 1 }, { 2, UNIT_PERSIAN, 1, -2, 6, 14, 2 }, { 2, UNIT_CHINESE, 4, -1, 6, MUCHA, 2 }, { 2, UNIT_VIKING, 4, 3, 6, MUCHA, 1 },
	// Holgh, Broosken y Doink
	{ 3, UNIT_HEADLESS, 0, 0, 2, MUCHA, 3 }, { 3, UNIT_HOBGLOBLIN, 0, 2, 2, 22, 4 }, { 3, UNIT_GREMJERM, -1, -2, 2, MUCHA, 5 },
	{ 3, UNIT_JAPANESE, 1, 0, 6, 14, 0 }, { 3, UNIT_NORMAN, 1, 2, 6, MUCHA, 1 }, { 3, UNIT_VIKING, 4, -2, 6, MUCHA, 2 }, { 3, UNIT_GREEK, 4, 1, 6, MUCHA, 0 }, { 3, UNIT_ZULU, 2, 3, 7, MUCHA, 1 },
};
static const int CUANTOS = sizeof(PUESTOS) / sizeof(*PUESTOS);

extern "C" void preparar(int vuelta)
{
	if( vuelta < 3 )
		return;
	if( !buscar_campo() )
	{
		fprintf(stderr, "preparar: no hay un descampado\n");
		_Exit(1);
	}
	for( int dy = -8; dy < ALTO+8; dy++ )
		for( int dx = -8; dx < ANCHO+8; dx++ )
			if( campo_x+dx > 0 && campo_y+dy > 0 && campo_x+dx < MAX_WORLD_X_LOC-1 && campo_y+dy < MAX_WORLD_Y_LOC-1 )
				world.get_loc(campo_x+dx, campo_y+dy)->explored_on();
	FILE *f = fopen(getenv("QUIENES"), "w");
	for( int i = 0; f && i < 4; i++ )
		fprintf(f, "%d %d %d\n", i, campo_x+5+i%2*12, campo_y+4+i/2*10);
	if( f )
		fclose(f);
	short quien[CUANTOS];
	for( int i = 0; i < CUANTOS; i++ )
	{
		const Puesto &p = PUESTOS[i];
		quien[i] = sumar(p.tipo, campo_x+5+p.grupo%2*12+p.x, campo_y+4+p.grupo/2*10+p.y, p.mira, p.vida);
	}
	for( int i = 0; i < CUANTOS; i++ )
	{
		int primero = i;
		while( primero && PUESTOS[primero-1].grupo == PUESTOS[i].grupo )
			primero--;
		unit_array[quien[i]]->attack_unit(quien[primero+PUESTOS[i].contra]);
	}
	guardar("BATALLA.SAV");
	_Exit(0);
}
