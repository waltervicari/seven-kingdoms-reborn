// Animales y maderas del paisaje: color por vértice, oclusión en alfa y un poco de movimiento. GPL-3.0-or-later
shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx;
#include "mundo.gdshaderinc"

uniform bool madera = false;
uniform bool vuela = false;
instance uniform float fase = 0.0;

const vec3 PIVOTE = vec3(0.115, 0.235, 0.0);   // la cruz de la oveja (arte/terreno/vida.py)
varying vec3 local;

void vertex() {
	local = VERTEX;
	if (madera) {
	} else if (vuela) {
		// aletea un rato y planea otro
		float ganas = smoothstep(-0.2, 0.5, sin(TIME * 0.55 + fase * 4.0));
		float a = (sin(TIME * 9.0 + fase * 9.0) * 0.55 * ganas + 0.12) * UV.x;
		VERTEX.y += a * 0.17;
		VERTEX.z *= 1.0 - abs(a) * 0.18;
	} else {
		// la cabeza baja a pastar y cada tanto se levanta
		float baja = smoothstep(-0.55, -0.1, sin(TIME * 0.21 + fase * 6.28)) * UV.x;
		vec3 c = VERTEX - PIVOTE;
		float g = -(1.15 + 0.10 * sin(TIME * 2.6 + fase * 20.0)) * baja;
		VERTEX = vec3(c.x * cos(g) - c.y * sin(g), c.x * sin(g) + c.y * cos(g), c.z) + PIVOTE + vec3(0.02, -0.035, 0.0) * baja;
	}
}

void fragment() {
	if (!FRONT_FACING) NORMAL = -NORMAL;
	// en el filo de un triángulo el suavizado de bordes puede leer el color un poco afuera: negativo, y pow() da un punto negro
	vec3 c = pow(max(COLOR.rgb, vec3(0.0)), vec3(2.2));
	if (madera) {
		vec4 v = texture(mapa_ruido, vec2(UV.x * 0.35, UV.y * 4.0));
		vec4 w = texture(mapa_ruido, vec2(UV.x * 1.3, UV.y * 9.0) + 0.3);
		c *= mix(0.55, 1.35, v.y * 0.55 + w.z * 0.45);
		c = mix(c, vec3(dot(c, vec3(0.4))), 0.45 * v.x);          // madera agrisada por el sol y la sal
	} else {
		c *= mix(0.82, 1.15, texture(mapa_ruido, local.xy * 3.0 + local.z).z);
	}
	ALBEDO = c * mix(0.45, 1.0, COLOR.a);
	AO = clamp(COLOR.a, 0.0, 1.0);
	AO_LIGHT_AFFECT = 0.35;
	ROUGHNESS = 0.9;
	SPECULAR = 0.2;
}
