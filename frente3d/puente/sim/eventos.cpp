// Lo que las reglas anotan en su cola de eventos (juego/include/SimEvent.h), para el frente 3D. GPL-3.0-or-later.
//
// La misma cola la vacía después sim.cpp. Acá se copia antes, sin lo que el jugador no puede saber: del 2D
// nadie se entera de que algo nació o murió en la niebla, y sus sonidos se oyen sólo si están cerca de lo que se mira.
#include "interno.h"

#include <ALL.h>
#include <OFIRM.h>
#include <ONATION.h>
#include <ONEWS.h>
#include <OSPRITE.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OWORLD.h>
#include <SimEvent.h>

#include <algorithm>
#include <map>
#include <string.h>

enum { MAXIMO = 8192 };		// si nadie los pide, se pierden los más viejos

static std::vector<SimEvento>         eventos;
static std::map<std::string, int32_t> numero_de_sonido;
static std::vector<std::string>       sonidos;
static std::vector<News>              noticias_vistas;		// la lista entera, como estaba

static bool misma(const News &a, const News &b)
{
	return !memcmp((const void *) &a, (const void *) &b, sizeof(News));
}

static void anotar_noticias()
{
	noticias_vistas.clear();
	for( int i = 1; i <= news_array.size(); i++ )
		noticias_vistas.push_back(*news_array[i]);
}

void eventos_empezar()
{
	eventos.clear();
	anotar_noticias();
	sim_events.clear();
}

static SimEvento &nuevo(int tipo)
{
	if( eventos.size() >= MAXIMO )
		eventos.erase(eventos.begin(), eventos.begin() + MAXIMO/2);
	eventos.push_back({ tipo, 0, 0, 0, 0, 0, -1, -1, 0, 0 });
	return eventos.back();
}

int numero_de_sonido_de(const char *nombre)
{
	auto e = numero_de_sonido.find(nombre);
	if( e != numero_de_sonido.end() )
		return e->second;
	sonidos.push_back(nombre);
	return numero_de_sonido[nombre] = sonidos.size();
}

const char *nombre_de_sonido(int cual)
{
	return cual >= 1 && cual <= (int) sonidos.size() ? sonidos[cual-1].c_str() : "";
}

static bool del_jugador(int clase, int recno)
{
	int yo = nation_array.player_recno;
	switch( clase )
	{
	case 'u': return recno <= unit_array.size() && !unit_array.is_truly_deleted(recno) && unit_array[recno]->is_own();
	case 'e': return recno <= firm_array.size() && !firm_array.is_deleted(recno) && firm_array[recno]->nation_recno == yo;
	case 'p': return recno <= town_array.size() && !town_array.is_deleted(recno) && town_array[recno]->nation_recno == yo;
	}
	return false;
}

// Lo que se borró ya no se puede mirar, y su recno puede ser de otro: vale lo que decía la última foto
static bool se_sabe(int clase, int recno, bool borrado)
{
	if( !nation_array.player_recno || clase == 'r' )
		return true;
	return foto_estaba(clase, recno) || (!borrado && (del_jugador(clase, recno) || foto_a_la_vista(clase, recno)));
}

static void juntar_objeto(const SimEvent &e)
{
	static const int clases[] = { 'u', 'e', 'p', 's', 'r' };		// SimObjectType
	int clase = clases[int(e.object.type)], dato1 = e.object.para;

	if( !se_sabe(clase, e.object.recno, e.object.change == SIM_DELETED) )
		return;
	SimEvento &n = nuevo(SIM_EV_OBJETO);
	n.clase = clase;
	n.recno = e.object.recno;
	n.cambio = e.object.change;		// los dos enumerados van en el mismo orden: abajo
	n.dato1 = dato1;
	n.dato2 = e.object.para2;
}

static_assert( int(SIM_ACTUALIZADO) == SIM_UPDATED && int(SIM_BORRADO) == SIM_DELETED && int(SIM_ESCONDIDO) == SIM_HIDDEN && int(SIM_LLEGO) == SIM_ARRIVED
	&& int(SIM_TRABAJADORES) == SIM_WORKERS && int(SIM_SE_FUE_UNO) == SIM_WORKER_LEFT && int(SIM_SE_FUERON_DE_LA_POSADA) == SIM_HIRE_LEFT
	&& int(SIM_SOBORNADO) == SIM_BRIBED && int(SIM_ASESINADO) == SIM_ASSASSINATED
	&& int(SIM_LICENCIADO) == SIM_RESIGNED && int(SIM_ASUSTADO) == SIM_FRIGHTENED, "SimChange cambió: ver sim.h" );
static_assert( BRIBE_SUCCEED == 1 && BRIBE_FAIL == 2 && ASSASSINATE_FAIL == 0 && ASSASSINATE_SUCCEED_AT_LARGE == 1 && ASSASSINATE_SUCCEED_KILLED == 2, "ver SIM_SOBORNADO en sim.h" );

static void juntar_sonido(const SimEvent &e)
{
	static const int tipos[] = { SIM_EV_SONIDO, SIM_EV_SONIDO_LEJOS, SIM_EV_AMBIENTE, SIM_EV_AVISO };		// SimSoundType
	bool lugar = e.sound.type != SIM_SOUND_NOTICE;

	if( lugar && (e.sound.x_loc < 0 || e.sound.y_loc < 0 || e.sound.x_loc >= MAX_WORLD_X_LOC || e.sound.y_loc >= MAX_WORLD_Y_LOC) )
		return;
	if( lugar && e.sound.type == SIM_SOUND_NEAR && !world.get_loc(e.sound.x_loc, e.sound.y_loc)->explored() )
		return;
	SimEvento &n = nuevo(tipos[int(e.sound.type)]);
	n.clase = e.sound.subject_type;
	n.recno = e.sound.subject_id;
	n.dato1 = e.sound.object_type;
	n.dato2 = e.sound.object_id;
	if( lugar )
	{
		n.x = e.sound.x_loc;
		n.y = e.sound.y_loc;
	}
	n.sonido = numero_de_sonido_de(e.sound.name);
	n.cuadro = e.sound.frame;
}

// Por qué se fue un edificio. Las reglas no lo dicen, pero justo antes de borrarlo anotan lo que suena ahí, y es distinto en cada
// caso: Unit::hit_firm, el fuego, el tornado y el terremoto, "DIE"; Firm::sell_firm, "SELL"; Firm::destruct_firm, "DEST".
// Firm::cancel_construction y NationBase::close_all_firm no anotan nada.
static int por_que_se_fue(int hasta, const SimEdificio *antes)
{
	for( int i = hasta - 1; i >= 0; i-- )
	{
		const SimEvent &e = sim_events[i];
		if( e.type != SIM_SOUND || e.sound.subject_type != 'F' || e.sound.x_loc < antes->x1 || e.sound.x_loc > antes->x2
				|| e.sound.y_loc < antes->y1 || e.sound.y_loc > antes->y2 )
			continue;
		if( !strcmp(e.sound.name, "DIE") )
			return SIM_BAJA_DESTRUIDO;
		if( !strcmp(e.sound.name, "SELL") )
			return SIM_BAJA_VENDIDO;
		if( !strcmp(e.sound.name, "DEST") )
			return SIM_BAJA_DEMOLIDO;
	}
	return antes->en_obra ? SIM_BAJA_CANCELADO : SIM_BAJA_CERRADO;
}

// Antes de vaciar la cola
void eventos_juntar()
{
	for( int i = 0; i < sim_events.event_count; i++ )
	{
		const SimEvent &e = sim_events[i];
		switch( e.type )
		{
		case SIM_OBJECT:
			if( e.object.type == SIM_FIRM && e.object.change == SIM_DELETED )
				if( const SimEdificio *antes = foto_edificio(e.object.recno) )
				{
					int motivo = por_que_se_fue(i, antes);
					foto_baja(e.object.recno, motivo);
					if( motivo == SIM_BAJA_VENDIDO || motivo == SIM_BAJA_CANCELADO )		// en pantalla se derrumba, y las reglas no anotan ese ruido
						sonido_al_caer('F', antes->tipo, (antes->x1 + antes->x2)/2, (antes->y1 + antes->y2)/2);
				}
			if( e.object.type == SIM_UNIT && e.object.change == SIM_RESIGNED )
				if( const SimUnidad *antes = foto_unidad(e.object.recno) )
				{
					foto_licenciada(e.object.recno);
					sonido_al_caer('S', antes->sprite, antes->ocupa_x/ZOOM_LOC_WIDTH, antes->ocupa_y/ZOOM_LOC_HEIGHT);
				}
			if( e.object.type == SIM_UNIT && e.object.change == SIM_FRIGHTENED )
				foto_asustada(e.object.recno, e.object.para);
			juntar_objeto(e);
			break;
		case SIM_SOUND:
			juntar_sonido(e);
			break;
		case SIM_SELECT_NONE:
			nuevo(SIM_EV_SALEN);
			break;
		case SIM_SELECT_UNIT:
		case SIM_SELECT_ONLY:		// un barco que zarpa
		{
			SimEvento &n = nuevo(SIM_EV_SALE);
			n.clase = 'u';
			n.recno = e.object.recno;
			n.dato1 = e.type == SIM_SELECT_ONLY || e.object.para;
			break;
		}
		case SIM_POWER:
			nuevo(SIM_EV_TERRITORIO);
			break;
		}
	}
	// las noticias no pasan por esa cola. Se borran de cualquier lado y se agregan al final: las que no estaban son nuevas
	int hay = news_array.size(), habia = noticias_vistas.size();
	if( hay == habia && (!hay || misma(noticias_vistas.back(), *news_array[hay])) )
		return;
	int vieja = 0;
	for( int i = 1; i <= hay; i++ )
	{
		while( vieja < habia && !misma(noticias_vistas[vieja], *news_array[i]) )
			vieja++;
		if( vieja++ >= habia )
			nuevo(SIM_EV_NOTICIA).recno = i;
	}
	anotar_noticias();
}

void eventos_no_se_pudo(int orden, int motivo)
{
	SimEvento &n = nuevo(SIM_EV_NO_SE_PUDO);
	n.recno = orden;
	n.dato1 = motivo;
}

const SimEvento *eventos_sacar(int32_t *cantidad)
{
	static std::vector<SimEvento> entregados;
	entregados.swap(eventos);
	eventos.clear();
	*cantidad = entregados.size();
	return entregados.data();
}
