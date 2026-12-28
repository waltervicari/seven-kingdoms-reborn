// Kukulcán, de cerca: ver kukulcan.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, alpha_to_coverage;

#define FILTRO filter_linear_mipmap_anisotropic
#define CORTE 0.45
#define LEJOS
#define LEER(cual) texture(cual, UV, -0.4)
#include "kukulcan.gdshaderinc"
