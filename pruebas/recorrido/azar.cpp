// Órdenes al azar de una persona sobre una partida guardada, por el puente de Godot (7k-moderno, GPL-3.0-or-later).
// La corre pruebas/recorrido/azar.py.
//
//   azar lib7ksim.so DATOS CONFIG PARTIDA SEMILLA PASOS
//
// Cada 3 pasos hace algo que el panel o el mapa dejan hacer: aprieta un botón de una cosa propia, manda a un grupo con
// el clic derecho, mueve trabajadores o le da una orden a un espía. No se rinde ni se retira, y vende, demuele y
// desbanda poco. Escribe cada orden antes de seguir, así que después de una caída se ve cuáles fueron las últimas.
// Con la misma semilla hace siempre lo mismo. Sale con 0 si llega al final, y si no, con lo que haya pasado.
#include "sim.h"
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <vector>

#define SIM_ORDEN(NOMBRE, metodo, ...) #metodo,
static const char *const NOMBRES[] = { "", SIM_ORDENES(SIM_ORDEN) };
#undef SIM_ORDEN

static const SimApi *sim;
static uint32_t      semilla;
static int           cuadro, dadas;

static std::vector<SimUnidad>   unidades;		// lo que se ve en este paso
static std::vector<SimEdificio> edificios;
static std::vector<SimPueblo>   pueblos;
static std::vector<int32_t>     mias, mis_edificios, mis_pueblos;		// lo propio, y donde hay un espía propio

static int azar(int n)
{
	semilla = semilla * 1103515245u + 12345u;
	return n > 0 ? int((semilla >> 8) % n) : 0;
}

template <class T> static const T &una(const std::vector<T> &v) { return v[azar(v.size())]; }

static bool dar(const SimOrden &o)
{
	if( sim->puedo(&o) || sim->ordenar(&o) )
		return false;
	dadas++;
	printf("%d %s", cuadro, NOMBRES[o.tipo]);
	for( int d : o.dato )
		printf(" %d", d);
	for( int i = 0; i < o.cantidad; i++ )
		printf("%s%d", i ? " " : " : ", o.unidades[i]);
	printf("\n");
	fflush(stdout);
	return true;
}

static void mirar()
{
	const SimFoto *f = sim->foto();
	unidades.assign(f->unidades, f->unidades + f->cantidad_unidades);
	edificios.assign(f->edificios, f->edificios + f->cantidad_edificios);
	pueblos.assign(f->pueblos, f->pueblos + f->cantidad_pueblos);
	mias.clear();
	mis_edificios.clear();
	mis_pueblos.clear();
	for( const SimUnidad &u : unidades )
		if( u.propia )
			mias.push_back(u.recno);
	for( const SimEdificio &e : edificios )
		if( e.propio || e.espia )
			mis_edificios.push_back(e.recno);
	for( const SimPueblo &p : pueblos )
		if( p.propio || p.espia )
			mis_pueblos.push_back(p.recno);
}

// Un lugar a menos de 20 casilleros de esa unidad donde entre ese edificio, o un pueblo (0)
static bool lugar(int unidad, int tipo, int32_t *x, int32_t *y)
{
	const uint8_t *donde = sim->donde_construir(unidad, tipo);
	std::vector<int> cerca;
	for( const SimUnidad &u : unidades )
		for( int i = 0; u.recno == unidad && donde && i < SIM_MAPA*SIM_MAPA; i++ )
			if( donde[i] && abs(i%SIM_MAPA - u.x/32) < 20 && abs(i/SIM_MAPA - u.y/32) < 20 )
				cerca.push_back(i);
	if( cerca.empty() )
		return false;
	int i = una(cerca);
	*x = i % SIM_MAPA;
	*y = i / SIM_MAPA;
	return true;
}

static void un_boton()
{
	int cual = azar(3);
	const std::vector<int32_t> &cosas = cual == 0 ? mias : cual == 1 ? mis_edificios : mis_pueblos;
	if( cosas.empty() )
		return;
	int32_t recno = una(cosas), n;
	const SimAccion *a = sim->acciones("uep"[cual], &recno, 1, &n);
	std::vector<SimAccion> botones;
	for( int i = 0; i < n; i++ )
	{
		int o = a[i].orden;
		bool termina = o == SIM_ORDEN_RENDIRSE || o == SIM_ORDEN_RETIRARSE;
		bool deshace = o == SIM_ORDEN_VENDER || o == SIM_ORDEN_DEMOLER || o == SIM_ORDEN_DESBANDAR;
		if( !a[i].motivo && !termina && (!deshace || azar(8) == 0) )
			botones.push_back(a[i]);
	}
	if( botones.empty() )
		return;
	SimAccion b = una(botones);
	SimOrden o = { b.orden, { b.dato1, b.dato2, b.dato3, b.dato4, b.dato5 }, &recno, 1 };
	if( !b.falta )
		dar(o);
	else if( b.orden == SIM_ORDEN_CONSTRUIR || b.orden == SIM_ORDEN_ASENTAR )
	{
		if( lugar(recno, b.orden == SIM_ORDEN_ASENTAR ? 0 : b.dato2, &o.dato[b.falta-1], &o.dato[b.falta]) )
			dar(o);
	}
	else for( int vez = 0; vez < 60; vez++ )		// lo que falta, probando hasta que se pueda
	{
		for( int i = b.falta-1; i < 5; i++ )
			switch( azar(4) )
			{
			case 0: o.dato[i] = una(edificios).recno; break;
			case 1: o.dato[i] = una(pueblos).recno; break;
			case 2: o.dato[i] = una(unidades).recno; break;
			default: o.dato[i] = azar(12);
			}
		if( dar(o) )
			break;
	}
}

static void clic_derecho()
{
	if( mias.empty() )
		return;
	std::vector<int32_t> grupo;
	for( int i = 1+azar(6); i--; )
	{
		int32_t u = una(mias);
		bool esta = false;
		for( int32_t g : grupo )
			esta = esta || g == u;
		if( !esta )
			grupo.push_back(u);
	}
	SimOrden o = { SIM_ORDEN_MANDAR, { azar(SIM_MAPA), azar(SIM_MAPA) }, grupo.data(), int32_t(grupo.size()) };
	auto sobre = [&](int x, int y, int clase, int recno) { o.dato[0] = x; o.dato[1] = y; o.dato[2] = clase; o.dato[3] = recno; };
	switch( azar(4) )
	{
	case 0:
		break;		// el suelo
	case 1:
	{
		const SimUnidad &u = una(unidades);
		sobre(u.ocupa_x/32, u.ocupa_y/32, 'u', u.recno);
		break;
	}
	case 2:
	{
		int cual = mis_edificios.empty() || azar(3) == 0 ? una(edificios).recno : una(mis_edificios);
		for( const SimEdificio &e : edificios )
			if( e.recno == cual )
				sobre(e.x1, e.y1, 'e', e.recno);
		break;
	}
	default:
	{
		const SimPueblo &p = una(pueblos);
		sobre(p.x1, p.y1, 'p', p.recno);
	}
	}
	dar(o);
}

static void trabajadores()
{
	if( mis_edificios.empty() )
		return;
	int32_t e = una(mis_edificios), n;
	const SimTrabajador *t = (const SimTrabajador *) sim->detalle(SIM_DETALLE_TRABAJADOR, 0, e, &n);
	std::vector<SimTrabajador> gente(t, t+n);
	int que = azar(4);
	if( que == 3 )
	{
		for( int vez = 0; vez < 20 && !mis_pueblos.empty(); vez++ )
			if( dar({ SIM_ORDEN_TRAER_GENTE, { e, una(mis_pueblos), 1+azar(10) }, NULL, 0 }) )
				break;
	}
	else if( !gente.empty() )
	{
		SimTrabajador w = una(gente);
		if( que < 2 )
			dar({ w.cual ? SIM_ORDEN_SACAR_TRABAJADOR : SIM_ORDEN_SACAR_JEFE, { e, w.cual }, NULL, 0 });
		else if( !dar({ SIM_ORDEN_MUDAR_TRABAJADOR, { e, w.cual, una(pueblos).recno }, NULL, 0 }) )
			dar({ SIM_ORDEN_MUDAR_TRABAJADOR, { e, w.cual, w.pueblo }, NULL, 0 });
	}
}

static void un_espia()
{
	static const int ordenes[] = { SIM_ORDEN_CAMBIAR_MISION, SIM_ORDEN_SACAR_ESPIA, SIM_ORDEN_SACAR_ESPIA, SIM_ORDEN_PREMIAR_ESPIA,
		SIM_ORDEN_ASESINAR, SIM_ORDEN_TOMAR_CON_ESPIA };
	int32_t n;
	const SimAgente *a = (const SimAgente *) sim->detalle(SIM_DETALLE_AGENTE, 0, 0, &n);
	if( n )
	{
		int32_t espia = a[azar(n)].recno;
		dar({ ordenes[azar(6)], { espia }, NULL, 0 });
	}
}

int main(int argc, char **argv)
{
	void *lib = argc == 7 ? dlopen(argv[1], RTLD_NOW | RTLD_LOCAL) : NULL;
	if( !lib )
	{
		fprintf(stderr, "%s\n", argc == 7 ? dlerror() : "faltan datos");
		return 2;
	}
	sim = ((const SimApi *(*)(void)) dlsym(lib, "sim_api"))();
	SimOpciones op;
	memset(&op, 0, sizeof(op));
	op.datos = argv[2];
	op.config = argv[3];
	op.partida = argv[4];
	op.modo = SIM_CARGAR;
	semilla = atoi(argv[5]) * 7919u;
	int sigue = sim->version == SIM_VERSION ? sim->iniciar(&op) : int(SIM_ERROR);
	SimEstado e;
	for( int paso = 0; sigue == SIM_SIGUE && paso < atoi(argv[6]); paso++ )
	{
		sim->estado(&e);
		cuadro = e.cuadro;
		if( paso % 3 == 0 )
		{
			mirar();
			int que = azar(100);
			if( que < 50 )
				un_boton();
			else if( que < 75 )
				clic_derecho();
			else if( que < 95 )
				trabajadores();
			else
				un_espia();
		}
		sigue = sim->paso();
		if( sigue == SIM_TERMINADA )		// ganó o perdió: se sigue mirando
			sigue = sim->seguir();
	}
	if( sigue == SIM_ERROR )
	{
		fprintf(stderr, "%s\n", sim->error());
		return 1;
	}
	sim->estado(&e);
	printf("FIN %d órdenes, hasta el %04d-%02d-%02d\n", dadas, e.anio, e.mes, e.dia);
	fflush(stdout);
	_exit(0);		// lo que se prueba es la partida, no el cierre
}
