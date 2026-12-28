// El pelo y la barba: mechones con recorte de transparencia, que el MSAA suaviza (alpha to coverage), y el brillo corrido a lo largo de la hebra que
// tiene el pelo de verdad. Se dibuja con lo opaco: no hay que ordenarlo y hace sombra. 7k-moderno. GPL-3.0-or-later.
#include "personas.gdshaderinc"
#ifdef PUDRE
#include "../restos/pudrir.gdshaderinc"
#endif

#ifndef CONTRASTE
#define CONTRASTE 1.5            // entre lo hondo y lo alto de un mechón
#endif

uniform sampler2D tex_color : hint_default_white, FILTRO, repeat_enable;      // luz de la hebra, mechón, si es una cana, recorte
uniform sampler2D tex_normal : hint_normal, FILTRO, repeat_enable;
uniform vec3 pelos[12];                                                        // cuatro de cada persona
uniform float corte = 0.45;

varying flat vec3 color_pelo;
varying vec3 hebra;

void vertex() {
	if (sobra(floor(UV2.x * 8.0 + 0.5), COLOR.a)) {
		VERTEX = vec3(0.0);
	} else {
#ifdef PUDRE
		vec3 antes = VERTEX;
#endif
		mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
		VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
		NORMAL = normalize(mat3(m) * NORMAL);
		TANGENT = normalize(mat3(m) * TANGENT);
		BINORMAL = normalize(mat3(m) * BINORMAL);
#ifdef PUDRE
		PUDRIR_VERTICE(antes, COLOR.a)
#endif
		tapado = UV2.y;
		float p = azar(COLOR.a, 7.0);
		color_pelo = pelos[cara_de(COLOR.a) * 4 + (p < 0.35 ? 0 : p < 0.62 ? 1 : p < 0.86 ? 2 : 3)];
	}
}

void fragment() {
	vec4 t = texture(tex_color, UV, NITIDEZ);
	ALBEDO = mix(color_pelo, vec3(0.27, 0.26, 0.24), t.b) * (1.0 + mix(3.0, CONTRASTE, max(smoothstep(0.012, 0.06, color_pelo.g), smoothstep(0.05, 0.35, t.b))) * (t.r - 0.5)) * mix(0.82, 1.0, tapado);           // con más, cada mechón de la coronilla es un parche; en el negro hace falta, o las trenzas parecen un casco
	if (!FRONT_FACING) {                       // sus normales miran siempre para afuera de la cabeza (pelo_juego.bien_peinado): si Godot las da vuelta, el pelo sale negro
		NORMAL = -NORMAL;
	}
	NORMAL_MAP = texture(tex_normal, UV).rgb;
	NORMAL_MAP_DEPTH = 1.2;
	hebra = normalize(BINORMAL + NORMAL * (t.g - 0.5) * 0.25);
	ROUGHNESS = 0.70;
	AO = tapado;
	AO_LIGHT_AFFECT = 0.15;
	// casi sin el reflejo del cielo, que al pelo negro lo deja gris; y lo hondo del mechón no brilla: en un pelo negro el dibujo de las trenzas se ve por el brillo, no por el color
	SPECULAR = 0.12 * clamp(1.0 + 2.6 * (t.r - 0.55), 0.05, 2.0);
	ALPHA = t.a;
#ifdef PUDRE
	PUDRIR
#endif
	ALPHA_SCISSOR_THRESHOLD = corte;
	ALPHA_ANTIALIASING_EDGE = 0.05;            // se le suma al corte
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(tex_color, 0));
}

float lustre(vec3 t, vec3 h, float fino) {
	float th = dot(t, h);
	return smoothstep(-1.0, 0.0, th) * pow(sqrt(max(1.0 - th * th, 0.0)), fino);
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	float dif = clamp((nl + 0.35) / 1.82, 0.0, 1.0);
	DIFFUSE_LIGHT += dif * ATTENUATION * LIGHT_COLOR / PI;
	vec3 h = normalize(LIGHT + VIEW);
	vec3 b = lustre(normalize(hebra + NORMAL * 0.10), h, 60.0) * vec3(0.010) + lustre(normalize(hebra - NORMAL * 0.12), h, 14.0) * color_pelo * 0.45;
	SPECULAR_LIGHT += b * clamp(nl * 1.6 + 0.25, 0.0, 1.0) * ATTENUATION * LIGHT_COLOR / PI * SPECULAR_AMOUNT * 3.5;
}
