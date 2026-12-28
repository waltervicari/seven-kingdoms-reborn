// Lo que flota alrededor de Kukulcán y de su poder (poder_kukulcan.gd): carteles de cara a la cámara, con un dibujo de motas (arte/unidades/kukulcan_poder.py), que se
// funden con el suelo y con lo que tocan. COLOR: el suyo, y en el alfa cuánta fuerza. INSTANCE_CUSTOM: x el giro; y qué dibujo (0 a 7), o 8 si es una columna de luz con
// sus filamentos, que nace en su lugar y va por su eje Y; z su azar, y en la columna cuánto corren; w cuánto tapa: 0 suma luz, 1 es macizo. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D motas : source_color, hint_default_black, filter_linear_mipmap, repeat_disable;
uniform sampler2D fondo : hint_depth_texture, repeat_disable, filter_nearest;
varying flat vec4 suyo;
varying flat vec4 tinte;
varying flat float talla;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = vec4(COLOR.rgb * COLOR.rgb, COLOR.a);
	vec2 t = vec2(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz));
	talla = min(t.x, t.y);
	if (suyo.y > 7.5) {
		vec3 eje = MODEL_MATRIX[1].xyz / t.y;
		vec3 lado = normalize(cross(eje, INV_VIEW_MATRIX[2].xyz));
		MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(lado * t.x, 0), vec4(eje * t.y, 0), vec4(cross(lado, eje), 0), MODEL_MATRIX[3]);
		VERTEX.y += 0.5;
	} else {
		float c = cos(suyo.x), s = sin(suyo.x);
		VERTEX = vec3(mat2(vec2(c, s), vec2(-s, c)) * (VERTEX.xy * t), 0.0);
		MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	}
}

vec4 mota(float k, vec2 uv) {
	return texture(motas, (vec2(mod(k, 4.0), floor(k / 4.0)) + clamp(uv, 0.015, 0.985)) / vec2(4.0, 2.0));
}

void fragment() {
	vec4 m;
	float k;
	vec3 c = tinte.rgb;
	if (suyo.y > 7.5) {
		float sube = 1.0 - UV.y, x = UV.x;
		float u = fract(sube * 0.9 - suyo.z), v = fract(sube * 0.55 - suyo.z * 0.6 + 0.37);
		// el dibujo se repite de punta a punta, pero al borde de su cuadro no hay de dónde mezclar
		float hebra = mota(6.0, vec2(x, u)).a * smoothstep(0.0, 0.06, u) * smoothstep(1.0, 0.94, u) + 0.7 * mota(6.0, vec2(1.0 - x, v)).a * smoothstep(0.0, 0.06, v) * smoothstep(1.0, 0.94, v);
		float cuerpo = pow(max(1.0 - abs(x * 2.0 - 1.0), 0.0), 2.0);
		k = (hebra * 0.75 + cuerpo * 0.55) * smoothstep(1.0, 0.25, sube) * smoothstep(0.0, 0.08, sube);
		c = mix(c, vec3(1.0, 0.95, 0.80), clamp(hebra * cuerpo * 0.6, 0.0, 0.35));
	} else {
		m = mota(floor(suyo.y + 0.5), UV);
		k = m.a;
		c *= m.rgb;
		if (suyo.w > 0.5 && suyo.y > 2.5) {      // las plumas son de luz: el filo les quema
			c = c * (0.65 + 0.9 * m.g) + vec3(1.0, 0.72, 0.28) * (0.02 + 0.22 * smoothstep(0.95, 0.35, k) * step(0.02, k));
		}
		if (suyo.y < 0.5) {
			c = mix(c, vec3(1.0, 0.97, 0.86), smoothstep(0.45, 1.0, k));
		}
	}
	vec4 p = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(fondo, SCREEN_UV).r, 1.0);
	k *= tinte.a * clamp((-p.z / p.w + VERTEX.z) / max(talla * 0.30, 0.03), 0.0, 1.0);
	ALBEDO = c * k * mix(1.7, 1.0, suyo.w);
	ALPHA = clamp(k * suyo.w, 0.0, 1.0);
	PREMUL_ALPHA_FACTOR = 1.0;
}
