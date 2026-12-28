// La luz que le cae de arriba a uNkulunkulu, y la que baja sobre el general al que bendice (poder_unkulunkulu.gd): un cono de un casillero que el sombreador afina arriba, con
// los bordes que se pierden y haces que corren despacio. COLOR: el suyo, y cuánta fuerza. INSTANCE_CUSTOM.x: el reloj de la partida; y, el azar. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "ruido_fuego.gdshaderinc"

varying flat vec4 suyo;
varying flat vec4 tinte;
varying vec3 afuera;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = vec4(COLOR.rgb * COLOR.rgb, COLOR.a);
	float r = mix(1.0, 0.24, pow(UV.y, 0.8));
	afuera = normalize((MODELVIEW_MATRIX * vec4(VERTEX.x, 0.18, VERTEX.z, 0.0)).xyz);
	VERTEX.xz *= r;
}

void fragment() {
	float canto = abs(dot(afuera, VIEW));
	float suave = pow(canto, 2.4);                             // en el borde del cono no queda nada: no se le ve la orilla
	float a = UV.x * 6.28318, t = suyo.x;
	vec2 q = vec2(cos(a), sin(a)) * 1.6 + suyo.y * 7.0;
	float haz = ruido(q * 2.2 + t * 0.10) * 0.6 + ruido(q * 5.0 - t * 0.16) * 0.4;
	float bruma = ruido(vec2(UV.x * 12.0 + t * 0.05, UV.y * 3.0 + t * 0.22)) * 0.5 + 0.5;
	float alto = smoothstep(0.05, 0.55, UV.y) * smoothstep(1.0, 0.62, UV.y);
	float k = suave * alto * (0.18 + 1.45 * haz * haz) * bruma * tinte.a;
	ALBEDO = tinte.rgb * k * 0.70;
	ALPHA = clamp(k * 0.26, 0.0, 0.5);                         // tapa un poco: sobre la nieve, lo que sólo suma no se ve
	PREMUL_ALPHA_FACTOR = 1.0;
}
