// Una bocanada del humo de un incendio: nace oscura encima de la llama, sube con el viento, se abre y se deshace. Todo lo hace la placa, con el reloj; guiones/quemado3d.gd dice de
// dónde sale. INSTANCE_CUSTOM: x por dónde va al empezar; y el azar. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, skip_vertex_transform;

global uniform vec4 viento;
uniform sampler2D copos : filter_linear_mipmap, repeat_disable;
varying flat vec4 tono;

void vertex() {
	float azar = INSTANCE_CUSTOM.y, t = fract(TIME * 0.19 + INSTANCE_CUSTOM.x), talla = length(MODEL_MATRIX[0].xyz);
	float a = azar * TAU + t * 1.3 * (azar - 0.5);
	vec3 w = MODEL_MATRIX[3].xyz + vec3(0.0, talla * 0.75 + 2.3 * t, 0.0) + vec3(viento.x, 0.0, viento.y) * viento.z * (0.25 * t + 1.05 * t * t);
	w.xz += vec2(cos(a * 3.0), sin(a * 3.0)) * 0.16 * (0.3 + t);
	vec2 q = VERTEX.xy * mix(0.34, 1.35, sqrt(t)) * (0.8 + 0.4 * azar);
	VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz + vec3(q.x * cos(a) - q.y * sin(a), q.x * sin(a) + q.y * cos(a), 0.0);
	POSITION = PROJECTION_MATRIX * vec4(VERTEX, 1.0);
	tono = vec4(mix(vec3(0.050, 0.043, 0.038), vec3(0.150, 0.143, 0.138), t), 0.78 * smoothstep(0.0, 0.10, t) * pow(1.0 - t, 1.15));
}

void fragment() {
	vec4 h = texture(copos, UV);
	ALBEDO = tono.rgb * (0.55 + 0.9 * h.r);
	ALPHA = h.a * tono.a;
}
