// Qué suena y cuán fuerte, para el frente 3D. GPL-3.0-or-later.
//
// Lo decide el mismo código que en el 2D: SERes busca en la tabla del juego qué sonido hace cada acción, con su propio azar
// (nunca el de la partida), y SECtrl deja cuatro iguales por vez, los más fuertes, y ninguno de más si faltan canales. Lo que
// acá cambia es la salida: en vez de tocarlos, los anota para que los toque Godot. Lo que el 2D decide mientras dibuja
// (lluvia, viento, fuego, trueno y temblor: ZoomMatrix::draw_weather_effects y draw_objects, OWORLD_Z.cpp) está copiado abajo.
//
// "./sk probar sonido3d" compara todo esto con el 2D, paso por paso.
#include "interno.h"

#include <ALL.h>
#include <audio_base.h>
#include <OCONFIG.h>
#include <OFILE.h>
#include <OF_INN.h>
#include <OFIRM.h>
#include <OGAMESET.h>
#include <ONATION.h>
#include <OSE.h>
#include <OSERES.h>
#include <OSPRITE.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OUNITRES.h>
#include <OWEATHER.h>
#include <OWORLD.h>
#include <SimEvent.h>

#include <algorithm>
#include <map>
#include <math.h>
#include <stdio.h>
#include <string.h>

enum { MAXIMO = 1024 };		// si nadie los pide, como al adelantar una partida, se pierden los más viejos

static std::vector<SimEvent>  pendientes;
static std::vector<SimSonido> salen;
static bool trueno, temblor, tiembla;
int se_escucha_x, se_escucha_y;

static void sale(int tipo, const char *nombre, int volumen, int paneo, int vuelve = 0)
{
	salen.push_back({ tipo, numero_de_sonido_de(nombre), volumen, paneo, vuelve });
}

// ------------------------------------------------------------------ la salida
//
// No se abre ningún aparato de sonido: de lo que sabe hacer AudioBase sólo se usan los archivos, y lo demás no hace nada.

SERes se_res;		// el del 2D está en AM.cpp, con lo de la pantalla

static class Salida : public AudioBase
{
public:
	int libres = 0;
	std::map<const char *, std::string> residentes;		// los de A_WAVE1.RES, que SECtrl nombra por su lugar en la memoria

	int play_resided_wav(char *datos, const DsVolume &v) override
	{
		return suena(residentes[datos].c_str(), v);
	}
	int play_wav(short cual, const DsVolume &v) override
	{
		return suena(wav_res.data_name(cual), v);
	}
	int get_free_wav_ch() override { return libres; }

	int init() override { return 0; }
	void deinit() override {}
	void yield() override {}
	int play_mid(char *) override { return 0; }
	int play_wav(char *, const DsVolume &) override { return 0; }
	int stop_wav(int) override { return 0; }
	int is_wav_playing(int) override { return 0; }
	int play_long_wav(const char *, const DsVolume &) override { return 0; }
	int stop_long_wav(int) override { return 0; }
	int is_long_wav_playing(int) override { return 0; }
	void volume_long_wav(int, const DsVolume &) override {}
	int play_loop_wav(const char *, int, const DsVolume &) override { return 0; }
	void stop_loop_wav(int) override {}
	void volume_loop_wav(int, const DsVolume &) override {}
	void fade_out_loop_wav(int, int) override {}
	DsVolume get_loop_wav_volume(int) override { return DsVolume(0, 0); }
	int is_loop_wav_fading(int) override { return 0; }
	int play_cd(int, int) override { return 0; }
	void stop_mid() override {}
	void stop_wav() override {}
	void stop_cd() override {}
	int is_mid_playing() override { return 0; }
	int is_wav_playing() override { return 0; }
	int is_cd_playing() override { return 0; }
	void toggle_mid(bool) override {}
	void toggle_wav(bool) override {}
	void toggle_cd(bool) override {}
	void set_mid_volume(int) override {}
	void set_wav_volume(int) override {}
	void set_cd_volume(int) override {}
	int get_wav_volume() const override { return 100; }

private:
	int suena(const char *nombre, const DsVolume &v)
	{
		if( libres <= 0 )
			return 0;
		libres--;
		sale(SIM_SUENA, nombre, v.ds_vol, v.ds_pan);
		return 1;
	}
} salida;

static SECtrl control(&salida);

static void abrir_archivos()
{
	if( control.init_flag )
		return;
	salida.wav_res.init(DIR_RES "A_WAVE2.RES", 0, 0);
	salida.wav_init_flag = true;
	control.init();
	for( int i = 1; i <= control.max_sound_effect; i++ )
		salida.residentes[control.res_wave.get_data(i)] = control.res_wave.data_name(i);
}

// Con la partida recién armada, que tiene abiertas las tablas del juego (game_set)
void sonidos_empezar(int voces)
{
	abrir_archivos();
	se_res.init1();
	se_res.init2(&control);
	if( voces )
		se_res.seed = voces;		// si no, la hora. Es el azar de SERes, que no toca el de la partida
	pendientes.clear();
	trueno = temblor = false;
	tiembla = weather.is_quake() != 0;
}

// ------------------------------------------------------------------ lo que cuentan las reglas

// Antes de vaciar la cola
void sonidos_juntar()
{
	if( pendientes.size() > MAXIMO )
		pendientes.erase(pendientes.begin(), pendientes.begin() + MAXIMO/2);
	for( int i = 0; i < sim_events.event_count; i++ )
		if( sim_events[i].type == SIM_SOUND )
			pendientes.push_back(sim_events[i]);
}

// Cada uno suena en el cuadro de su caída que dice la tabla del juego: se anotan todos, y suena ése
void sonido_al_caer(char clase, int cual, int x, int y)
{
	SimEvent e = {};
	e.type = SIM_SOUND;
	e.sound.type = SIM_SOUND_NEAR;
	e.sound.subject_type = clase;
	e.sound.subject_id = cual;
	e.sound.x_loc = x;
	e.sound.y_loc = y;
	strcpy(e.sound.name, "DIE");
	int cuadros = clase == 'S' ? sprite_res[cual]->die.frame_count : 1;
	for( e.sound.frame = 1; e.sound.frame <= cuadros; e.sound.frame++ )
		pendientes.push_back(e);
}

// Después de cada paso, donde el 2D dibuja
void sonidos_del_clima()
{
	if( world.lightning_signal == 108 )
		trueno = true;
	bool ahora = weather.is_quake() != 0;
	if( ahora && !tiembla )
		temblor = true;
	tiembla = ahora;
}

// Cuántos casilleros arden en lo que dibujaría el 2D, que mira 18 x 17 y tres más para cada lado
static int fuego(int x, int y)
{
	const int ANCHO = ZOOM_WIDTH/ZOOM_LOC_WIDTH, ALTO = ZOOM_HEIGHT/ZOOM_LOC_HEIGHT, AFUERA = 3;
	int x1 = x - ANCHO/2, y1 = y - ALTO/2, cuantos = 0;
	for( int j = std::max(y1 - AFUERA, 0); j < std::min(y1 + ALTO + AFUERA, world.max_y_loc); j++ )
		for( int i = std::max(x1 - AFUERA, 0); i < std::min(x1 + ANCHO + AFUERA, world.max_x_loc); i++ )
			cuantos += world.get_loc(i, j)->fire_str() > 0;
	return cuantos;
}

static void bucle(const char *nombre, bool hay, int volumen, int vuelve)
{
	RelVolume v(std::min(volumen, 100), 0);
	sale(SIM_SUENA_SIN_PARAR, nombre, hay ? DsVolume(v).ds_vol : -10000, 0, vuelve);
}

static void unica(const char *nombre, int volumen)
{
	RelVolume v(volumen, 0);
	sale(SIM_SUENA, nombre, DsVolume(v).ds_vol, 0);
}

// Con la cámara girada, el lugar se mide sobre los ejes de la pantalla, como en el 2D
static void acomodar(SimEvent &e, int x, int y, int giro)
{
	if( !giro )
		return;
	double a = giro * M_PI / 180, dx = e.sound.x_loc - x, dy = e.sound.y_loc - y;
	e.sound.x_loc = x + lround(dx * cos(a) - dy * sin(a));
	e.sound.y_loc = y + lround(dx * sin(a) + dy * cos(a));
}

const SimSonido *sonidos_sacar(int x, int y, int giro, int libres, int32_t *cantidad)
{
	se_escucha_x = x;
	se_escucha_y = y;
	salida.libres = libres;
	salen.clear();

	for( SimEvent &e : pendientes )		// SimView::play_sound()
	{
		if( e.sound.type != SIM_SOUND_NOTICE )
			acomodar(e, x, y, giro);
		switch( e.sound.type )
		{
		case SIM_SOUND_NEAR:
			se_res.sound(e.sound.x_loc, e.sound.y_loc, e.sound.frame, e.sound.subject_type, e.sound.subject_id, e.sound.name,
				e.sound.object_type, e.sound.object_id);
			break;
		case SIM_SOUND_FAR:
			se_res.far_sound(e.sound.x_loc, e.sound.y_loc, e.sound.frame, e.sound.subject_type, e.sound.subject_id, e.sound.name,
				e.sound.object_type, e.sound.object_id);
			break;
		case SIM_SOUND_AMBIENT:
		{
			PosVolume p(e.sound.x_loc - x, e.sound.y_loc - y);
			RelVolume v(p, 200, MAX_MAP_WIDTH);
			v.rel_vol = std::max(v.rel_vol, 80L);
			control.request(e.sound.name, v);
			break;
		}
		case SIM_SOUND_NOTICE:
			control.immediate_sound(e.sound.name);
			break;
		}
	}
	pendientes.clear();
	control.flush();

	if( trueno )
		unica("THUNDER", config.lightning_volume);
	if( temblor )
		unica("QUAKE", config.earthquake_volume);
	trueno = temblor = false;
	// de cada uno, desde qué muestra se repite
	int lluvia = weather.rain_scale(), viento = weather.wind_speed(), arden = fuego(x, y);
	bucle("RAIN", lluvia, config.rain_volume + lluvia, 11008);
	bucle("WIND", viento >= 20, config.wind_volume + 5 + viento/4, 25088);
	bucle("FIRE", arden, 80 + arden/2, 8447);

	*cantidad = salen.size();
	return salen.data();
}

// ------------------------------------------------------------------ lo que dice la gente

static void hablar(SimSoundType tipo, int x, int y, char de, int quien, const char *que)
{
	SimEvent e = {};
	e.type = SIM_SOUND;
	e.sound.type = tipo;
	e.sound.subject_type = de;
	e.sound.subject_id = quien;
	e.sound.x_loc = x;
	e.sound.y_loc = y;
	e.sound.frame = 1;
	strcpy(e.sound.name, que);
	pendientes.push_back(e);
}

// En el 2D está en Power::detect_select (al elegir), en Sys::detect_view y Power::detect_frame (al mandar), y en el panel de la posada
void sonidos_hablar(int que, int clase, int recno, int cual)
{
	if( que == SIM_VOZ_CONTRATADA )
	{
		if( firm_array.is_deleted(recno) || firm_array[recno]->firm_id != FIRM_INN || !firm_array[recno]->own_firm() )
			return;
		FirmInn *posada = (FirmInn *) firm_array[recno];
		if( cual >= 1 && cual <= posada->inn_unit_count )
			hablar(SIM_SOUND_FAR, posada->center_x, posada->center_y, 'S', unit_res[posada->inn_unit_array[cual-1].unit_id]->sprite_id, "RDY");
		return;
	}
	if( clase == 'u' )
	{
		if( unit_array.is_deleted(recno) || !unit_array[recno]->is_own() || !unit_array[recno]->is_visible() )
			return;
		Unit *u = unit_array[recno];
		if( que == SIM_VOZ_ELEGIDA ? se_res.mark_select_object_time() : se_res.mark_command_time() )		// comparten el freno: una cada 0,6 s
			hablar(que == SIM_VOZ_ELEGIDA ? SIM_SOUND_NEAR : SIM_SOUND_FAR, u->cur_x_loc(), u->cur_y_loc(), 'S', u->sprite_id, que == SIM_VOZ_ELEGIDA ? "SEL" : "ACK");
	}
	else if( clase == 'e' )
	{
		if( firm_array.is_deleted(recno) || !firm_array[recno]->own_firm() || !se_res.mark_select_object_time() )
			return;
		Firm *f = firm_array[recno];
		hablar(SIM_SOUND_NEAR, f->center_x, f->center_y, 'F', f->firm_id, f->under_construction ? "SELU" : "SEL");
	}
	else if( clase == 'p' )
	{
		if( town_array.is_deleted(recno) || !nation_array.player_recno || town_array[recno]->nation_recno != nation_array.player_recno
			|| !se_res.mark_select_object_time() )
			return;
		hablar(SIM_SOUND_NEAR, town_array[recno]->center_x, town_array[recno]->center_y, 'T', 0, "SEL");
	}
}

// ------------------------------------------------------------------ los archivos

// Un .WAV entero, tal como está en los datos del juego
const uint8_t *onda_de(const char *nombre, int32_t *largo)
{
	static std::vector<uint8_t> datos;
	datos.clear();
	abrir_archivos();
	if( int i = control.res_wave.get_index(nombre) )
	{
		const uint8_t *p = (const uint8_t *) control.res_wave.get_data(i);
		datos.assign(p, p + 8 + (p[4] | p[5] << 8 | p[6] << 16 | p[7] << 24));		// lo que dice el encabezado RIFF
	}
	else if( int i = salida.wav_res.get_index(nombre) )
	{
		int mide = 0;
		File *f = salida.wav_res.get_file(i, mide);
		datos.resize(mide);
		if( !f || !f->file_read(datos.data(), mide) )
			datos.clear();
	}
	else if( FILE *f = !strpbrk(nombre, "/.") ? fopen((std::string(DIR_SOUND) + nombre + ".WAV").c_str(), "rb") : NULL )
	{
		uint8_t parte[4096];
		while( size_t n = fread(parte, 1, sizeof(parte), f) )
			datos.insert(datos.end(), parte, parte + n);
		fclose(f);
	}
	if( datos.size() & 1 )		// a PE_A3 le falta el relleno del final, y Godot se queja
	{
		datos.push_back(0);
		datos[4]++;		// en el encabezado mide uno más; ninguno de los impares termina en 255
	}
	*largo = datos.size();
	return datos.empty() ? NULL : datos.data();
}
