// Multitud de soldados en una sola orden de dibujo: el esqueleto se lee de una textura.
// COLOR de instancia: rgb = reino, a = tono. INSTANCE_CUSTOM: x = fila, y = fila de la animación
// anterior, z = cuánto falta para terminar el cambio. 7k-moderno. GPL-3.0-or-later.
shader_type spatial;
render_mode cull_disabled;

#include "soldado_tropa.gdshaderinc"
