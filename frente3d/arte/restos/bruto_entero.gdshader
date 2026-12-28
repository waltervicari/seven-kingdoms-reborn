// Lo caído, mientras está entero: ver pudrir.gdshaderinc. 7k-moderno. GPL-3.0-or-later.
shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;

#define PUDRE
#define ENTERO
#define FILTRO filter_linear_mipmap
#define NITIDEZ -0.5
#include "../unidades/bruto.gdshaderinc"
