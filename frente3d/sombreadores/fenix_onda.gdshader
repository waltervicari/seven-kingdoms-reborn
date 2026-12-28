// La onda con que mira el Fénix: un hilo de oro pegado al relieve, con barbas de pluma que le quedan atrás. La malla es una banda (x, por dónde va de la vuelta; z, de adentro afuera), y acá se
// la pone en su lugar. INSTANCE_CUSTOM: x el radio; y 1 cuando ya llegó; z de redonda (0) a cuadrada (1), que es lo que de verdad ve; w el azar. COLOR: el tinte y cuánto se ve.
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "mundo.gdshaderinc"
#include "ruido_fuego.gdshaderinc"

const float ATRAS = 1.05;            // hasta dónde llegan las barbas, y cuánto sobra adelante, en casilleros
const float ADELANTE = 0.14;
uniform float agua = -0.18;
varying float vuelta;
varying float d;                     // a cuánto del hilo, hacia adentro
varying flat vec4 suyo;
varying flat vec4 tinte;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = COLOR;
	vuelta = VERTEX.x;
	float a = VERTEX.x * TAU, e = mix(2.0, 9.0, suyo.z);
	vec2 va = vec2(cos(a), sin(a));
	float r = suyo.x / pow(pow(abs(va.x), e) + pow(abs(va.y), e), 1.0 / e);
	// las filas, más juntas cerca del hilo
	float z = VERTEX.z;
	d = mix(min(ATRAS, suyo.x), -ADELANTE, sqrt(z));
	vec2 p = MODEL_MATRIX[3].xz + va * (r - d);
	VERTEX = vec3(p.x, max(textureLod(mapa_alturas, uv_mundo(p), 0.0).x, agua) + 0.07, p.y);
	MODELVIEW_MATRIX = VIEW_MATRIX;
}

void fragment() {
	float hilo = exp(-pow(d / 0.022, 2.0)) + 0.26 * exp(-pow(d / 0.095, 2.0));
	float brillo = ruido(vec2(vuelta * 90.0 + suyo.w, TIME * 0.9)) * 0.6 + ruido(vec2(vuelta * 260.0, TIME * 2.3 + suyo.w)) * 0.4;
	float atras = max(d, 0.0);
	float x = vuelta * 420.0 + atras * 5.0;                      // hebras sueltas, echadas para atrás y todas distintas
	float hebra = ruido(vec2(x, atras * 1.3 - TIME * 0.5 + suyo.w)) * 0.55 + ruido(vec2(x * 0.37 + 9.0, atras * 0.7 + suyo.w)) * 0.45;
	float barba = smoothstep(0.52, 0.80, hebra) * smoothstep(ATRAS * (0.45 + 0.55 * hebra) * mix(1.0, 0.5, suyo.y), 0.0, atras) * step(0.0, d);
	// al llegar deja de ser un hilo: se abre en trazos que titilan, para que no parezca una línea dibujada encima
	float trazo = smoothstep(0.34, 0.66, ruido(vec2(vuelta * 150.0 + suyo.w, TIME * 0.35)));
	float grueso = ruido(vec2(vuelta * 34.0 + suyo.w * 3.0, TIME * 0.5));                  // más y menos marcada a lo largo, como un trazo de pincel
	float k = (hilo * (0.45 + 0.80 * brillo) * mix(0.30 + 0.75 * grueso, 0.10 + 0.95 * trazo, suyo.y) + barba * mix(0.34, 0.42, suyo.y)) * tinte.a;
	k *= smoothstep(-ADELANTE, -ADELANTE * 0.6, d);
	vec3 c = mix(tinte.rgb * tinte.rgb, vec3(1.0, 0.58, 0.12), hilo * 0.6);
	ALBEDO = c * k * 1.15;
	ALPHA = clamp(k * 0.40, 0.0, 1.0);
	PREMUL_ALPHA_FACTOR = 1.0;
}
