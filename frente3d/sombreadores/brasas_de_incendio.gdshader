// Una brasa que se suelta de una llama del suelo, sube a los tumbos y se apaga. Todo lo hace la placa, con el reloj: guiones/quemado3d.gd sólo dice de dónde salen.
// INSTANCE_CUSTOM: x por dónde va al empezar; y el azar. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, skip_vertex_transform;

global uniform vec4 viento;
varying flat vec3 color;

void vertex() {
	float azar = INSTANCE_CUSTOM.y, t = fract(TIME * (0.30 + 0.25 * azar) + INSTANCE_CUSTOM.x), talla = length(MODEL_MATRIX[0].xyz);
	float a = azar * 40.0 + floor(TIME * (0.30 + 0.25 * azar) + INSTANCE_CUSTOM.x) * 2.4;
	vec3 w = MODEL_MATRIX[3].xyz + vec3(cos(a), 0.0, sin(a)) * talla * (0.10 + 0.22 * fract(a)) * (0.6 + t);
	w += vec3(sin(t * 9.0 + a), 0.0, cos(t * 7.0 + a)) * 0.07 * t + vec3(viento.x, 0.0, viento.y) * viento.z * t * t * 0.45;
	w.y += 0.10 + talla * (0.25 + 1.35 * t);
	vec4 v = VIEW_MATRIX * vec4(w, 1.0);
	float pixel = 2.0 * -v.z / (PROJECTION_MATRIX[1][1] * -VIEWPORT_SIZE.y), prende = smoothstep(0.0, 0.10, t) * smoothstep(1.0, 0.55, t);
	float mide = max(0.021 * (0.6 + 0.8 * fract(azar * 9.0)), abs(pixel) * 1.5) * step(0.01, prende);      // nunca menos de píxel y medio: si no, titilan
	VERTEX = v.xyz + vec3(VERTEX.xy * mide, 0.0);
	POSITION = PROJECTION_MATRIX * vec4(VERTEX, 1.0);
	color = mix(vec3(0.75, 0.06, 0.0), vec3(1.9, 0.70, 0.07), smoothstep(0.8, 0.1, t)) * prende;
}

void fragment() {
	float k = smoothstep(1.0, 0.3, length(UV - 0.5) * 2.0);
	ALBEDO = color * k;
	ALPHA = 0.0;
	PREMUL_ALPHA_FACTOR = 1.0;
}
