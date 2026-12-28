// Una bocanada del humo del genio (poder_genio.gd): un cartel de cara a la cámara con 16 cuadros de una nube de volumen (genio_humo.webp). Trae cuánta luz le llega de
// arriba, de la izquierda y de adelante, así que el sol, y las luces de su poder, la alumbran del lado que corresponde. COLOR: el suyo, y en alfa cuánto tapa.
// INSTANCE_CUSTOM: x cuánto giró, y por qué cuadro va (0 a 15), z cuánto se la estira a lo alto, w cuánto brilla por dentro. Con z
// negativo, es del colchón: no pasa nunca por encima de lo que está más alto que ella. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, specular_disabled;

#include "ruido_fuego.gdshaderinc"
#include "cerca_de_la_camara.gdshaderinc"

uniform sampler2D humo : filter_linear_mipmap, repeat_disable;
uniform sampler2D fondo : hint_depth_texture, repeat_disable, filter_nearest;
varying flat vec4 suyo;
varying flat vec4 tinte;
varying flat vec3 arriba;
varying flat float talla;
varying flat float alto;
varying vec3 llega;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = vec4(COLOR.rgb * COLOR.rgb, COLOR.a);
	float c = cos(suyo.x), s = sin(suyo.x);
	talla = length(MODEL_MATRIX[0].xyz);
	vec2 q = mat2(vec2(c, s), vec2(-s, c)) * VERTEX.xy;
	VERTEX = vec3(q.x, q.y * abs(suyo.z), 0.0) * talla;
	NORMAL = vec3(0.0, 0.0, 1.0);
	alto = MODEL_MATRIX[3].y;
	arriba = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	MODELVIEW_NORMAL_MATRIX = mat3(1.0);
}

vec4 cuadro(float n, vec2 uv) {
	n = clamp(n, 0.0, 15.0);
	return texture(humo, (vec2(mod(n, 4.0), floor(n / 4.0)) + clamp(uv, 0.004, 0.996)) * 0.25);
}

void fragment() {
	float n = floor(suyo.y);
	vec4 h = mix(cuadro(n, UV), cuadro(n + 1.0, UV), fract(suyo.y));
	if (h.a * tinte.a < 0.012) {      // las esquinas vacías del cartel: ni se alumbran
		discard;
	}
	vec4 p = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(fondo, SCREEN_UV).r, 1.0);
	float cerca = clamp((-p.z / p.w + VERTEX.z) / (talla * 0.30), 0.0, 1.0);      // no se corta contra el cuerpo ni contra el suelo
	if (suyo.z < 0.0) {
		cerca *= smoothstep(0.10, -0.06, (INV_VIEW_MATRIX * vec4(p.xyz / p.w, 1.0)).y - alto);
	}
	// más fino que el dibujo: jirones que le comen el borde y le dan bulto al medio
	vec2 g = UV * 5.0 + suyo.x * 3.7;
	float j = ruido(g + vec2(0.0, suyo.y * 0.10)) * 0.55 + ruido(g * 2.3 + 4.0) * 0.30 + ruido(g * 5.1 + 9.0) * 0.15;
	h.a *= smoothstep(0.02, 0.42, h.a - 0.62 * (j - 0.28));
	h.rgb = clamp(h.rgb * (0.62 + 0.80 * j), 0.0, 1.0);
	llega = h.rgb * h.rgb * (1.6 - 0.6 * h.rgb);
	NORMAL = normalize(arriba + vec3(0.0, 0.0, 0.5));
	ALBEDO = tinte.rgb * mix(vec3(0.62, 0.66, 0.78), vec3(1.0), smoothstep(0.2, 0.9, llega.r));
	EMISSION = tinte.rgb * suyo.w * (0.25 + 1.5 * (1.0 - h.b) * h.a);
	AO = 0.25 + 0.75 * h.r;
	ALPHA = h.a * tinte.a * cerca * cerca * (3.0 - 2.0 * cerca) * se_aclara(length(VERTEX));
}

void light() {
	float c = cos(suyo.x), s = sin(suyo.x);
	vec3 l = LIGHT;
	l.xy = vec2(c * l.x + s * l.y, -s * l.x + c * l.y);        // la luz, en los ejes del dibujo
	float de_lado = l.x < 0.0 ? llega.g : clamp(1.7 * llega.b - llega.g, 0.05, 1.0);
	float de_alto = l.y > 0.0 ? llega.r : clamp(1.7 * llega.b - llega.r, 0.05, 1.0);
	float de_frente = l.z > 0.0 ? llega.b : 0.35 * llega.b;
	vec3 a = abs(l);
	DIFFUSE_LIGHT += (a.x * de_lado + a.y * de_alto + a.z * de_frente) / (a.x + a.y + a.z) * 0.92 * ATTENUATION * LIGHT_COLOR / PI;
}
