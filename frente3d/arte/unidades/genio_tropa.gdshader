// El genio, de cerca: ver genio.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_back;

#define CERCA
#define FILTRO filter_linear_mipmap_anisotropic
#include "genio.gdshaderinc"
