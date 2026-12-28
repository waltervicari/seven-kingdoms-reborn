// 7k-moderno. GPL-3.0-or-later.
shader_type spatial;
render_mode cull_disabled, alpha_to_coverage;

#define FILTRO filter_linear_mipmap
#define NITIDEZ -0.6
#define CONTRASTE 0.8
#include "persona_pelo.gdshaderinc"
