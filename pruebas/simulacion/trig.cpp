// El seno y el coseno de las reglas (juego/include/RuleTrig.h) contra los de la biblioteca del sistema: todas las cuentas del clima, el fuego y los tornados, con todos
// los valores que pueden tener. El último dígito cambia en alguno de cada mil ángulos; el entero que queda en la regla, en ninguno. Se compila con las opciones del
// juego (./sk probar simulacion). GPL-3.0-or-later.
#include "../../juego/include/RuleTrig.h"
#include <math.h>
#include <stdio.h>
#define PI 3.14159265359				// OWEATHER.cpp
#define PI_TORNADO 3.141592654			// OTORNADO.cpp
#define DAMAGE_POINT_RADIUS 32

static int distintos, vistos;
#define VER(CUENTA_DE_LA_BIBLIOTECA, CUENTA_DE_LAS_REGLAS)		\
	{ int a = CUENTA_DE_LA_BIBLIOTECA, b = CUENTA_DE_LAS_REGLAS; vistos++; distintos += a != b; }

int main()
{
	for( short latitude = -90; latitude <= 90; latitude++ )				// Weather::init_date
	{
		double angle = latitude * PI / 180.0;
		VER((short)( 17.0 * sin(angle)), (short)( 17.0 * rule_sin(angle)))
	}
	for( short avg_temp = -5; avg_temp <= 35; avg_temp++ )				// Weather::base_temp
		for( short temp_amp = -17; temp_amp <= 17; temp_amp++ )
			for( short season_phase = 0; season_phase < 365; season_phase++ )
				VER((short)(avg_temp + temp_amp * sin(season_phase / 365.0 * 2 * PI)),
					(short)(avg_temp + temp_amp * rule_sin(season_phase / 365.0 * 2 * PI)))
	for( short dir = 0; dir <= 360; dir++ )
	{
		double rad = dir * PI / 180.0;
		for( char SPREAD_RATE = 0; SPREAD_RATE <= 10; SPREAD_RATE++ )	// World::spread_fire, con las reglas de fábrica y las otras (OCONFIG.cpp)
		for( char WIND_SPREADFIRE = 0; WIND_SPREADFIRE <= 10; WIND_SPREADFIRE++ )
		for( short speed = 0; speed <= 100; speed++ )
		{
			VER(int(speed * cos(rad) / 100.0 * SPREAD_RATE * WIND_SPREADFIRE), int(speed * rule_cos(rad) / 100.0 * SPREAD_RATE * WIND_SPREADFIRE))
			VER(int(speed * sin(rad) / 100.0 * SPREAD_RATE * WIND_SPREADFIRE), int(speed * rule_sin(rad) / 100.0 * SPREAD_RATE * WIND_SPREADFIRE))
		}
		for( int azar = 0; azar < 31; azar++ )							// Tornado::process_move
			for( int speed = 1; speed <= 10; speed++ )
			{
				double windDir = rad + (azar-15)*PI_TORNADO/180.0;
				VER(short(speed * sin(windDir)), short(speed * rule_sin(windDir)))
				VER(short(speed * cos(windDir)), short(speed * rule_cos(windDir)))
			}
	}
	for( int azar = 0; azar < 32; azar++ )								// Tornado::pre_process
	{
		double angle = azar / 16.0 * PI_TORNADO;
		VER(short(DAMAGE_POINT_RADIUS * sin(angle)), short(DAMAGE_POINT_RADIUS * rule_sin(angle)))
		VER(short(DAMAGE_POINT_RADIUS * cos(angle)), short(DAMAGE_POINT_RADIUS * rule_cos(angle)))
	}
	printf("%d de %d cuentas distintas\n", distintos, vistos);
	return distintos != 0;
}
