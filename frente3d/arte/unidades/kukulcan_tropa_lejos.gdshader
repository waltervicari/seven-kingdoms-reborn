// Kukulcán, a la cámara de juego y de lejos: ver kukulcan.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, alpha_to_coverage;

#define FILTRO filter_linear_mipmap
#define CORTE 0.36      // de lejos el recorte se afina: se pide menos
// las plumas van juntas en la textura: más chica que la octava parte, a cada una se le pega el color de la de al lado
#define LEJOS vec2 paso_ = max(abs(dFdx(UV)), abs(dFdy(UV))) * 2048.0; float cual_ = clamp(log2(max(max(paso_.x, paso_.y), 0.001)) - 0.6, 0.0, 3.0);
#define LEER(cual) textureLod(cual, UV, cual_)
#include "kukulcan.gdshaderinc"
