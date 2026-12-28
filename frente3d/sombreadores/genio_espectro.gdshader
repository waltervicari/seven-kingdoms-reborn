// La cara del genio hecha de humo, que sale de su remolino (poder_genio.gd): la cabeza de su propio modelo, enorme. El humo le corre por encima y le come los bordes; por
// abajo se pierde en el remolino. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode blend_mix, depth_draw_always, cull_back, shadows_disabled, specular_disabled;

#include "ruido_fuego.gdshaderinc"

uniform sampler2D atlas_color : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D atlas_normal : hint_normal, filter_linear_mipmap, repeat_disable;
uniform sampler2D atlas_orm : hint_default_white, filter_linear_mipmap, repeat_disable;
uniform float hace = 0.0;
uniform float cuanto = 1.0;
uniform float ruge = 0.0;
varying vec3 suyo;

float nubes(vec2 p) { return ruido(p) * 0.50 + ruido(p * 2.3 + 7.3) * 0.28 + ruido(p * 5.1 + 3.1) * 0.22; }

void vertex() {
	suyo = VERTEX;
	float n = ruido(VERTEX.xy * 16.0 + vec2(VERTEX.z * 12.0, -hace * 3.0));
	float fuera = smoothstep(0.02, -0.14, VERTEX.z) + smoothstep(-0.05, -0.20, VERTEX.y) + 0.5 * smoothstep(0.14, 0.24, abs(VERTEX.x));      // la nuca, el cuello y las orejas ondean
	VERTEX += NORMAL * (0.004 + 0.022 * fuera) * (n * 2.0 - 0.8);
	VERTEX.x += 0.020 * fuera * sin(VERTEX.y * 17.0 - hace * 6.0);
	VERTEX.y -= ruge * 0.022 * smoothstep(-0.04, -0.12, VERTEX.y) * smoothstep(0.0, 0.10, VERTEX.z);      // abre la boca
}

void fragment() {
	vec4 t = texture(atlas_color, UV);
	float hueco = texture(atlas_orm, UV).r;
	vec3 lisa = normalize(NORMAL);
	NORMAL_MAP = texture(atlas_normal, UV).rgb;
	NORMAL_MAP_DEPTH = 1.5;
	vec3 e = NORMAL_MAP * 2.0 - 1.0;
	e = normalize(TANGENT * e.x * 1.5 + BINORMAL * -e.y * 1.5 + lisa * sqrt(max(1.0 - dot(e.xy, e.xy), 0.05)));      // la misma, para dibujarle los planos de la cara
	float nf = clamp(dot(lisa, VIEW), 0.0, 1.0), canto = 1.0 - nf;
	// el humo le sube por encima, en jirones largos
	vec2 q = vec2(suyo.x * 13.0 + suyo.z * 8.0, suyo.y * 6.5 - hace * 1.5);
	float n0 = nubes(q * 0.8 + 1.6 * vec2(ruido(q * 0.6), ruido(q * 0.6 + 4.0))), n1 = nubes(q * 1.9 + n0 * 2.2);
	float claro = dot(t.rgb, vec3(0.3, 0.59, 0.11)), brilla = clamp(1.0 - 2.0 * t.a, 0.0, 1.0);
	float arriba = dot(e, (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	float plano_ = clamp(0.42 + 0.62 * arriba + 0.30 * e.x, 0.0, 1.0);
	float pelo = smoothstep(0.045, 0.012, claro) * smoothstep(0.17, 0.13, abs(suyo.x));                                            // cejas y barba: humo negro
	float da = clamp(plano_ * (0.55 + 0.75 * n1) * smoothstep(0.10, 0.95, hueco) * (0.55 + 1.5 * claro) * 1.5, 0.0, 1.0);
	vec3 c = mix(mix(vec3(0.010, 0.022, 0.026), vec3(0.060, 0.150, 0.110), smoothstep(0.0, 0.45, da)), vec3(0.420, 0.560, 0.360), smoothstep(0.38, 1.0, da));
	c = mix(c, vec3(0.62, 0.60, 0.46), smoothstep(0.30, 0.55, claro) * 0.6);                    // los colmillos
	c *= 1.0 - 0.86 * pelo;
	c *= vec3(0.42, 0.50, 0.42);
	ALBEDO = c;
	float hilo = smoothstep(0.045, 0.0, abs(n1 - 0.52)) * smoothstep(0.25, 0.8, canto);
	float boca = ruge * smoothstep(0.055, 0.0, length((suyo.xy - vec2(0.0, -0.094)) * vec2(0.80, 4.2))) * step(0.0, suyo.z);
	EMISSION = c * (0.30 + 0.5 * smoothstep(0.1, -0.6, arriba)) + vec3(0.10, 0.62, 0.34) * pow(canto, 2.6) * (0.08 + 0.45 * n0) + vec3(0.30, 1.0, 0.55) * hilo * 0.35
			+ mix(vec3(0.75, 0.20, 1.3), vec3(1.3, 0.55, 1.9), ruge) * 1.7 * smoothstep(0.08, 0.5, brilla) + vec3(0.50, 0.10, 0.85) * boca * boca * 0.8;
	float baja = smoothstep(-0.27, -0.10, suyo.y + (n0 - 0.5) * 0.22);
	float queda = smoothstep(1.0 - cuanto - 0.15, 1.0 - cuanto + 0.20, n1 * 0.8 + 0.12);
	float lejos = smoothstep(0.02, -0.16, suyo.z) + smoothstep(0.13, 0.26, abs(suyo.x)) + smoothstep(0.16, 0.30, suyo.y);      // la cara, tupida; la nuca, la coronilla y las orejas, deshilachadas
	float borde = smoothstep(0.05 + 0.42 * clamp(lejos, 0.0, 1.0), 0.42 + 0.40 * clamp(lejos, 0.0, 1.0), nf * 0.75 + n0 * 0.55);
	ALPHA = clamp((0.93 * borde + brilla) * baja * queda * smoothstep(0.0, 0.25, cuanto), 0.0, 0.96);
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	DIFFUSE_LIGHT += clamp((nl + 0.20) / 1.20, 0.0, 1.0) * ATTENUATION * LIGHT_COLOR / PI;
}
