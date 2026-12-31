// Thor (arte/unidades/thor.py): su mapa propio y, en él, de qué es cada cosa, para que la luz le dé a cada una como le da a eso: la piel la deja pasar un poco y se pone
// roja en el borde de la sombra, el pelo brilla a lo largo de la hebra, el acero y el oro devuelven el cielo, y las runas de Mjölnir laten y se encienden al usar su poder.
// suyo_color, alfa: la tela del reino. propio: rojo, lo que brilla solo; verde, lo que deja pasar la luz; azul, la clase; alfa, el recorte de los mechones.
// CUSTOM0 y CUSTOM1 = huesos y pesos; COLOR = el reino. INSTANCE_CUSTOM.w = cuánto se fue ya. reloj y golpe los pone thor3d.gd: así, en pausa, las runas también se detienen.
// GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"
#include "../../sombreadores/dios_contra_la_camara.gdshaderinc"
#include "../normandos/tintes.gdshaderinc"

uniform sampler2D suyo_color : source_color, FILTRO, repeat_enable;
uniform sampler2D suyo_normal : hint_normal, FILTRO, repeat_enable;
uniform sampler2D suyo_orm : hint_default_white, FILTRO, repeat_enable;
uniform sampler2D propio : hint_default_black, FILTRO, repeat_enable;
uniform vec3 trasluz : source_color = vec3(1.0, 0.62, 0.30);
uniform vec3 polvo : source_color = vec3(0.45, 0.70, 1.0);
uniform float reloj = 0.0;
uniform vec3 golpe = vec3(-10.0, -10.0, 1.0);      // las filas de «atacar_1» y de «morir» en la textura de huesos, y cuántas hay por segundo

varying flat vec3 reino;
varying flat float se_fue;
varying flat float carga;                          // 0 en calma, 1 cuando le cae el rayo
varying vec3 quieto;
varying float cual;                                // la clase, para light()
varying float pasa;
varying float lustre;                              // cuánto brilla la hebra
varying vec3 hebra_;                               // para dónde corre el pelo

float dado(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }

float ruido3(vec3 p) {
	vec3 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(dado(i), dado(i + vec3(1, 0, 0)), f.x), mix(dado(i + vec3(0, 1, 0)), dado(i + vec3(1, 1, 0)), f.x), f.y),
			mix(mix(dado(i + vec3(0, 0, 1)), dado(i + vec3(1, 0, 1)), f.x), mix(dado(i + vec3(0, 1, 1)), dado(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void vertex() {
	se_deja_ver = dios_se_deja_ver(MODEL_MATRIX, CAMERA_POSITION_WORLD);
	quieto = VERTEX;
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * NORMAL);
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
	reino = COLOR.rgb;
	se_fue = fract(INSTANCE_CUSTOM.w);
	float a = (INSTANCE_CUSTOM.x - golpe.x) / golpe.z, b = (INSTANCE_CUSTOM.x - golpe.y) / golpe.z;      // segundos dentro del golpe, y de la despedida
	carga = a >= 0.0 && a < 1.015 ? smoothstep(0.04, 0.25, a) * smoothstep(1.0, 0.50, a) : 0.0;
	se_fue = b >= 0.0 && b < 1.815 ? smoothstep(0.78, 1.28, b) * 0.99 : se_fue;      // recién cuando la nube ya lo tapa
	carga = b >= 0.0 && b < 1.815 ? max(carga, smoothstep(0.1, 0.7, b)) : carga;
}

void fragment() {
	if (contra_la_camara(FRAGCOORD.xy)) { discard; }
	vec4 p = texture(propio, UV);
	cual = p.b;
#ifdef SIN_NUBE
	if (cual > 0.9) {      // el bulto de la nube es para la sombra: la que se ve es thor_nube.gdshader
		discard;
	}
#endif
	vec4 c = texture(suyo_color, UV, -0.5);
	vec3 orm = texture(suyo_orm, UV).rgb;
	float borde = 0.0;
	if (se_fue > 0.002) {
		float r = ruido3(quieto * 13.0) * 0.50 + ruido3(quieto * 41.0) * 0.50;
		float queda = r + 0.12 - se_fue * 1.25;
		if (queda < 0.0) {
			discard;
		}
		borde = smoothstep(0.13, 0.0, queda) * smoothstep(0.0, 0.10, se_fue);
	}
	float pelo = step(abs(cual - 0.4), 0.1), metal = step(abs(cual - 0.6), 0.1), ojo = step(abs(cual - 0.8), 0.1), carne = step(cual, 0.1);
	ALPHA = mix(1.0, p.a, pelo);
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	ALPHA_ANTIALIASING_EDGE = 0.12;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(suyo_color, 0));
	vec3 a = pintar(c, vec4(0.5, 0.5, 0.5, 0.45), reino);
	ALBEDO = a * mix(0.80, 1.0, metal);
	NORMAL_MAP = texture(suyo_normal, UV).rgb;
	ROUGHNESS = orm.g;
	METALLIC = orm.b;
	SPECULAR = mix(0.45, 0.12, pelo);
	AO = max(orm.r, 0.15);
	AO_LIGHT_AFFECT = 0.60;
	pasa = p.g;
	lustre = 1.0 - smoothstep(0.60, 0.75, orm.g);
	if (pelo > 0.5 && !FRONT_FACING) {      // la lámina de un mechón no tiene revés: si no, cada triángulo que se da vuelta cambia de luz
		NORMAL = -NORMAL;
	}
	if (pelo > 0.5) {      // cada manojo con su tono, más hondo abajo y a la sombra; y del cielo no refleja casi nada
		float mancha = ruido3(quieto * vec3(17.0, 5.0, 17.0)) * 0.6 + ruido3(quieto * vec3(41.0, 11.0, 41.0)) * 0.4;
		ALBEDO *= mix(vec3(0.50, 0.42, 0.34), vec3(1.30, 1.12, 0.72), smoothstep(0.25, 0.75, mancha));
		ROUGHNESS = 0.92;
	}
	hebra_ = normalize(TANGENT);
	// las runas laten: una luz que recorre el arma, y algo que tiembla cuando está cargada
	float corre = 0.5 + 0.5 * sin(reloj * 2.1 - quieto.x * 7.0 + quieto.y * 9.0);
	float tiembla = 0.75 + 0.25 * sin(reloj * 47.0 + quieto.x * 30.0) * sin(reloj * 31.0);
	float arma = metal * p.r * (0.02 + 0.24 * corre * corre * corre + 3.4 * carga * tiembla);
	vec3 frio = mix(vec3(0.10, 0.42, 1.0), vec3(0.36, 0.70, 1.0), clamp(arma * 0.25, 0.0, 1.0));
	EMISSION = frio * arma * 1.6 + c.rgb * p.r * ojo * mix(1.1, 5.0, carga) + polvo * borde * 5.0;
	// con el rayo encima, un ribete de luz fría en todo el contorno
	float canto = 1.0 - clamp(dot(normalize(NORMAL), VIEW), 0.0, 1.0);
	EMISSION += vec3(0.30, 0.55, 1.0) * carga * canto * canto * canto * 0.22 * (1.0 - pelo * 0.5);
}

float brillo(float nh, float nl, float nv, float rug) {
	float a = rug * rug, a2 = a * a, d = nh * nh * (a2 - 1.0) + 1.0;
	return a2 / (PI * d * d) * 0.25 / mix(nl * nv, 0.5 * (nl + nv), a);
}

void light() {
	float crudo = dot(NORMAL, LIGHT), nl = max(crudo, 0.0);
	vec3 luz = LIGHT_COLOR / PI;
	vec3 h = normalize(VIEW + LIGHT);
	float nh = clamp(dot(NORMAL, h), 0.0, 1.0), nv = max(dot(NORMAL, VIEW), 0.05), lh = clamp(dot(LIGHT, h), 0.0, 1.0);
	float fresnel = pow(1.0 - lh, 5.0);
	if (cual < 0.1) {                         // piel: el rojo llega más lejos que el azul, y dos brillos, el de la grasa y el del sudor
		vec3 vuelta = vec3(0.17, 0.06, 0.035);
		vec3 d = clamp((vec3(crudo) + vuelta) / ((1.0 + vuelta) * (1.0 + vuelta)), 0.0, 1.0);
		float s = mix(ATTENUATION, 1.0, 0.0);
		DIFFUSE_LIGHT += d * s * luz;
		DIFFUSE_LIGHT += pasa * smoothstep(0.1, -0.8, crudo) * vec3(1.0, 0.22, 0.10) * 0.9 * mix(ATTENUATION, 1.0, 0.2) * luz;
		SPECULAR_LIGHT += (brillo(nh, max(nl, 0.02), nv, ROUGHNESS) * 0.65 + brillo(nh, max(nl, 0.02), nv, ROUGHNESS * 0.70) * 0.18) * (0.030 + 0.97 * fresnel) * nl * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT;
	} else if (cual > 0.3 && cual < 0.5) {    // pelo: la hebra corre con la tangente
		vec3 hebra = normalize(hebra_ + NORMAL * 0.10 * (ALBEDO.r - 0.2));
		float th = dot(hebra, h), sen = sqrt(max(1.0 - th * th, 0.0)), tapa = smoothstep(-0.45, 0.35, crudo);
		float th2 = dot(normalize(hebra + NORMAL * 0.16), h), sen2 = sqrt(max(1.0 - th2 * th2, 0.0));
		DIFFUSE_LIGHT += clamp(crudo * 0.65 + 0.35, 0.0, 1.0) * ATTENUATION * luz;
		DIFFUSE_LIGHT += pasa * smoothstep(0.2, -0.8, crudo) * trasluz * 1.1 * mix(ATTENUATION, 1.0, 0.2) * luz;
		SPECULAR_LIGHT += (pow(sen, 120.0) * vec3(0.012) + pow(sen2, 26.0) * (ALBEDO * 0.13 + 0.002)) * mix(0.25, 1.0, lustre) * tapa * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT;
	} else {
		DIFFUSE_LIGHT += nl * ATTENUATION * luz;
		DIFFUSE_LIGHT += pasa * smoothstep(0.05, -0.75, crudo) * trasluz * 0.9 * mix(ATTENUATION, 1.0, 0.3) * luz;
		vec3 f0 = mix(vec3(0.040), ALBEDO, METALLIC);
		SPECULAR_LIGHT += brillo(nh, max(nl, 0.02), nv, ROUGHNESS) * (f0 + (1.0 - f0) * fresnel) * nl * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT;
	}
}
