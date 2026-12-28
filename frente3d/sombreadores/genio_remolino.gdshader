// El remolino del genio, que es también su cola de humo (poder_genio.gd): capas una adentro de otra, de hebras de arena que giran, y entre ellas hilos de luz de colores.
// Hueco y claro abajo, para que se vea a la gente. UV: x alrededor, y de abajo (0) arriba (1). COLOR del vértice: qué capa. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, specular_disabled;

#include "ruido_fuego.gdshaderinc"
#include "cerca_de_la_camara.gdshaderinc"

uniform float hace = 0.0;
uniform float cuanto = 1.0;                   // de 0 a 1: cómo nace y cómo se deshace
uniform vec3 arena : source_color = vec3(0.60, 0.47, 0.30);
uniform vec3 noche : source_color = vec3(0.17, 0.20, 0.17);
uniform sampler2D fondo : hint_depth_texture, repeat_disable, filter_nearest;
varying float capa;

float vuelta(vec2 p, float n) {               // el ruido, que cierra alrededor
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = mod(i.x, n), b = mod(i.x + 1.0, n);
	return mix(textureLod(azar_fuego, (vec2(a, i.y + f.y) + 0.5) / 256.0, 0.0).r, textureLod(azar_fuego, (vec2(b, i.y + f.y) + 0.5) / 256.0, 0.0).r, f.x);
}

void vertex() {
	capa = COLOR.r;
	float y = UV.y;
	VERTEX.xz += vec2(sin(hace * 3.1 + y * 4.2), cos(hace * 2.6 + y * 3.7)) * 0.20 * y * (1.15 - 0.5 * y);      // se bambolea, clavado abajo
}

void fragment() {
	float y = UV.y, t = hace * (1.15 - 0.30 * capa) + capa * 3.7, n = 9.0;
	float u = UV.x + y * 0.75 + t * 0.62;
	vec2 p = vec2(u * n, y * 4.2 - t * 1.3);
	float a = vuelta(p, n);
	vec2 q = vec2(u * n * 2.0 + a * 1.3, y * 13.0 - t * 2.2 + a * 1.8);
	float b = vuelta(q, n * 2.0), c = vuelta(vec2(q.x * 2.0, q.y * 2.6), n * 4.0), d = vuelta(vec2(u * n + 3.0, y * 30.0 - t * 1.2 + b), n);
	float hebra = a * 0.40 + b * 0.27 + c * 0.13 + d * 0.20;
	vec3 nor = FRONT_FACING ? NORMAL : -NORMAL;
	float canto = abs(dot(normalize(NORMAL), VIEW));
	float tapa = smoothstep(0.33 + 0.06 * capa, 0.55, hebra) * smoothstep(0.03, 0.55, canto);
	tapa *= smoothstep(0.0, 0.05, y) * smoothstep(1.0, 0.70, y + 0.25 * (a - 0.5)) * mix(0.70, 1.0, smoothstep(0.05, 0.55, y));
	tapa *= smoothstep(1.0 - cuanto - 0.25, 1.0 - cuanto + 0.10, hebra) * smoothstep(0.0, 0.15, cuanto);
	vec4 z = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(fondo, SCREEN_UV).r, 1.0);
	tapa *= clamp((-z.z / z.w + VERTEX.z) / 0.35, 0.0, 1.0);
	// los hilos de luz: donde el ruido cruza por la mitad, y de a ratos
	float hilo = smoothstep(0.075, 0.0, abs(b - 0.5)) * smoothstep(0.52, 0.80, d) * smoothstep(0.04, 0.4, canto);
	vec3 de = mix(mix(vec3(0.20, 1.0, 0.45), vec3(0.72, 0.25, 1.0), smoothstep(0.62, 0.85, a)), vec3(1.0, 0.62, 0.18), smoothstep(0.62, 0.85, vuelta(vec2(u * n, y * 3.0 + 7.0), n)));
	NORMAL = normalize(nor + vec3(b - 0.5, c - 0.5, 0.3) * 0.9);
	ALBEDO = mix(noche, arena, clamp(hebra * 1.7 - 0.35 - 0.35 * capa, 0.0, 1.0)) * (0.55 + 0.9 * hebra);
	EMISSION = de * hilo * 1.1 + noche * 0.10;
	ALPHA = clamp(tapa * 0.95 + hilo * 0.5 * cuanto * smoothstep(0.02, 0.2, y) * smoothstep(1.0, 0.8, y), 0.0, 1.0) * se_aclara(length(VERTEX));
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	DIFFUSE_LIGHT += pow(clamp(nl * 0.5 + 0.55, 0.0, 1.0), 1.4) * ATTENUATION * LIGHT_COLOR / PI;
}
