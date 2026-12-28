// Los dioses con textura propia, de cerca: ver dios_sol.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

#define FILTRO filter_linear_mipmap_anisotropic
#include "dios_sol.gdshaderinc"
