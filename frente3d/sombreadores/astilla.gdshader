// Una astilla, un cascote o un pedacito de teja: sale volando, cae, rebota apenas y se hunde. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_disabled, shadows_disabled, specular_disabled, skip_vertex_transform;
instance uniform float reloj = 0.0;
instance uniform float queda = 1.0;               // de 1 a 0: se van con la ruina, aunque les falte

void vertex() {
	float t = reloj - INSTANCE_CUSTOM.x;
	float vida = INSTANCE_CUSTOM.y;
	float azar = INSTANCE_CUSTOM.w;
	if (t < 0.0 || t > vida) {
		VERTEX = vec3(0.0);
	} else {
		vec3 vel = MODEL_MATRIX[0].xyz;
		float alto = max(MODEL_MATRIX[3].y - NODE_POSITION_WORLD.y, 0.0);
		const float G = 3.9;
		float cae = (vel.y + sqrt(vel.y * vel.y + 2.0 * G * alto)) / G;
		float a = min(t, cae);
		float r = clamp((t - cae) / 0.22, 0.0, 1.0);
		vec3 corre = vec3(vel.x, 0.0, vel.z) * (a + 0.10 * r) + vec3(0.0, vel.y * a - 0.5 * G * a * a + 0.05 * sin(r * PI), 0.0);
		vec3 eje = normalize(vec3(azar - 0.5, 0.3, fract(azar * 7.0) - 0.5));
		float g = azar * 9.0 + a * (9.0 + 14.0 * azar) + r;
		vec3 v = VERTEX * INSTANCE_CUSTOM.z * vec3(1.0, 1.0 + 1.5 * step(COLOR.g, COLOR.r * 0.75), 1.0);
		v = v * cos(g) + cross(eje, v) * sin(g) + eje * dot(eje, v) * (1.0 - cos(g));
		v *= (1.0 - smoothstep(vida - 0.5, vida, t)) * queda;
		vec3 w = MODEL_MATRIX[3].xyz + corre + v + vec3(0.0, 0.006, 0.0);
		// la instancia trae la velocidad en su base: por eso no pasa por la cuenta de siempre
		VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz;
		NORMAL = normalize(mat3(VIEW_MATRIX) * normalize(v + vec3(0.0, 0.01, 0.0)));
	}
}

void fragment() {
	ALBEDO = COLOR.rgb;
	ROUGHNESS = 0.95;
	SPECULAR = 0.1;
}
