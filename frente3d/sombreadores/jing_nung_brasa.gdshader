// Lo que suelta Jing Nung: brasas y polvo de oro, gotas cuando se va, y el resplandor de su fuego. Se suma a lo que hay atrás.
// Un cartel que se estira para donde va, de cara a la cámara. COLOR: el suyo. INSTANCE_CUSTOM: x cuánto brilla; y el azar; z qué es: 0 brasa, 1 resplandor, 2 gota. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "ruido_fuego.gdshaderinc"

varying flat vec3 suyo;
varying flat vec3 tinte;

void vertex() {
	suyo = INSTANCE_CUSTOM.xyz;
	tinte = COLOR.rgb * COLOR.rgb;
	vec3 eje = MODEL_MATRIX[1].xyz;
	vec3 lado = normalize(cross(eje, INV_VIEW_MATRIX[3].xyz - MODEL_MATRIX[3].xyz)) * length(MODEL_MATRIX[0].xyz);
	if (suyo.z > 0.5 && suyo.z < 1.5) {
		eje = INV_VIEW_MATRIX[1].xyz * length(eje);
		lado = INV_VIEW_MATRIX[0].xyz * length(lado);
	}
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(lado, 0), vec4(eje, 0), vec4(normalize(cross(lado, eje)), 0), MODEL_MATRIX[3]);
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float r = length(p), k;
	vec3 c = tinte;
	if (suyo.z < 0.5) {                                          // una pavesa: despareja, con el corazón claro y un velo alrededor
		float n = ruido(p * 2.6 + suyo.y * 57.0);
		float dentro = exp(-r * r * (11.0 + 9.0 * n)), velo = exp(-r * r * 4.2) * 0.22;
		k = (dentro + velo) * smoothstep(1.0, 0.7, r);
		c = mix(tinte, vec3(1.0, 0.93, 0.74), clamp(dentro * 0.75, 0.0, 1.0));
	} else if (suyo.z < 1.5) {                                   // el aire encendido
		float n = ruido(p * 1.7 + vec2(suyo.y * 31.0, -TIME * 1.4)) * 0.6 + ruido(p * 4.0 + vec2(TIME * 0.9, suyo.y * 17.0)) * 0.4;
		k = exp(-r * r * 4.6) * (0.72 + 0.56 * n) * smoothstep(1.0, 0.55, r) * 0.62;
	} else {                                                     // una gota: el filo claro y la panza transparente
		float an = mix(0.62, 0.12, UV.y < 0.68 ? 1.0 - UV.y / 0.68 : 0.0) * (UV.y < 0.68 ? 1.0 : sqrt(max(1.0 - pow((UV.y - 0.68) / 0.24, 2.0), 0.0)));
		float q = abs(p.x) / max(an, 0.01);
		k = smoothstep(1.0, 0.75, q) * (0.30 + 0.9 * smoothstep(0.25, 0.95, q)) + 1.3 * exp(-dot(p - vec2(-0.16, 0.38), p - vec2(-0.16, 0.38)) * 60.0);
	}
	k *= suyo.x;
	ALBEDO = c * k * 1.8;
	ALPHA = clamp(k * (suyo.z < 0.5 ? 0.30 : 0.10), 0.0, 1.0);
	PREMUL_ALPHA_FACTOR = 1.0;
}
