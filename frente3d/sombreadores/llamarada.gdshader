// Un chorro de fuego: el del lanzallamas y la cola de lo que vuela ardiendo. Un cartel que nace en la boca, se estira a lo largo de su eje y gira sobre él hasta
// quedar de cara a la cámara. INSTANCE_CUSTOM: x cuánto hace, de 0 a 1 (sale, llega, se corta); y el azar; z 1 si arde siempre igual (una cola).
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "ruido_fuego.gdshaderinc"

varying flat vec3 suyo;

void vertex() {
	suyo = INSTANCE_CUSTOM.xyz;
	vec3 eje = MODEL_MATRIX[1].xyz;
	vec3 lado = normalize(cross(eje, INV_VIEW_MATRIX[3].xyz - MODEL_MATRIX[3].xyz)) * length(MODEL_MATRIX[0].xyz);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(lado, 0), vec4(eje, 0), vec4(normalize(cross(lado, eje)), 0), MODEL_MATRIX[3]);
}

void fragment() {
	float a = suyo.y * 37.0, t = TIME;
	float y = 1.0 - UV.y, x = (UV.x - 0.5) * 2.0;
	float cola = suyo.z, borde = smoothstep(1.0, 0.82, abs(x));      // nunca llega al borde del cartel
	// hasta dónde llegó y desde dónde queda
	float llega = mix(smoothstep(0.0, 0.42, suyo.x) * 1.08, 1.05, cola), queda = mix(smoothstep(0.66, 1.0, suyo.x) * 1.15 - 0.10, -0.10, cola);
	x += (ruido(vec2(a, y * 3.0 - t * 5.0)) - 0.5) * 0.42 * y;
	float grande = ruido(vec2(x * 1.9 + a, y * 3.2 - t * 6.5)), chico = ruido(vec2(x * 5.0 - a, y * 8.0 - t * 12.0));
	float ancho = mix(mix(0.13, 0.80, pow(y, 0.75)), mix(0.62, 0.20, y), cola);
	float k = 1.0 - abs(x) / ancho + (grande - 0.5) * (0.35 + 1.05 * y) + (chico - 0.5) * (0.20 + 0.65 * y);
	k *= smoothstep(llega, llega - 0.24, y + (grande - 0.5) * 0.22) * smoothstep(queda, queda + 0.20, y + (chico - 0.5) * 0.20);
	k *= mix(1.0, smoothstep(1.0, 0.35, y), cola) * borde * smoothstep(1.0, 0.92, y);
	float cuerpo = smoothstep(0.06, 0.36, k);
	float calor = k * mix(1.15, 0.80, y);
	vec3 c = mix(vec3(0.46, 0.009, 0.0006), vec3(1.0, 0.105, 0.005), smoothstep(0.05, 0.42, calor));
	c = mix(c, vec3(1.0, 0.50, 0.060), smoothstep(0.42, 0.95, calor));
	ALBEDO = c * 1.45 * cuerpo;
	ALPHA = cuerpo * 0.85;
	PREMUL_ALPHA_FACTOR = 1.0;
}
