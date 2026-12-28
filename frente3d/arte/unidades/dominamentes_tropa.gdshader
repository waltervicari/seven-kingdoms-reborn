// El Dominamentes, de cerca: ver dominamentes.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, alpha_to_coverage;

#define FILTRO filter_linear_mipmap_anisotropic
#define BORDE_FINO
#include "dominamentes.gdshaderinc"
