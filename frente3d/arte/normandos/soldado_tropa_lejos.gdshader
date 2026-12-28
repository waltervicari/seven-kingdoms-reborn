// La tropa a la cámara de juego: igual que soldado_tropa.gdshader, con texturas de filtro simple, que cuesta menos, y un
// poco más nítidas de lo que tocaría: el león mide 25 píxeles. 7k-moderno. GPL-3.0-or-later.
shader_type spatial;
render_mode cull_disabled;

#define FILTRO filter_linear_mipmap
#define NITIDEZ -0.6
#include "soldado_tropa.gdshaderinc"
