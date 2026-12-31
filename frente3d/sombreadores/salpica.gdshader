// Donde pega cada gota: un aro que se abre y se borra, y un golpe blanco en el medio. Cada uno cae en un lugar al azar, clavado al suelo mientras dura, y después en otro.
// Sobre el agua, el aro es más grande. Los reparte la placa alrededor de lo que se mira: ver guiones/lluvia3d.gd. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, skip_vertex_transform;
#include "mundo.gdshaderinc"

uniform vec2 medio;
uniform vec2 caja;
uniform float hora;                // en vidas de un golpe
uniform float blanco = 0.0;        // como en gotas.gdshader; en el agua, no
uniform float cuantas;
uniform float agua = -0.35;

varying float opaca;
varying float edad;
varying float en_nieve;
varying float aros;              // en el agua se ve abrirse el aro; en el suelo, sobre todo el golpe

vec2 azar(vec2 s) { return fract(sin(vec2(dot(s, vec2(127.1, 311.7)), dot(s, vec2(269.5, 183.3)))) * 43758.5453); }

void vertex() {
	vec4 z = INSTANCE_CUSTOM;
	float va = hora * mix(0.8, 1.25, z.w) + z.z;
	edad = fract(va);
	vec2 q = fract(azar(z.xy + mod(floor(va), 61.0) * 0.137) - medio / caja) - 0.5;      // en el mundo está siempre en el mismo lugar, se mire de donde se mire
	vec2 p = medio + q * caja;
	float suelo = textureLod(mapa_alturas, uv_mundo(p), 0.0).x;
	bool en_agua = suelo < agua;
	en_nieve = en_agua ? 0.0 : max(blanco, smoothstep(0.5, 0.9, nieve));
	aros = en_agua ? 0.40 : 0.30 + 0.35 * en_nieve;
	float pixel = -(VIEW_MATRIX * vec4(p.x, 0.0, p.y, 1.0)).z / PROJECTION_MATRIX[1][1] / 540.0;
	float radio = mix(0.020, en_agua ? 0.12 : 0.060 + 0.040 * en_nieve, sqrt(edad)) * mix(0.7, 1.2, z.w) + pixel;
	vec3 w = vec3(p.x, max(suelo, agua) + 0.025, p.y) + vec3(VERTEX.x, 0.0, VERTEX.y) * radio;
	VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz;
	NORMAL = vec3(0.0, 0.0, 1.0);
	opaca = clamp(cuantas - float(INSTANCE_ID), 0.0, 1.0) * smoothstep(0.50, 0.42, max(abs(q.x), abs(q.y))) * smoothstep(0.14, 0.05, pixel) * (afuera(p) > 0.0 ? 0.0 : 1.0);
	POSITION = opaca > 0.0 ? PROJECTION_MATRIX * vec4(VERTEX, 1.0) : vec4(0.0, 0.0, -2.0, 1.0);
}

void fragment() {
	float d = length(UV - 0.5) * 2.0;
	float aro = smoothstep(0.55, 0.86, d) * smoothstep(1.0, 0.88, d) * (1.0 - edad);
	float golpe = smoothstep(0.70, 0.0, d) * smoothstep(0.35, 0.0, edad);
	ALBEDO = mix(vec3(0.78, 0.83, 0.88), vec3(0.12, 0.16, 0.22), en_nieve);
	ALPHA = opaca * max(aro * aros, golpe * 0.95);
}
