// Los informes secretos: ver los reportes de otro reino con un espía metido en uno de sus lugares. GPL-3.0-or-later.
//
// En el 2D son los mismos reportes, con Info::viewing_nation_recno en el otro reino y Info::viewing_spy_recno en el espía. Esos dos se
// guardan con la partida y los miran las reglas, así que acá no se tocan: qué informe está abierto se anota aparte, y lo único que
// entra en la partida es que lo descubrieron, como una orden más (en red, el 2D manda MSG_SPY_EXPOSED).
#include "interno.h"

#include <ALL.h>
#include <OFIRM.h>
#include <ONATION.h>
#include <OSPY.h>
#include <OTOWN.h>

enum { INFORMES = 7 };		// SECRET_REPORT_COUNT, en OSPYAIF.cpp. En el mismo orden que SIM_REPORTE_*

static struct { int espia, cual, reino; } abierto;

// El reino al que ese espía le puede robar algo ahora, o 0
static int reino_espiado(int espia)
{
	int yo = nation_array.player_recno;
	if( !yo || nation_array.is_deleted(yo) || espia < 1 || espia > spy_array.size() || spy_array.is_deleted(espia) )
		return 0;
	Spy *e = spy_array[espia];
	int reino = e->true_nation_recno == yo ? e->spy_place_nation_recno() : 0;		// 0 si anda suelto
	return reino != yo ? reino : 0;
}

void secretos_de_un_espia(int espia, std::vector<SimSecreto> &filas)
{
	for( int i = 0; reino_espiado(espia) && i < INFORMES; i++ )
	{
		int hace_falta = std::max(int(secret_view_skill_array[i]), MIN_VIEW_SECRET_SPYING_SKILL);
		filas.push_back({ SIM_REPORTE_REINOS + i, hace_falta, spy_array[espia]->spy_skill >= hace_falta });
	}
}

static void cerrar()
{
	int espia = abierto.espia;
	secretos_olvidar();
	if( espia && spy_array.size() >= espia && !spy_array.is_deleted(espia) && sorteo_de_espia(espia) )
		orden_encolar({ SIM_ORDEN_DELATAR, { espia }, {} });
}

void secretos_olvidar()
{
	abierto = {};
}

void secretos_revisar()
{
	if( abierto.espia && reino_espiado(abierto.espia) != abierto.reino )
		cerrar();
}

bool secretos_mirar(int espia, int cual)
{
	cerrar();
	std::vector<SimSecreto> puede;
	secretos_de_un_espia(espia, puede);
	for( const SimSecreto &s : puede )
		if( s.reporte == cual && s.alcanza )
			abierto = { espia, cual, reino_espiado(espia) };
	return !cual || abierto.espia;
}

int secretos_de(int cual)
{
	bool ese = abierto.cual == cual || (abierto.cual == SIM_REPORTE_REINOS && cual == SIM_REPORTE_CARTAS);		// son dos solapas del mismo
	return abierto.espia && ese && reino_espiado(abierto.espia) == abierto.reino ? abierto.reino : 0;
}

int secretos_espia()
{
	return abierto.espia;
}
