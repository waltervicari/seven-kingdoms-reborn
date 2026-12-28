// La magia del genio (poder_genio.gd): chispas que dejan su raya, y resplandores. La base de cada una dice para dónde va y cuánto mide: X, el largo y la dirección; Y, el
// ancho. COLOR: el suyo, y en alfa cuánta fuerza. INSTANCE_CUSTOM: x 0 una chispa, 1 un resplandor; y el azar. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D fondo : hint_depth_texture, repeat_disable, filter_nearest;
varying flat vec4 suyo;
varying flat vec4 tinte;
varying flat float ancho;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = vec4(COLOR.rgb * COLOR.rgb, COLOR.a);
	vec3 o = MODEL_MATRIX[3].xyz, x = MODEL_MATRIX[0].xyz, v = normalize(CAMERA_POSITION_WORLD - o);
	ancho = length(MODEL_MATRIX[1].xyz);
	vec3 y = cross(v, x);
	float largo = length(y);
	if (suyo.x > 0.5) {
		x = INV_VIEW_MATRIX[0].xyz * ancho;
		y = INV_VIEW_MATRIX[1].xyz * ancho;
	} else {
		vec3 d = largo > 1e-4 ? cross(y / largo, v) : INV_VIEW_MATRIX[0].xyz;
		y = largo > 1e-4 ? y / largo * ancho : INV_VIEW_MATRIX[1].xyz * ancho;
		x = d * max(largo, ancho);
	}
	VERTEX = (inverse(MODEL_MATRIX) * vec4(o + x * VERTEX.x + y * VERTEX.y, 1.0)).xyz;
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	vec3 c;
	if (suyo.x < 0.5) {              // la cabeza adelante, y se afina para atrás
		float a = UV.x, w = 0.07 + 0.36 * a;
		float k = exp(-p.y * p.y / (w * w) * 3.2) * a * a * smoothstep(1.0, 0.62, a) * 1.5;
		c = tinte.rgb * k * 2.8 + mix(tinte.rgb, vec3(1.0), 0.7) * k * k * k * k * 1.6;
	} else {
		float r = length(p), q = max(1.0 - r, 0.0);
		vec4 z = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(fondo, SCREEN_UV).r, 1.0);
		q *= clamp((-z.z / z.w + VERTEX.z) / (ancho * 0.35) + 0.15, 0.0, 1.0);
		c = tinte.rgb * (q * q * q * 0.9) + mix(tinte.rgb, vec3(1.0), 0.6) * pow(q, 11.0) * 1.8;
	}
	ALBEDO = c * tinte.a;
}
