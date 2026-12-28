// Los monstruos de cuerpo entero, de cerca: ver bruto.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

#define FILTRO filter_linear_mipmap_anisotropic
#define NITIDEZ -0.5
#include "bruto.gdshaderinc"
