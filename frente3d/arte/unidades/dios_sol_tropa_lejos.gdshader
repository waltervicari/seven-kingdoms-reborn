// Los dioses con textura propia, a la cámara de juego y de lejos: ver dios_sol.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

#define FILTRO filter_linear_mipmap
#include "dios_sol.gdshaderinc"
