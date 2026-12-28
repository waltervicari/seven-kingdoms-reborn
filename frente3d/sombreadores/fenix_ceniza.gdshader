// La ceniza que deja el Fénix: un montón chato sobre el relieve, con las vetas prendidas, que laten y se apagan. INSTANCE_CUSTOM: x por dónde va, de 0 a 1; y el azar; z los segundos;
// w cuánto cayó ya. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

#include "mundo.gdshaderinc"
#include "ruido_fuego.gdshaderinc"

varying vec2 aca;
varying flat vec4 suyo;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	aca = VERTEX.xz * 2.0;
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec4 m = textureLod(mapa_alturas, uv_mundo(p.xz), 0.0);
	float monton = smoothstep(0.55, 0.0, length(aca));
	VERTEX = vec3(p.x, m.x + 0.045 + 0.10 * monton * suyo.w, p.z);
	NORMAL = normalize(vec3(m.y, 1.0, m.z));
	MODELVIEW_MATRIX = VIEW_MATRIX;
	MODELVIEW_NORMAL_MATRIX = mat3(VIEW_MATRIX);
}

void fragment() {
	vec2 q = aca + suyo.y * 37.0;
	float n = ruido(q * 3.0) * 0.5 + ruido(q * 7.0) * 0.3 + ruido(q * 19.0) * 0.2;
	mat2 ladeo = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80));                 // girado y en dos tamaños: un ruido solo dejaba ver sus cuadraditos
	float fino = 0.5 + 0.75 * (ruido(ladeo * q * 26.0) * 0.45 + ruido(ladeo * ladeo * q * 57.0) * 0.35 + ruido(q * 113.0) * 0.20 - 0.5);
	float r = length(aca * vec2(1.0, 1.15)) + (n - 0.5) * 0.75;
	float hay = smoothstep(0.78, 0.30, r) * suyo.w * smoothstep(1.0, 0.72, suyo.x);
	hay *= mix(smoothstep(0.35, 0.65, fino + (0.62 - r)), 1.0, smoothstep(0.55, 0.25, r));      // en la orilla, suelta
	// grietas: donde el ruido cruza su medio, en dos tamaños, y torcidas por uno más fino
	vec2 w = q + (vec2(fino, n) - 0.5) * 0.10;
	float gruesa = 1.0 - abs(ruido(w * 3.7 + 3.0) - 0.5) * 9.0, delgada = 1.0 - abs(ruido(w * 9.0 - 9.0) - 0.5) * 6.0;
	float veta = max(smoothstep(0.35, 1.0, gruesa), 0.75 * smoothstep(0.55, 1.0, delgada)) * smoothstep(0.25, 0.60, n + 0.12);
	veta = max(veta, smoothstep(0.62, 0.80, fino) * 0.65);                 // y brasas sueltas
	float calor = smoothstep(0.80, 0.0, suyo.x) * (0.72 + 0.28 * sin(suyo.z * 3.4)) * smoothstep(0.70, 0.18, r);
	ALBEDO = mix(vec3(0.010, 0.008, 0.007), vec3(0.120, 0.090, 0.062), clamp(fino * 2.2 + n * 0.9 - 1.15, 0.0, 1.0));
	ROUGHNESS = 1.0;
	SPECULAR = 0.1;
	float k = veta * calor;
	EMISSION = mix(mix(vec3(0.45, 0.015, 0.0), vec3(1.05, 0.30, 0.004), smoothstep(0.1, 0.6, k)), vec3(1.45, 0.90, 0.10), smoothstep(0.78, 1.05, k)) * k * 0.95
			+ vec3(0.11, 0.006, 0.0) * calor * calor * smoothstep(0.55, 0.05, r);          // el rescoldo de abajo
	ALPHA = hay * 0.94;
}

void light() {                       // sólo el sol: con la lumbre de sus propias brasas, la ceniza se veía rosada
	if (LIGHT_IS_DIRECTIONAL) {
		DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * ATTENUATION * LIGHT_COLOR / PI;
	}
}
