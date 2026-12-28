// Una luz sin forma: el corazón de una bola de fuego, el fogonazo de un rayo, la brasa que se suelta. Un cartel de cara a la cámara, o acostado en el suelo si
// INSTANCE_CUSTOM.w = 1. COLOR: el color y, en alfa, cuánto. INSTANCE_CUSTOM: x qué tan junto al medio (1 blando, 6 un punto); y cuánto de aro (0 un disco, 1 un
// anillo fino); z cuánto tiembla. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

varying flat vec4 suyo;
varying flat vec4 tinte;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = vec4(COLOR.rgb * COLOR.rgb, COLOR.a);
	if (suyo.w < 0.5) {
		VERTEX = vec3(VERTEX.x * length(MODEL_MATRIX[0].xyz), VERTEX.y * length(MODEL_MATRIX[1].xyz), 0.0);
		MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	}
}

void fragment() {
	float r = length(UV - 0.5) * 2.0;
	float disco = pow(clamp(1.0 - r, 0.0, 1.0), max(suyo.x, 0.3));
	float aro = smoothstep(0.16, 0.0, abs(r - 0.82)) + 0.25 * smoothstep(0.82, 0.3, 0.82 - r) * step(r, 0.82);
	float k = mix(disco, aro, suyo.y) * tinte.a * (1.0 + suyo.z * (sin(TIME * 31.0) * 0.12 + sin(TIME * 53.0 + 1.7) * 0.10));
	ALBEDO = (tinte.rgb + vec3(0.6) * pow(disco, 4.0) * (1.0 - suyo.y)) * k;
	ALPHA = clamp(k, 0.0, 1.0);
}
