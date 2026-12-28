// Las luces de Isis (poder_isis.gd): motas, destellos, polvo, humo, jeroglíficos, plumas y rayos de sol, todos con la hoja de arte/unidades/isis_luz.py, en una sola
// orden de dibujo. COLOR: el suyo, y en el alfa la fuerza. INSTANCE_CUSTOM: x el giro; y cuál de los dieciséis, más 16 si es un rayo; z el azar de un
// rayo, o cuánto se corre para atrás un cartel; w en un cartel, cuánto tapa; en un rayo, qué parte del camino hizo. El reloj lo da el guion: en pausa no se mueve nada. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform sampler2D hoja : filter_linear_mipmap, repeat_disable;      // R la forma, G el halo, B un grano
uniform float reloj = 0.0;

varying flat vec4 suyo;
varying flat vec4 tinte;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = vec4(COLOR.rgb * COLOR.rgb, COLOR.a);
	if (suyo.y > 15.5) {
		float ancho = length(MODEL_MATRIX[0].xyz), largo = length(MODEL_MATRIX[1].xyz);
		vec3 eje = MODEL_MATRIX[1].xyz / largo;
		vec3 lado = normalize(cross(eje, INV_VIEW_MATRIX[2].xyz));
		VERTEX.y += 0.5;
		VERTEX.x *= mix(1.25, 0.70, VERTEX.y);      // se abre hacia abajo, como la luz entre las nubes
		MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(lado * ancho, 0), vec4(eje * largo, 0), vec4(cross(lado, eje), 0), MODEL_MATRIX[3]);
	} else {
		float c = cos(suyo.x), s = sin(suyo.x), talla = length(MODEL_MATRIX[0].xyz);
		VERTEX = vec3(mat2(vec2(c, s), vec2(-s, c)) * (VERTEX.xy * talla), 0.0);
		MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
		MODELVIEW_MATRIX[3].xyz *= 1.0 + suyo.z / length(MODELVIEW_MATRIX[3].xyz);      // por la misma línea de la mirada: queda en su lugar de la pantalla
	}
}

vec4 de_la_hoja(float cual, vec2 uv) {
	return textureLod(hoja, (vec2(mod(cual, 4.0), floor(cual / 4.0)) + clamp(uv, 0.01, 0.99)) * 0.25, 0.0);
}

void fragment() {
	vec3 c = tinte.rgb;
	float k, tapa = 0.0;
	if (suyo.y > 15.5) {
		float sube = 1.0 - UV.y, x = abs(UV.x - 0.5) * 2.0;
		// haces finos dentro del rayo, que se corren, y polvo que baja por él
		float haz = de_la_hoja(3.0, vec2(fract(UV.x * 0.55 + suyo.z + reloj * 0.012), 0.5 + 0.02 * sube)).b;
		float fino = de_la_hoja(3.0, vec2(fract(UV.x * 1.7 + suyo.z * 3.0 - reloj * 0.02), 0.3 + 0.02 * sube)).b;
		float polvo = de_la_hoja(0.0, fract(vec2(UV.x * 0.9 + suyo.z, sube * 1.6 + reloj * 0.10))).b;
		float llego = smoothstep(1.0 - suyo.w - 0.12, 1.0 - suyo.w + 0.04, sube + 0.04);
		k = pow(max(1.0 - x, 0.0), 1.2) * (0.08 + 5.0 * pow(haz * fino * 1.5, 1.7)) * (0.55 + 0.9 * polvo) * smoothstep(1.0, 0.35, sube) * mix(0.35, 1.0, smoothstep(0.02, 0.40, sube)) * smoothstep(0.0, 0.06, sube) * llego;      // sobre las casas se afina: no las tapa
		c = mix(c, vec3(1.0, 0.88, 0.60), 0.12 * pow(max(1.0 - x, 0.0), 3.0));
	} else {
		vec4 h = texture(hoja, (vec2(mod(suyo.y, 4.0), floor(suyo.y / 4.0)) + clamp(UV, 0.01, 0.99)) * 0.25);
		k = h.r + 0.55 * h.g;
		c = mix(c, vec3(1.0, 0.90, 0.62), 0.65 * h.r * (1.0 - 0.7 * suyo.w));
		tapa = min(h.r + 0.55 * h.g, 1.0) * suyo.w;      // y alrededor oscurece un poco: sobre nieve o arena, un trazo claro solo no se lee
	}
	k *= tinte.a;
	ALBEDO = c * k * 1.55;
	ALPHA = clamp(tapa * tinte.a + 0.06 * k, 0.0, 1.0);
	PREMUL_ALPHA_FACTOR = 1.0;
}
