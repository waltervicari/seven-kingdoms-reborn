// El agua de la calidad máxima: la de siempre, y además devuelve lo que hay en la orilla (agua.gdshaderinc). Es otro sombreador, y no una opción del mismo,
// porque leer la pantalla y la profundidad obliga a la placa a copiarlas, se usen o no. GPL-3.0-or-later
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back;
#define REFLEJOS
#include "agua.gdshaderinc"
