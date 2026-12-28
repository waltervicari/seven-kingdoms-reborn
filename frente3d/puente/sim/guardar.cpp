// Guardar la partida como el 2D, para que la abra el 2D. GPL-3.0-or-later.
#include "interno.h"

#include <ALL.h>
#include <OGAME.h>
#include <OGFILE.h>
#include <OCONFIG.h>
#include <ODATE.h>
#include <OSYS.h>
#include <gettext.h>
#include <OWORLDMT.h>
#include <SimFront.h>

#include <ODIR.h>
#ifdef USE_WINDOWS
#include <io.h>
#define fsync _commit
#else
#include <dirent.h>
#endif
#include <string.h>
#include <strings.h>
#include <sys/stat.h>
#include <unistd.h>

enum { ANCHO_2D = ZOOM_WIDTH / ZOOM_LOC_WIDTH, ALTO_2D = ZOOM_HEIGHT / ZOOM_LOC_HEIGHT };		// lo que se ve del mapa en el 2D

static int mira_x, mira_y;

static int entre(int n, int maximo)
{
	return n < 0 ? 0 : n > maximo ? maximo : n;
}

// SimFront::store_view(). Quedan el modo del minimapa, que está siempre al día, y la página de la lección del archivo que se cargó; la
// orden que alguien dejó a medio dar en el 2D no, porque ya no viene al caso
void vista_dejar()
{
	SavedView v;
	v.map_mode = saved_view.map_mode;
	v.power_mode = saved_view.power_mode;
	v.cur_tutor_id = saved_view.cur_tutor_id;
	v.cur_text_block_id = saved_view.cur_text_block_id;
	v.cur_x_loc = entre(mira_x - ANCHO_2D/2, SIM_MAPA - ANCHO_2D);
	v.cur_y_loc = entre(mira_y - ALTO_2D/2, SIM_MAPA - ALTO_2D);
	saved_view = v;
}

void vista_leer(int32_t *x, int32_t *y)
{
	*x = entre(saved_view.cur_x_loc + ANCHO_2D/2, SIM_MAPA-1);
	*y = entre(saved_view.cur_y_loc + ALTO_2D/2, SIM_MAPA-1);
}

// MapMatrix::map_mode y power_mode
void minimapa_poner(int modo, bool en_el_suelo)
{
	saved_view.map_mode = entre(modo, MAP_MODE_COUNT-1);
	saved_view.power_mode = en_el_suelo;
}

void minimapa_leer(int32_t *modo, int32_t *en_el_suelo)
{
	*modo = entre(saved_view.map_mode, MAP_MODE_COUNT-1);
	*en_el_suelo = saved_view.power_mode != 0;
}

static bool copiar(const std::string &de, const std::string &a, bool al_disco)
{
	FILE *f = fopen(de.c_str(), "rb"), *g = f ? fopen(a.c_str(), "wb") : NULL;
	char trozo[65536];
	size_t n;
	bool bien = g != NULL;
	while( bien && (n = fread(trozo, 1, sizeof(trozo), f)) > 0 )
		bien = fwrite(trozo, 1, n, g) == n;
	bien = bien && !ferror(f) && !fflush(g) && (!al_disco || !fsync(fileno(g)));
	if( f )
		fclose(f);
	if( g && fclose(g) )
		bien = false;
	return bien;
}

// NULL si anduvo; si no, qué falló. El juego escribe derecho sobre el archivo, y si falla lo borra: acá se arma aparte, y recién
// cuando está entero toma el lugar del que hubiera, que puede quedar con otro nombre. al_disco: no volver hasta que esté en el disco,
// que con el disco ocupado puede tardar
static const char *guardar_en(const std::string &carpeta, const std::string &nombre, int x, int y, const char *el_que_estaba, bool al_disco)
{
	std::string aparte = carpeta_config + "guardando/", antes = sys.dir_config, parte = carpeta + nombre + ".parte";
	GameFile archivo;

	mkdir(aparte.c_str(), 0777);
	mira_x = x;
	mira_y = y;
	strcpy(sys.dir_config, aparte.c_str());
	bool bien = archivo.save_game(nombre.c_str());
	strcpy(sys.dir_config, antes.c_str());
	if( !bien )
		return archivo.status_str();

	bien = copiar(aparte + nombre, parte, al_disco);
	if( bien && el_que_estaba && !access((carpeta + nombre).c_str(), F_OK) )
		bien = !rename((carpeta + nombre).c_str(), (carpeta + el_que_estaba).c_str());
	bien = bien && !rename(parte.c_str(), (carpeta + nombre).c_str());
	remove((aparte + nombre).c_str());
	if( !bien )
		remove(parte.c_str());
	return bien ? NULL : "no se pudo escribir en la carpeta";
}

const char *partida_guardar(const std::string &carpeta, const std::string &nombre, int x, int y)
{
	return guardar_en(carpeta, nombre, x, y, NULL, true);
}

// Sys::auto_save, con nombres propios: AUTO.SAV y AUTO2.SAV son de la última partida jugada en el 2D, y no se tocan. En medio de la
// partida, y sin que se note: no espera al disco
const char *partida_guardar_sola(const std::string &carpeta, int x, int y)
{
	return guardar_en(carpeta, "AUTO3D.SAV", x, y, "AUTO3D2.SAV", false);
}

// GameFileArray::disp_entry_info
std::string partida_dice(const char *ruta)
{
	GameFile archivo;
	if( !ruta || access(ruta, R_OK) || !archivo.read_game_header(ruta) )
		return "";
	std::string rey = std::string(_("King")) + " " + config.disp_player_name(archivo.player_name);
	int color = 0;		// el archivo trae el de la paleta
	for( int i = 1; i <= MAX_COLOR_SCHEME; i++ )
		if( game.color_remap_array[i].main_color == archivo.nation_color )
			color = i;
	return texto_limpio(rey.c_str()) + "\t" + texto_limpio(date.date_str(archivo.game_date, 1)) + "\t" + std::to_string(color);
}

// Las cuatro letras las pone el juego; el número, el primero libre
std::string partida_nombre(const std::string &carpeta)
{
	GameFile archivo;
	archivo.set_file_name();		// ELEN_001.SAV
	std::string letras = std::string(archivo.file_name).substr(0, 5);

	bool usado[1000] = {};
#ifdef USE_WINDOWS		// sin mirar mayúsculas, como todo ahí
	Directory directorio;
	directorio.read((carpeta + letras + "*").c_str());
	for( int i = 1; i <= directorio.size(); i++ )
		usado[atoi(directorio[i]->name+5) % 1000] = true;
#else
	if( DIR *d = opendir(carpeta.c_str()) )
	{
		while( dirent *e = readdir(d) )
			if( !strncasecmp(e->d_name, letras.c_str(), 5) )
				usado[atoi(e->d_name+5) % 1000] = true;
		closedir(d);
	}
#endif
	for( int n = 1; n < 1000; n++ )
		if( !usado[n] )
		{
			char s[16];
			snprintf(s, sizeof(s), "%s%03d.SAV", letras.c_str(), n);
			return s;
		}
	return "";
}
