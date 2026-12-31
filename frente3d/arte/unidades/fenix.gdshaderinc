// La piel y las plumas del Fénix (arte/unidades/fenix.py). Como dios.gdshaderinc, y además: el fuego de las puntas corre y se come el borde de la pluma, las barbas son tornasoladas, cada
// pluma tiene su tono y su sombra, y al irse arde de afuera para adentro.
// CUSTOM2: rojo, el tono de esa pluma; verde, cuánto cielo ve; azul, qué tan suelta está. «propio»: rojo, cuánto arde; verde, cuánta luz deja pasar; azul, el recorte. orm: el azul no es
// metal, es cuánto tornasol. INSTANCE_CUSTOM.w: cuánto se fue. GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"
#include "../../sombreadores/dios_contra_la_camara.gdshaderinc"
#include "../normandos/tintes.gdshaderinc"
#include "../../sombreadores/ruido_fuego.gdshaderinc"

uniform sampler2D suyo_color : source_color, FILTRO, repeat_enable;      // alfa: la tela del reino, como en los atlas
uniform sampler2D suyo_normal : hint_normal, FILTRO, repeat_enable;
uniform sampler2D suyo_orm : hint_default_white, FILTRO, repeat_enable;
uniform sampler2D propio : hint_default_black, FILTRO, repeat_enable;

varying flat vec3 reino;
varying flat float se_fue;
varying vec3 quieto;                 // dónde está en la pose de modelado
varying vec3 de_la_pluma;            // tono, cielo, suelta
varying float pasa;
varying float tornasol;
varying vec3 brillo;                 // de qué color devuelve la luz

void vertex() {
	se_deja_ver = dios_se_deja_ver(MODEL_MATRIX, CAMERA_POSITION_WORLD);
	quieto = VERTEX;
	de_la_pluma = CUSTOM2.rgb;
	// lo suelto tiembla con el aire: cada pluma a su tiempo. Es poco: lo grande lo mueven los huesos
	float t = TIME * 7.0 + CUSTOM2.r * 40.0 + (VERTEX.x + VERTEX.z) * 9.0;
	VERTEX += NORMAL * (sin(t) + 0.5 * sin(t * 1.73 + 2.0)) * 0.011 * CUSTOM2.b * CUSTOM2.b;
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * NORMAL);
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
	reino = COLOR.rgb;
	se_fue = fract(INSTANCE_CUSTOM.w);
}

// De brasa apagada a oro, según el calor
vec3 lumbre(float k) {
	// cuanto más caliente, más amarillo: un naranja solo, muy prendido, el revelado de la imagen lo vuelve salmón
	vec3 c = mix(vec3(0.16, 0.004, 0.0), vec3(0.74, 0.055, 0.0), smoothstep(0.05, 0.40, k));
	c = mix(c, vec3(1.05, 0.30, 0.004), smoothstep(0.36, 0.68, k));
	return mix(c, vec3(1.35, 0.70, 0.04), smoothstep(0.70, 1.0, k));
}

void fragment() {
	if (contra_la_camara(FRAGCOORD.xy)) { discard; }
	vec4 c = texture(suyo_color, UV, -0.5);
	vec3 orm = texture(suyo_orm, UV).rgb;
	vec3 p = texture(propio, UV, -0.5).rgb;
	float tono = de_la_pluma.r;
	// el fuego de las puntas: lenguas que corren hacia afuera a lo largo de la pluma
	vec2 q = vec2(UV.x * 34.0 - TIME * 1.5 - tono * 23.0, UV.y * 60.0 + tono * 11.0);
	float n = ruido(q) * 0.60 + ruido(q * vec2(2.3, 2.1) - vec2(TIME * 1.7, 0.0)) * 0.40;
	float calor = clamp(p.r * (0.10 + 1.55 * n), 0.0, 1.0);
#ifdef RECORTE
	float lejos = max(textureQueryLod(propio, UV).x, 0.0);
	float forma = p.b * (1.0 + lejos * 0.22);                                    // que de lejos las barbas no se afinen
	forma *= 1.0 - smoothstep(0.62, 1.0, p.r) * smoothstep(0.56, 0.36, n) * 0.85;     // donde arde del todo, el borde se lo comen las llamas
	ALPHA = clamp(forma, 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	ALPHA_ANTIALIASING_EDGE = 0.12;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(propio, 0));
#endif
	// la despedida: el calor sube, y se consume de las puntas al pecho. Adelante del fuego, la pluma se tizna
	float borde = 0.0, tizne = 0.0;
	if (se_fue > 0.002) {
		vec3 d = quieto - vec3(0.0, 0.52, 0.05);
		float hondo = 1.0 - clamp(length(d * vec3(1.0, 1.0, 0.80)) / 1.75, 0.0, 1.0);
		float r = ruido(quieto.xz * 11.0 + quieto.y * 17.0) * 0.6 + ruido(quieto.xz * 37.0 - quieto.y * 29.0) * 0.4;
		float queda = hondo * 0.62 + r * 0.38 + 0.10 - se_fue * 1.16;
		if (queda < 0.0) {
			discard;
		}
		borde = smoothstep(0.10, 0.0, queda) * smoothstep(0.0, 0.06, se_fue);
		tizne = smoothstep(0.30, 0.06, queda) * smoothstep(0.0, 0.10, se_fue);
	}
	vec3 a = pintar(c, vec4(0.5, 0.5, 0.5, 0.45), reino);
	a *= mix(0.74, 1.24, tono);
	a = mix(a, a.rgb * vec3(1.18, 0.94, 0.82), fract(tono * 7.31) - 0.4);                 // y unas más cálidas que otras
	a = max(mix(vec3(dot(a, PESO_LUZ)), a, 1.26), 0.0) * 0.48;
	float cielo = mix(0.42, 1.0, smoothstep(0.05, 0.75, de_la_pluma.g));
	// tornasol: de frente, violeta y azul; de costado, magenta y oro. Va en la luz que devuelve, y apenas en el color
	tornasol = orm.b * (1.0 - tizne);
	float canto = 1.0 - abs(dot(normalize(NORMAL), VIEW));
	float vuelta = canto + 0.22 * (tono - 0.5) + 0.10 * c.g;
	brillo = mix(vec3(0.34, 0.09, 0.85), vec3(0.80, 0.07, 0.26), smoothstep(0.30, 0.66, vuelta));
	brillo = mix(brillo, vec3(1.0, 0.50, 0.12), smoothstep(0.66, 0.95, vuelta));
	a = mix(a, dot(a, PESO_LUZ) * brillo * 2.2, tornasol * 0.20);
	a *= (1.0 - 0.92 * tizne) * (1.0 - 0.94 * smoothstep(0.15, 0.65, p.r));
	ALBEDO = a * mix(0.55, 1.0, cielo);
	NORMAL_MAP = texture(suyo_normal, UV).rgb;
	ROUGHNESS = orm.g;
	METALLIC = 0.0;
	SPECULAR = 0.25;
	AO = max(orm.r * cielo, 0.12);
	AO_LIGHT_AFFECT = 0.45;
	pasa = p.g;
	float late = 0.88 + 0.12 * sin(TIME * 2.6 + tono * 6.28);
	EMISSION = lumbre(calor) * smoothstep(0.03, 0.50, calor) * 1.05 * late * (1.0 - tizne)
			+ a * pow(canto, 3.0) * vec3(1.0, 0.45, 0.20) * 0.35                       // el filo tibio que lo despega del pasto
			+ lumbre(0.45 + 0.6 * n) * (borde * 1.2 + tizne * 0.35 * n)
			+ a * vec3(1.0, 0.42, 0.14) * 1.4 * smoothstep(0.0, 0.25, se_fue);
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	if (LIGHT_IS_DIRECTIONAL) {
		DIFFUSE_LIGHT += max((nl + 0.12) / 1.12, 0.0) * ATTENUATION * LIGHT_COLOR / PI;
		// la que atraviesa la pluma: del otro lado se la ve prendida
		DIFFUSE_LIGHT += pasa * smoothstep(0.05, -0.75, nl) * vec3(2.90, 1.30, 0.95) * mix(ATTENUATION, 1.0, 0.35) * LIGHT_COLOR / PI;
		if (nl > 0.0) {
			vec3 h = normalize(VIEW + LIGHT);
			float nh = clamp(dot(NORMAL, h), 0.0, 1.0), nv = max(dot(NORMAL, VIEW), 0.05), lh = clamp(dot(LIGHT, h), 0.0, 1.0);
			float a = ROUGHNESS * ROUGHNESS, a2 = a * a, d = nh * nh * (a2 - 1.0) + 1.0;
			vec3 f0 = mix(vec3(0.022), brillo * 0.13, tornasol);
			SPECULAR_LIGHT += a2 / (PI * d * d) * 0.25 / mix(nl * nv, 0.5 * (nl + nv), a) * (f0 + (1.0 - f0) * pow(1.0 - lh, 5.0)) * nl * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT;
		}
	} else {                                 // la lumbre que él mismo echa es para lo de alrededor: a él lo alumbra apenas
		DIFFUSE_LIGHT += max(nl + 0.3, 0.0) * 0.12 * ATTENUATION * LIGHT_COLOR / PI;
	}
}
