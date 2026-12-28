// Ver criatura.gdshaderinc. 7k-moderno. GPL-3.0-or-later.
shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

#define FILTRO filter_linear_mipmap_anisotropic
#include "criatura.gdshaderinc"
