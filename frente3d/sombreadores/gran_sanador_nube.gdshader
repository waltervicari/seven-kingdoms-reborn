// La nube del Gran Sanador: bocanadas de cúmulo de cara a la cámara, con el sol en cada bulto, la panza parda de 1997 y una luz adentro que se ve donde hay menos humo.
// Se funden con el suelo y con su cuerpo. La textura la hace arte/unidades/gran_sanador_efectos.py: R y G, hacia dónde mira; B, cuánto humo hay; A, cuánto tapa.
// COLOR: el suyo. INSTANCE_CUSTOM: x cuánto tapa; y el azar; z cuánta luz de adentro; w cuánto giró. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, specular_disabled, diffuse_lambert_wrap;

#include "cerca_de_la_camara.gdshaderinc"
uniform sampler2D bocanadas : filter_linear_mipmap, repeat_disable;
uniform sampler2D fondo : hint_depth_texture, repeat_disable, filter_nearest;
uniform vec3 adentro : source_color = vec3(0.45, 0.93, 0.90);
varying flat vec4 suyo;
varying flat vec3 tinte;
varying flat vec2 gira;
varying flat float talla;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = COLOR.rgb * COLOR.rgb;
	talla = length(MODEL_MATRIX[0].xyz);
	gira = vec2(cos(suyo.w), sin(suyo.w));
	VERTEX = vec3(VERTEX.xy * talla, 0.0);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

void fragment() {
	vec2 p = UV - 0.5;
	vec2 q = vec2(gira.x * p.x - gira.y * p.y, gira.y * p.x + gira.x * p.y);
	float cual = floor(fract(suyo.y * 7.31) * 4.0);
	vec4 h = texture(bocanadas, (clamp(q + 0.5, 0.004, 0.996) + vec2(mod(cual, 2.0), floor(cual * 0.5))) * 0.5);
	if (h.a * suyo.x < 0.012) {      // las esquinas vacías del cartel: ni se alumbran
		discard;
	}
	vec2 n = h.rg * 2.0 - 1.0;                                    // y en la textura, para arriba
	n = vec2(gira.x * n.x - gira.y * n.y, gira.y * n.x + gira.x * n.y);
	vec2 b = p * vec2(2.0, -2.0);
	NORMAL = normalize(vec3(n * 1.25 + b * 0.55, 0.55));
	float grueso = h.b, arriba = smoothstep(-0.75, 0.55, b.y + n.y * 0.55);
	vec3 pardo = tinte * vec3(0.60, 0.47, 0.45);
	ALBEDO = mix(pardo, tinte, arriba) * (0.62 + 0.38 * grueso);
	BACKLIGHT = tinte * 0.42 * (1.0 - 0.7 * grueso);               // el sol atraviesa los bordes
	float flojo = (1.0 - grueso) * (1.0 - grueso);
	EMISSION = adentro * suyo.z * (0.10 + 0.90 * flojo) * (1.0 - 0.55 * arriba) + tinte * 0.10;
	ROUGHNESS = 1.0;
	vec4 d = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(fondo, SCREEN_UV).r, 1.0);
	float cerca = smoothstep(0.0, 1.0, (-d.z / d.w + VERTEX.z) / (talla * 0.17));
	ALPHA = h.a * suyo.x * cerca * se_aclara(length(VERTEX));
}
