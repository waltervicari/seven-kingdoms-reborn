// Lo caído, mientras está entero: ver pudrir.gdshaderinc. 7k-moderno. GPL-3.0-or-later.
shader_type spatial;
render_mode cull_disabled;

#define PUDRE
#define ENTERO
#define FILTRO filter_linear_mipmap
#define NITIDEZ -0.6
#define RUIDO_YA
#define TEJIDO 1
#include "../personas/persona_ropa.gdshaderinc"
