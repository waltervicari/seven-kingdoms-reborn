// Una chispa que vuela: un trazo encendido adelante que se afina para atrás, siempre de cara a la cámara. La Y de la instancia es para dónde va y cuánto mide; la X, el ancho.
// COLOR: el suyo y, en alfa, cuánto. INSTANCE_CUSTOM: x 1 si no brilla (una piedrita, una astilla, una gota). GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

varying flat vec4 tinte;
varying flat float mate;

void vertex() {
	mate = INSTANCE_CUSTOM.x;
	tinte = vec4(COLOR.rgb * COLOR.rgb, COLOR.a);
	vec3 eje = MODEL_MATRIX[1].xyz, al_ojo = INV_VIEW_MATRIX[3].xyz - MODEL_MATRIX[3].xyz;
	float ancho = max(length(MODEL_MATRIX[0].xyz), length(al_ojo) * 2.6 / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y));
	vec3 lado = normalize(cross(eje, al_ojo) + vec3(1e-5)) * ancho;
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(lado, 0), vec4(eje, 0), vec4(normalize(cross(lado, eje)), 0), MODEL_MATRIX[3]);
}

void fragment() {
	float y = 1.0 - UV.y, x = abs(UV.x - 0.5) * 2.0;
	float fino = mix(0.15, 1.0, y * y) * smoothstep(1.0, 0.90, y);
	float k = exp(-pow(x / max(fino, 0.02), 2.0) * 3.0) * mix(smoothstep(0.0, 0.9, y), 1.0, mate) * tinte.a;
	ALBEDO = mix((tinte.rgb * 2.6 + vec3(1.2) * y * y * exp(-x * x * 20.0)) * k, tinte.rgb * k, mate);
	ALPHA = k * mix(0.35, 1.0, mate);
	PREMUL_ALPHA_FACTOR = 1.0;
}
