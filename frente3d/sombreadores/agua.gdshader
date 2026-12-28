// Agua: color por profundidad (leída del mapa de alturas), oleaje a tres escalas, el cielo con sus nubes reflejado, destellos
// de sol y espuma. Cuánto oleaje y cuánta espuma lo dice el mapa (zonas, cuarto canal): una charca está quieta, es parda y no
// rompe; un lago grande o el mar tiene olas y orilla blanca. Todo está en agua.gdshaderinc; ésta es la de
// siempre, y agua_reflejos.gdshader, la de la calidad máxima. GPL-3.0-or-later
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back;
#include "agua.gdshaderinc"
