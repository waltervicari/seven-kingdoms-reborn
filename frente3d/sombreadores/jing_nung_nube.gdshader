// Las nubes y el humo de Jing Nung: un cuadro de los simulados por arte/unidades/jing_nung_efectos.py, de cara a la cámara, que trae guardada la luz que le llega de cada uno
// de los seis lados. Así lo alumbran el sol que haya y las luces de su propio fuego, sin volumen de verdad.
// COLOR: de qué color es, y en el alfa cuánto está girado, en vueltas. INSTANCE_CUSTOM: x qué cuadro (con decimales, entre uno y el siguiente); y cuánto tapa; z cuánto arde; w cuánto deja pasar.
// guiones/jing_nung3d.gd las pone, de atrás para adelante. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, specular_disabled;

#include "cerca_de_la_camara.gdshaderinc"
uniform sampler2D lados : filter_linear_mipmap, repeat_disable;
uniform sampler2D calor : filter_linear_mipmap, repeat_disable;
uniform sampler2D fondo : hint_depth_texture, filter_nearest, repeat_disable;

varying flat vec4 suyo;
varying flat vec3 tinte;
varying flat vec2 gira;
varying vec3 mas;                // derecha, arriba, adelante
varying vec3 menos;              // izquierda, abajo, atrás

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = COLOR.rgb * COLOR.rgb;
	gira = vec2(cos(COLOR.a * TAU), sin(COLOR.a * TAU));
	vec2 p = VERTEX.xy * vec2(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz));
	VERTEX = vec3(p.x * gira.x - p.y * gira.y, p.x * gira.y + p.y * gira.x, 0.0);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

vec2 del_cuadro(vec2 uv, float k) {
	return (vec2(mod(k, 8.0), floor(k / 8.0)) + clamp(uv, 0.004, 0.996)) / 8.0;
}

void fragment() {
	float k = floor(suyo.x), f = suyo.x - k;
	vec2 a = del_cuadro(UV, k), b = del_cuadro(UV, min(k + 1.0, 63.0));
	vec2 dx = dFdx(UV) / 8.0, dy = dFdy(UV) / 8.0;
	vec4 l = textureGrad(lados, a, dx, dy);
	if (f > 0.01) {
		l = mix(l, textureGrad(lados, b, dx, dy), f);
	}
	if (l.a * suyo.y < 0.012) {      // las esquinas vacías del cartel: ni se alumbran
		discard;
	}
	vec4 c = textureGrad(calor, a, dx, dy);
	if (f > 0.01) {
		c = mix(c, textureGrad(calor, b, dx, dy), f);
	}
	mas = vec3(l.r, l.b, c.g);
	menos = vec3(l.g, c.r, c.a);
	// donde toca el suelo o el cuerpo no se corta: se desvanece
	vec4 q = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(fondo, SCREEN_UV).r, 1.0);
	float lejos = VERTEX.z - q.z / q.w;
	float tapa = l.a * suyo.y * smoothstep(0.0, 0.30, lejos) * se_aclara(length(VERTEX));
	float medio = dot(mas + menos, vec3(0.1667));
	AO = clamp(medio * medio * 2.2, 0.05, 1.0);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz + vec3(0.0, 0.0, 0.6));
	ROUGHNESS = 1.0;
	// lo que arde: de bordó a oro y a marfil
	float bulto = smoothstep(suyo.z > 0.0 ? 0.46 : 0.30, suyo.z > 0.0 ? 0.97 : 0.85, c.g * 0.55 + l.b * 0.45);
	float t = -log(max(1.0 - c.b, 0.004)) * 0.42 * suyo.z * mix(1.5, 0.50, bulto);      // el mapa lo guarda apretado. Más por los huecos; lo de afuera ya se enfría
	vec3 fuego = vec3(0.30, 0.012, 0.0005) * smoothstep(0.05, 0.28, t) + vec3(1.0, 0.20, 0.004) * smoothstep(0.22, 0.58, t) + vec3(0.9, 0.72, 0.10) * smoothstep(0.55, 1.05, t) + vec3(0.6, 0.6, 0.45) * smoothstep(1.0, 1.5, t);
	ALBEDO = tinte * mix(suyo.z > 0.0 ? 0.22 : 0.45, 1.12, bulto) * (1.0 - 0.85 * smoothstep(0.05, 0.4, t));      // lo que arde no refleja
	ALPHA = clamp(tapa * (1.0 + 1.8 * smoothstep(0.08, 0.6, t)), 0.0, 1.0);
	EMISSION = fuego * step(0.001, t) + tinte * suyo.w * medio;
}

void light() {
	vec3 d = LIGHT;
	d.xy = vec2(d.x * gira.x + d.y * gira.y, -d.x * gira.y + d.y * gira.x);
	vec3 q = d * d;
	float k = dot(q, mix(menos, mas, step(vec3(0.0), d)));
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * k * k * (LIGHT_IS_DIRECTIONAL ? 0.25 : 0.010);
}
