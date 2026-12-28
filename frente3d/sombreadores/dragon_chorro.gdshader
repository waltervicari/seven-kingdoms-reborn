// Lo que el dragón escupe: un cartel que nace en un punto, se estira a lo largo de su eje y gira sobre él hasta quedar de cara a la cámara. INSTANCE_CUSTOM: x cuánto hace, de 0 a 1
// (sale, llega y se corta; sólo el chorro); y el azar; z 0 el chorro de la boca, 1 la bola en vuelo, con la cabeza en el punto donde nace. COLOR.a: cuánto se ve.
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "dragon_fuego.gdshaderinc"
#include "ruido_fuego.gdshaderinc"

uniform sampler2D chorro : filter_linear_mipmap, repeat_disable;
uniform sampler2D cola : filter_linear_mipmap, repeat_disable;
varying flat vec3 suyo;
varying flat float se_ve;

void vertex() {
	suyo = INSTANCE_CUSTOM.xyz;
	se_ve = COLOR.a;
	vec3 eje = MODEL_MATRIX[1].xyz;
	vec3 lado = normalize(cross(eje, INV_VIEW_MATRIX[3].xyz - MODEL_MATRIX[3].xyz)) * length(MODEL_MATRIX[0].xyz) * (suyo.y > 0.5 ? -1.0 : 1.0);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(lado, 0), vec4(eje, 0), vec4(normalize(cross(lado, eje)), 0), MODEL_MATRIX[3]);
}

void fragment() {
	float n = TIME * (suyo.z > 0.5 ? 30.0 : 36.0) + suyo.y * 97.0, y = 1.0 - UV.y;
	vec4 c;
	if (suyo.z > 0.5) {
		// la bola: la superficie hierve y se le va para atrás en lenguas; el borde, comido, y el corazón, casi blanco
		float t = TIME * 3.4, z = suyo.y * 50.0 + 20.0;
		vec2 tuerce = vec2(ruido(vec2(UV.x * 6.0 + z, UV.y * 7.0 + t)), ruido(vec2(UV.x * 6.0 + z + 31.0, UV.y * 7.0 + t))) - 0.5;
		c = cuadro(cola, UV + tuerce * vec2(0.26, 0.09), vec2(8.0, 4.0), n, true);
		float hebra = ruido(vec2(UV.x * 13.0 + z, UV.y * 7.0 + t * 1.7) + tuerce * 3.0) * 0.6 + ruido(vec2(UV.x * 29.0 + z, UV.y * 15.0 + t * 2.9)) * 0.4;
		float medio = exp(-dot((UV - vec2(0.5, 0.83)) * vec2(6.5, 9.0), (UV - vec2(0.5, 0.83)) * vec2(6.5, 9.0)));
		c.g *= smoothstep(0.12, 0.60, hebra + c.g * 0.9 + 0.5 * medio - 0.12);
		c.b = clamp(c.b * (0.45 + 0.95 * hebra) + 0.45 * medio - 0.10, 0.0, 1.0);
	} else {
		c = cuadro(chorro, UV, vec2(8.0, 4.0), n, true);
		float borde = (c.b - 0.5) * 0.25, llega = smoothstep(0.0, 0.34, suyo.x) * 1.35, queda = smoothstep(0.62, 1.0, suyo.x) * 1.35 - 0.25;
		c *= smoothstep(llega, llega - 0.30, y - borde) * smoothstep(queda, queda + 0.25, y + borde);
	}
	c.ga *= se_ve;
	ALBEDO = vec3(0.075, 0.062, 0.055) * (0.2 + 0.9 * c.r) * c.a * (1.0 - 0.8 * c.g) + de_fuego(clamp(c.b * 1.04, 0.0, 1.0)) * c.g * 1.75;
	ALPHA = clamp(max(c.a * 0.88, smoothstep(0.0, 0.55, c.g) * 0.92), 0.0, 1.0);
	PREMUL_ALPHA_FACTOR = 1.0;
}
