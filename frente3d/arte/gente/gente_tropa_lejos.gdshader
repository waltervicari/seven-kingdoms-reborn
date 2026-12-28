// La gente a la cámara de juego: igual que gente_tropa.gdshader, con el filtro que cuesta menos. 7k-moderno. GPL-3.0-or-later.
shader_type spatial;
render_mode cull_disabled;

#define VESTUARIO_DE_GENTE
#define FILTRO filter_linear_mipmap
#define NITIDEZ -0.6
#include "../normandos/soldado_tropa.gdshaderinc"
