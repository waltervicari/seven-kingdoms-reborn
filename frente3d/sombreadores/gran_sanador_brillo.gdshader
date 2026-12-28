// Lo que brilla o flota alrededor del Gran Sanador. La textura la hace arte/unidades/gran_sanador_efectos.py: 0 mota de polvo de luz, 1 la estrella de 1997, 2 una hebra de
// luz, 3 una pluma de verdad, que no brilla; y sin textura, 4, un rayo parado que sube del suelo, y 5, un resplandor.
// El tamaño: x el ancho y z el alto de la matriz; las hebras siguen el eje x de la suya. COLOR: el suyo, y en alfa cuánto se va al blanco en el medio.
// INSTANCE_CUSTOM: x cuánto brilla; y el azar; z cuál; w cuánto giró, o en el rayo, cuánto hace de 0 a 1. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

#include "ruido_fuego.gdshaderinc"

uniform sampler2D dibujos : filter_linear_mipmap, repeat_disable;
uniform float reloj = 0.0;
varying flat vec4 suyo;
varying flat vec4 tinte;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = vec4(COLOR.rgb * COLOR.rgb, COLOR.a);
	vec2 mide = vec2(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[2].xyz));
	vec3 medio = MODEL_MATRIX[3].xyz, hacia = normalize(CAMERA_POSITION_WORLD - medio);
	vec3 x, y;
	if (suyo.z > 1.5 && suyo.z < 2.5) {                           // la hebra, a lo largo de lo que le digan
		x = normalize(MODEL_MATRIX[0].xyz);
		y = normalize(cross(hacia, x));
	} else if (suyo.z > 3.5 && suyo.z < 4.5) {                    // el rayo, parado
		x = normalize(cross(vec3(0.0, 1.0, 0.0), hacia));
		y = vec3(0.0, 1.0, 0.0);
	} else {
		float c = cos(suyo.w), s = sin(suyo.w);
		x = INV_VIEW_MATRIX[0].xyz * c + INV_VIEW_MATRIX[1].xyz * s;
		y = INV_VIEW_MATRIX[1].xyz * c - INV_VIEW_MATRIX[0].xyz * s;
	}
	VERTEX = medio + x * VERTEX.x * mide.x + y * VERTEX.y * mide.y;
	MODELVIEW_MATRIX = VIEW_MATRIX;
}

void fragment() {
	float cual = floor(suyo.z + 0.5);
	vec2 p = (UV - 0.5) * 2.0;
	float k;
	if (cual > 3.5) {
		float r = length(p);
		if (cual > 4.5) {
			k = pow(max(1.0 - r, 0.0), 2.4) * 0.8;
		} else {                                                  // sube, hecho de hilos, y se afina arriba
			float a = clamp(1.0 - UV.y, 0.0, 1.0);
			float hilos = ruido(vec2(p.x * 7.0 + suyo.y * 40.0, a * 1.7 - reloj * 1.9)) * 0.65 + ruido(vec2(p.x * 17.0 - suyo.y * 70.0, a * 3.0 - reloj * 3.1)) * 0.35;
			float ancho = mix(0.85, 0.45, a);
			k = smoothstep(ancho, 0.0, abs(p.x)) * (0.25 + 1.1 * hilos * hilos) * smoothstep(0.0, 0.26, a - 0.05 * (1.0 - p.x * p.x)) * pow(max(1.0 - a, 0.0), 1.3) * 1.5;
		}
		k *= suyo.x;
		ALBEDO = tinte.rgb * k * 1.5;
		ALPHA = clamp(k * 0.22, 0.0, 0.6);
	} else {
		vec4 h = texture(dibujos, (clamp(UV, 0.004, 0.996) + vec2(mod(cual, 2.0), floor(cual * 0.5))) * 0.5);
		if (cual > 2.5) {
			ALPHA = h.a * suyo.x;
			ALBEDO = h.rgb * h.rgb * tinte.rgb * ALPHA;
		} else {
			k = h.a * suyo.x;
			ALBEDO = mix(tinte.rgb, vec3(1.0), smoothstep(0.45, 1.0, h.a) * tinte.a) * k * 2.0;
			ALPHA = clamp(k * 0.40, 0.0, 1.0);
		}
	}
	PREMUL_ALPHA_FACTOR = 1.0;
}
