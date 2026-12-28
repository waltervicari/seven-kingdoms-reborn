// Cuánto deja OpenAL en cada parlante con lo que le pide el 2D (7k-moderno, GPL-2.0-or-later). Dibuja en memoria: no abre ningún aparato.
// "./sk probar sonido3d" lo usa para comprobar que Godot suena igual.
//
//   openal CANALES:PANEO ...    paneo de -1 a 1. Por cada uno, un renglón: izquierda y derecha, 1 = entero
//
// La posición es la de set_source_panning(), en openal_audio.cpp. El 2D no toca nada más: la atenuación por distancia es la que trae OpenAL.
#include <AL/al.h>
#include <AL/alc.h>
#include <AL/alext.h>
#include <math.h>
#include <stdio.h>
#include <vector>

enum { RITMO = 44100, LARGO = RITMO/2 };

int main(int argc, char **argv)
{
	auto abrir = (LPALCLOOPBACKOPENDEVICESOFT) alcGetProcAddress(NULL, "alcLoopbackOpenDeviceSOFT");
	auto dibujar = (LPALCRENDERSAMPLESSOFT) alcGetProcAddress(NULL, "alcRenderSamplesSOFT");
	ALCdevice *aparato = abrir ? abrir(NULL) : NULL;
	const ALCint como[] = { ALC_FORMAT_CHANNELS_SOFT, ALC_STEREO_SOFT, ALC_FORMAT_TYPE_SOFT, ALC_FLOAT_SOFT, ALC_FREQUENCY, RITMO, 0 };
	if( !aparato || !alcMakeContextCurrent(alcCreateContext(aparato, como)) )
		return 1;
	for( int k = 1; k < argc; k++ )
	{
		int canales;
		float paneo;
		if( sscanf(argv[k], "%d:%f", &canales, &paneo) != 2 )
			return 1;
		std::vector<short> tono(RITMO * canales);
		for( size_t i = 0; i < tono.size(); i++ )
			tono[i] = 10000 * sin(2 * M_PI * 441 * (i/canales) / RITMO);
		ALuint datos, fuente;
		alGenBuffers(1, &datos);
		alBufferData(datos, canales == 1 ? AL_FORMAT_MONO16 : AL_FORMAT_STEREO16, tono.data(), tono.size() * sizeof(short), RITMO);
		alGenSources(1, &fuente);
		alSourcei(fuente, AL_BUFFER, datos);
		alSource3f(fuente, AL_POSITION, 20 * paneo, 0, -1);
		alSourcePlay(fuente);
		std::vector<float> salida(2 * LARGO);
		dibujar(aparato, salida.data(), LARGO);
		double fuerza[2] = {};
		for( int i = LARGO; i < 2 * LARGO; i++ )		// la segunda mitad: al principio sube de a poco
			fuerza[i & 1] += salida[i] * salida[i];
		const double entero = 10000 / 32768.0 / sqrt(2);
		printf("%.4f %.4f\n", sqrt(fuerza[0] / (LARGO/2)) / entero, sqrt(fuerza[1] / (LARGO/2)) / entero);
		alDeleteSources(1, &fuente);
		alDeleteBuffers(1, &datos);
	}
	return 0;
}
