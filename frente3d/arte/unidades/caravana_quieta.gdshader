// El camello echado del mercado (arte/edificios/camello_echado.py): la caravana, sin esqueleto. Ver caravana.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_disabled, alpha_to_coverage;

#define QUIETA
#define FILTRO filter_linear_mipmap_anisotropic
#define NITIDEZ -0.4
#include "caravana.gdshaderinc"
