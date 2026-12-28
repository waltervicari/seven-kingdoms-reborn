// La gente en multitud, una orden de dibujo por etnia y aspecto: el esqueleto se lee de una textura. Lo que cambia de color es
// gente.gdshaderinc; lo demás, lo del soldado. 7k-moderno. GPL-3.0-or-later.
shader_type spatial;
render_mode cull_disabled;

#define VESTUARIO_DE_GENTE
#include "../normandos/soldado_tropa.gdshaderinc"
