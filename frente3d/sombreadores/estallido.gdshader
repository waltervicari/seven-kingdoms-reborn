// Una bocanada de un estallido: fuego que se abre y se vuelve humo, o sólo tierra levantada. Un cartel de cara a la cámara; se ponen varios juntos.
// COLOR: el del humo. INSTANCE_CUSTOM: x cuánto hace, de 0 a 1; y el azar; z cuánto fuego (0, polvo; 1, el de una bala). GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled;

uniform sampler2D humo : source_color, filter_linear_mipmap, repeat_disable;
varying flat vec3 suyo;
varying flat vec3 tinte;

void vertex() {
	suyo = INSTANCE_CUSTOM.xyz;
	tinte = COLOR.rgb * COLOR.rgb;
	float g = suyo.y * 6.28 + suyo.x * (suyo.y - 0.5) * 1.8, t = length(MODEL_MATRIX[0].xyz);
	VERTEX = vec3(mat2(vec2(cos(g), sin(g)), vec2(-sin(g), cos(g))) * VERTEX.xy * t, 0.0);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

void fragment() {
	vec4 h = texture(humo, UV);
	float hace = suyo.x, medio = 1.0 - smoothstep(0.0, 0.5, length(UV - 0.5));
	float arde = suyo.z * smoothstep(0.42, 0.04, hace);
	float calor = clamp(h.a * 0.9 + medio * 1.1 - hace * 3.0 * (1.3 - 0.5 * suyo.z), 0.0, 1.5) * arde;
	float tapa = clamp(h.a * 1.45, 0.0, 1.0) * smoothstep(0.0, 0.05, hace + 0.02) * smoothstep(1.0, 0.22, hace) * mix(0.62, 0.80, suyo.z);
	vec3 c = tinte * (0.45 + 0.75 * h.r) * mix(1.0, 0.55 + 0.6 * hace, suyo.z);
	vec3 fuego = mix(vec3(0.50, 0.010, 0.0006), vec3(1.0, 0.12, 0.006), smoothstep(0.10, 0.45, calor));
	fuego = mix(fuego, vec3(1.0, 0.56, 0.10) * 1.3, smoothstep(0.45, 1.0, calor));
	float f = smoothstep(0.04, 0.34, calor) * smoothstep(0.0, 0.25, medio);
	ALBEDO = mix(c * tapa, fuego * 1.5, f);
	ALPHA = max(tapa * (1.0 - f), f * 0.9);
	PREMUL_ALPHA_FACTOR = 1.0;
}
