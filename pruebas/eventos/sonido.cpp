// Lo que el 2D haría sonar en cada paso, con una cámara que elige esta prueba (7k-moderno, GPL-2.0-or-later). Se enlaza junto con
// sonda.cpp, ordenes.cpp y todas.cpp, que juegan. "./sk probar sonido3d" repite la misma partida en la escena 3D, con la misma cámara,
// y compara con lo que pide Godot.
//
// No abre ningún aparato: SECtrl y ZoomMatrix hacen todo lo suyo, y acá se anota lo que le piden al audio, después de elegir cuáles
// entran en los 24 canales. Los de los paneles y los que contestan al elegir una unidad no van: son de quien juega, no de la partida.
//
//   SONIDOS   un renglón por sonido: paso, nombre, volumen y paneo; y uno por paso con los que se repiten (~)
//   CAMARAS   desde qué paso, y a qué casillero mira
#include <ALL.h>
#include <OAUDIO.h>
#include <OCONFIG.h>
#include <OFIRM.h>
#include <ONATION.h>
#include <OSE.h>
#include <OSERES.h>
#include <OSPRITE.h>
#include <OSYS.h>
#include <OTOWN.h>
#include <OUNIT.h>
#include <OWORLD.h>
#include <SimView.h>
#include <map>
#include <stdio.h>
#include <stdlib.h>
#include <string>
#include <vector>

enum { CANALES = 24, CAMBIA = 30 };		// cada cuántos pasos mira otro lugar

static FILE *sonidos, *camaras;
static int   paso = 1, libres, hondura, donde_x, donde_y;		// paso: el que se está jugando
static bool  empezo;
static std::map<const char *, std::string> residentes;
static std::map<std::string, long> bucles = { { "RAIN", -10000 }, { "WIND", -10000 }, { "FIRE", -10000 } };

static std::string limpio(const char *archivo)
{
	std::string s = archivo;
	size_t barra = s.rfind('/') + 1;
	return s.substr(barra, s.rfind('.') - barra);
}

static int anotar(const char *nombre, const DsVolume &v)
{
	if( empezo && sonidos )
		fprintf(sonidos, "%d %s %ld %ld\n", paso, nombre, v.ds_vol, v.ds_pan);
	return 1;
}

static class : public Audio
{
	int play_resided_wav(char *datos, const DsVolume &v) override { return libres > 0 ? libres--, anotar(residentes[datos].c_str(), v) : 0; }
	int play_wav(short cual, const DsVolume &v) override { return libres > 0 ? libres--, anotar(audio.wav_res.data_name(cual), v) : 0; }
	int get_free_wav_ch() override { return libres; }
} oidos;

// ------------------------------------------------------------------ la cámara

static void mirar_a(int x, int y)
{
	const ZoomMatrix *z = world.zoom_matrix;
	int medio_x = z->disp_x_loc/2, medio_y = z->disp_y_loc/2;
	donde_x = MAX(medio_x, MIN(x, MAX_WORLD_X_LOC - z->disp_x_loc + medio_x));
	donde_y = MAX(medio_y, MIN(y, MAX_WORLD_Y_LOC - z->disp_y_loc + medio_y));
	fprintf(camaras, "%d %d %d\n", paso, donde_x, donde_y);
}

// Por turno: una pelea, una obra del jugador, un pueblo suyo y un lugar cualquiera. A veces corrido, que se oiga desde lejos
static void elegir_lugar()
{
	static int turno;
	int corrido = turno % 3 == 1 ? 12 : turno % 5 == 2 ? -25 : 0;
	std::vector<std::pair<int, int>> v;
	int que = turno++ % 4;
	if( que != 1 && que != 2 )
		for( int i = 1; i <= unit_array.size(); i++ )
			if( !unit_array.is_deleted(i) && unit_array[i]->is_visible() && unit_array[i]->cur_action == SPRITE_ATTACK )
				v.push_back({ unit_array[i]->cur_x_loc(), unit_array[i]->cur_y_loc() });
	if( que == 1 )
		for( int i = 1; i <= firm_array.size(); i++ )
			if( !firm_array.is_deleted(i) && firm_array[i]->under_construction )
				v.push_back({ firm_array[i]->center_x, firm_array[i]->center_y });
	if( v.empty() )
		for( int i = 1; i <= town_array.size(); i++ )
			if( !town_array.is_deleted(i) && (town_array[i]->nation_recno == nation_array.player_recno || que == 3) )
				v.push_back({ town_array[i]->center_x, town_array[i]->center_y });
	if( v.empty() )
		v.push_back({ 100, 100 });
	std::pair<int, int> cual = v[turno*7 % v.size()];
	mirar_a(cual.first + corrido, cual.second - corrido/2);
}

struct Mirando		// mientras se decide qué suena, el 2D mira donde dice esta prueba; la mano sigue con lo suyo
{
	short x, y;
	Mirando()
	{
		x = world.zoom_matrix->top_x_loc;
		y = world.zoom_matrix->top_y_loc;
		if( empezo && !hondura++ )
		{
			world.zoom_matrix->top_x_loc = donde_x - world.zoom_matrix->disp_x_loc/2;
			world.zoom_matrix->top_y_loc = donde_y - world.zoom_matrix->disp_y_loc/2;
		}
		config.sound_effect_flag = empezo;
	}
	~Mirando()
	{
		if( !empezo || --hondura )
			return;
		world.zoom_matrix->top_x_loc = x;
		world.zoom_matrix->top_y_loc = y;
		config.sound_effect_flag = 0;
	}
};

extern "C" {

void __real__ZN8AutoTest11before_loopEv(void *);
void __wrap__ZN8AutoTest11before_loopEv(void *self)
{
	__real__ZN8AutoTest11before_loopEv(self);
	if( !getenv("SONIDOS") )
		return;
	sim_view.process();		// lo de antes del primer paso no cuenta
	sonidos = fopen(getenv("SONIDOS"), "w");
	camaras = fopen(getenv("CAMARAS"), "w");
	setvbuf(sonidos, NULL, _IOLBF, 0);
	setvbuf(camaras, NULL, _IOLBF, 0);
	se_res.seed = 1;		// en el puente también: la opción "voces"
	libres = CANALES;
	elegir_lugar();
	empezo = true;
}

void __real__ZN7SimView7processEv(SimView *);
void __wrap__ZN7SimView7processEv(SimView *self) { Mirando m; __real__ZN7SimView7processEv(self); }

void __real__ZN6SECtrl5flushEv(SECtrl *);
void __wrap__ZN6SECtrl5flushEv(SECtrl *) {}		// en el 2D es en la vuelta siguiente; acá, al final del paso

void __real__ZN3Sys10disp_frameEv(Sys *);
void __wrap__ZN3Sys10disp_frameEv(Sys *self)
{
	if( !empezo )
	{
		config.sound_effect_flag = 1;		// para que la lluvia ya empezada suene
		__real__ZN3Sys10disp_frameEv(self);
		config.sound_effect_flag = 0;
		return;
	}
	Mirando m;
	__real__ZN6SECtrl5flushEv(&se_ctrl);
	__real__ZN3Sys10disp_frameEv(self);
	fprintf(sonidos, "%d ~ lluvia=%ld viento=%ld fuego=%ld\n", paso, bucles["RAIN"], bucles["WIND"], bucles["FIRE"]);
	libres = CANALES;
	if( paso++ % CAMBIA == 0 )
		elegir_lugar();
}

// ------------------------------------------------------------------ el audio

int __wrap__ZN11OpenALAudio4initEv(OpenALAudio *self)
{
	self->init_flag = self->wav_init_flag = self->wav_flag = true;
	self->wav_res.init(DIR_RES "A_WAVE2.RES", 0, 0);
	return 1;
}
void __wrap__ZN11OpenALAudio6deinitEv(OpenALAudio *) {}

void __real__ZN6SECtrl4initEv(SECtrl *);
void __wrap__ZN6SECtrl4initEv(SECtrl *self)
{
	__real__ZN6SECtrl4initEv(self);
	self->audio_ptr = &oidos;
	for( int i = 1; i <= self->max_sound_effect; i++ )
		residentes[self->res_wave.get_data(i)] = self->res_wave.data_name(i);
}

// El canal de cada uno: 1 la lluvia, 2 el viento, 3 el fuego. Callarse de a poco dura menos que un paso
static const char *canales[] = { "", "RAIN", "WIND", "FIRE" };
static bool apagandose[4];

int __wrap__ZN11OpenALAudio13play_loop_wavEPKciRK8DsVolume(OpenALAudio *, const char *archivo, int, const DsVolume &v)
{
	for( int i = 1; i < 4; i++ )
		if( limpio(archivo) == canales[i] )
		{
			bucles[canales[i]] = v.ds_vol;
			apagandose[i] = false;
			return i;
		}
	return 0;
}
void __wrap__ZN11OpenALAudio15volume_loop_wavEiRK8DsVolume(OpenALAudio *, int i, const DsVolume &v) { bucles[canales[i]] = v.ds_vol; }
void __wrap__ZN11OpenALAudio13stop_loop_wavEi(OpenALAudio *, int i) { bucles[canales[i]] = -10000; }
void __wrap__ZN11OpenALAudio17fade_out_loop_wavEii(OpenALAudio *, int i, int) { bucles[canales[i]] = -10000; apagandose[i] = true; }
int __wrap__ZN11OpenALAudio18is_loop_wav_fadingEi(OpenALAudio *, int i) { return apagandose[i]; }
DsVolume __wrap__ZN11OpenALAudio19get_loop_wav_volumeEi(OpenALAudio *, int i) { return DsVolume(bucles[canales[i]], 0); }

int __wrap__ZN11OpenALAudio13play_long_wavEPKcRK8DsVolume(OpenALAudio *, const char *archivo, const DsVolume &v)
{
	return anotar(limpio(archivo).c_str(), v);
}

}	// extern "C"
