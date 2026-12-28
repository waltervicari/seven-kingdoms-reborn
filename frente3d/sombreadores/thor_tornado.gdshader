// El tornado de Thor (TORNADO, ocho cuadros en 1997): una pared de polvo que gira, angosta abajo y abierta arriba, con la tierra que arranca alrededor del pie. Ver
// thor_volumen.gdshaderinc. INSTANCE_CUSTOM: x el reloj; y el azar; z cuánto relampaguea; w cuánto hay, de 0 a 1. COLOR: el del polvo del suelo. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, depth_test_disabled, cull_front, shadows_disabled;

#include "thor_volumen.gdshaderinc"

vec2 medio(float y) {      // por dónde pasa el eje a esa altura: clavado abajo, se bambolea arriba
	float t = suyo.x * 1.1 + suyo.y * 40.0;
	return vec2(sin(t + y * 1.5), cos(t * 0.83 + y * 1.25)) * 0.13 * y * (1.0 - 0.12 * y) + vec2(sin(t * 2.3 - y * 4.0), cos(t * 1.9 - y * 3.4)) * 0.035 * min(y, 1.0);
}

vec2 hay(vec3 p) {
	float alto = mitad.y * 2.0, y = p.y + mitad.y, k = y / alto;
	if (k < 0.0 || k > 1.0) {
		return vec2(0.0);
	}
	vec2 c = p.xz - medio(y);
	float r = length(c), an = atan(c.y, c.x) / 6.2831853;
	float boca = mix(0.13, 0.36, smoothstep(0.0, 0.62, k)) + 0.95 * pow(smoothstep(0.55, 1.05, k), 2.0);
	float falda = 1.05 * exp(-y * 3.4);
	if (r > max(boca * 1.35, falda * 1.5) + 0.12) {
		return vec2(0.0);
	}
	float gira = suyo.x;
	vec3 u = vec3(an + gira * 0.95 + y * 0.42, y * 0.42 - gira * 0.42, r * 0.85 + suyo.y * 7.0);
	float a = texture(ruido_, vec3(u.x, u.y, u.z)).r;
	float b = texture(ruido_, vec3(u.x * 2.0 + 0.3, u.y * 3.4, u.z * 2.0)).g;
	float rr = r / boca + (0.5 - a) * 0.55;
	float pared = smoothstep(1.10, 0.72, rr) * mix(0.35, 1.0, smoothstep(0.25, 0.80, rr));
	float hebra = clamp((a * 0.62 + b * 0.55 - 0.34) * 2.4, 0.0, 1.0);
	float d = pared * mix(0.12, 1.0, hebra) * mix(1.0, 0.42, smoothstep(0.55, 0.95, k)) * smoothstep(1.0, 0.80, k);
	// la tierra que levanta: una falda baja, a jirones
	float s = texture(ruido_, vec3(an + gira * 0.55, y * 0.75 - gira * 0.30, r * 0.60 + suyo.y)).r;
	float t = smoothstep(1.0, 0.25, r / max(falda, 0.05)) * smoothstep(0.40, 0.72, s + 0.16) * smoothstep(0.95, 0.10, y);
	float todo = max(d, t * 0.85);
	return vec2(todo * smoothstep(0.0, 0.25, suyo.w - k * 0.75), clamp(t / max(todo, 0.01) * 0.8 + 0.75 * exp(-y * 1.3), 0.0, 1.0));
}

vec3 propia(vec3 p, float d) {
	float y = p.y + mitad.y, f = fract(suyo.x * 0.5 + suyo.y);
	return vec3(0.42, 0.62, 1.0) * suyo.z * 0.7 * exp(-pow((y - mitad.y * 2.0 * (1.0 - f)) * 1.6, 2.0));
}

#include "thor_caminar.gdshaderinc"

void fragment() {
	vec4 c = caminar(SCREEN_UV, FRAGCOORD, INV_PROJECTION_MATRIX, 8.5, mix(vec3(0.24), tinte.rgb * 0.68, 0.45), tinte.rgb * 0.68);
	ALBEDO = c.rgb;
	ALPHA = c.a;
}
