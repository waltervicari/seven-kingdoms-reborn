// El fuego de Jing Nung: la perla en llamas de los dragones chinos. Un corazón de marfil y oro que gira sobre sí, y lenguas coloradas que se le enroscan y quedan atrás.
// Un cartel acostado sobre su camino: nace en la punta de la cola y termina adelante de la perla. COLOR.a: qué parte de la cola ya salió de la boca.
// INSTANCE_CUSTOM: x largo del cartel sobre su ancho; y el azar; z cuánto brilla. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "ruido_fuego.gdshaderinc"

varying flat vec4 suyo;

void vertex() {
	suyo = vec4(INSTANCE_CUSTOM.xyz, COLOR.a);
	vec3 eje = MODEL_MATRIX[1].xyz;
	vec3 lado = normalize(cross(eje, INV_VIEW_MATRIX[3].xyz - MODEL_MATRIX[3].xyz)) * length(MODEL_MATRIX[0].xyz);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(lado, 0), vec4(eje, 0), vec4(normalize(cross(lado, eje)), 0), MODEL_MATRIX[3]);
}

float hilos(vec2 p) {
	const mat2 g = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80));      // cada escala, girada: si no, se ven los cuadraditos
	vec2 q = g * p * 2.13 + 7.3, w = g * g * p * 4.31 - 3.1;
	return ruido(p) * 0.46 + ruido(q) * 0.30 + ruido(w) * 0.24;
}

void fragment() {
	float az = suyo.y * 41.0, t = TIME;
	float R = 0.36;                                              // el radio de la perla, en medios anchos
	vec2 p = vec2((UV.x - 0.5) * 2.0, (1.0 - UV.y) * suyo.x * 2.0);      // medios anchos: x cruzado, y a lo largo
	float medio = suyo.x * 2.0 - 0.62;                           // dónde está la perla
	vec2 d = vec2(p.x, p.y - medio);      // adelante de la perla el cartel sigue 0,62: hasta ahí la llama se apaga
	float r = length(d), atras = max(-d.y, 0.0), cola = clamp(atras / medio, 0.0, 1.0);
	// las lenguas: se enroscan, y corren para atrás
	float tuerce = sin(atras * 2.6 - t * 13.0 + az) * 0.20 * smoothstep(0.1, 1.2, atras);
	float x = d.x - tuerce * (1.0 - 0.3 * cola);
	float n = hilos(vec2(x * 3.0 + az, atras * 1.15 - t * 6.0)), m = hilos(vec2(x * 7.5 - az, atras * 2.7 - t * 10.5));
	float ancho = mix(0.66, 0.10, pow(cola, 0.72));
	float cuerpo = d.y > 0.0 ? 1.0 - r / 0.60 - 0.35 * smoothstep(0.1, 0.5, d.y) : 1.0 - abs(x) / ancho;
	float llama = cuerpo + (n - 0.5) * (1.30 + 2.6 * cola) + (m - 0.5) * (1.10 + 2.2 * cola) - 0.10 * cola;
	llama *= smoothstep(1.0, 0.45, cola) * smoothstep(1.0, 0.86, abs(p.x)) * smoothstep(0.62, 0.42, d.y);
	llama *= smoothstep(1.0 - suyo.w - 0.02, 1.0 - suyo.w + 0.12, 1.0 - cola);
	// la perla: una bola con vetas que giran, más clara en el medio
	float z = sqrt(max(1.0 - r * r / (R * R), 0.0));
	vec2 e = d / R / (0.75 + 0.6 * z);
	float vetas = hilos(vec2(e.x * 2.6 + t * 2.4 + az, e.y * 2.6 - t * 1.7 + 0.8 * hilos(e * 1.5 - t)));
	float perla = smoothstep(R, R * 0.78, r);
	float halo = exp(-r * r / (R * R * 2.4)) * smoothstep(0.62, 0.45, d.y);
	float k = clamp(llama, 0.0, 1.4);
	vec3 c = vec3(0.34, 0.006, 0.0004) * smoothstep(0.04, 0.30, k) + vec3(0.95, 0.115, 0.002) * smoothstep(0.20, 0.52, k) + vec3(0.70, 0.46, 0.04) * smoothstep(0.46, 0.98, k) + vec3(0.5, 0.5, 0.28) * smoothstep(0.85, 1.3, k);
	c *= 0.55 + 0.95 * smoothstep(0.25, 0.75, m * 0.6 + n * 0.4);      // por adentro también corre
	c = mix(c, mix(vec3(0.95, 0.13, 0.003), vec3(1.9, 1.45, 0.62), smoothstep(0.40, 0.86, vetas * 0.95 + z * 0.22)), perla);
	c += vec3(0.90, 0.20, 0.010) * halo * 0.55;
	float a = max(max(smoothstep(0.03, 0.42, k) * 0.90, perla), halo * 0.18);
	ALBEDO = c * suyo.z;
	ALPHA = clamp(a * suyo.z, 0.0, 1.0);
	PREMUL_ALPHA_FACTOR = 1.0;
}
