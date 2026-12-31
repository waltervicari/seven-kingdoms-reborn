// El dragón de los normandos (arte/unidades/dragon.py). Sale de dios.gdshaderinc, con lo que le hace falta a él: el fuego que le sube por el cuello, la tela del ala que deja
// pasar el sol con sus venas y sus tajos, y la luz rasante de las escamas. CUSTOM0 y CUSTOM1 = huesos y pesos; COLOR = el reino. INSTANCE_CUSTOM.w = cuánto se fue ya.
// Cuánto fuego tiene adentro lo dice el esqueleto: es lo que está corrido el hueso «a_fuego», la primera columna, que no mueve ningún vértice.
// GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"
#include "../../sombreadores/dios_contra_la_camara.gdshaderinc"
#include "../normandos/tintes.gdshaderinc"

uniform sampler2D suyo_color : source_color, FILTRO, repeat_enable;      // alfa: lo que va del color del reino
uniform sampler2D suyo_normal : hint_normal, FILTRO, repeat_enable;
uniform sampler2D suyo_orm : hint_default_white, FILTRO, repeat_enable;
uniform sampler2D propio : hint_default_black, filter_linear_mipmap, repeat_enable;      // rojo: hasta la mitad, por dónde se le ve el fuego; de ahí para arriba, brilla siempre. Verde, deja pasar la luz. Azul, el recorte

const vec3 BRASA = vec3(1.0, 0.17, 0.012);
const vec3 LLAMA = vec3(1.0, 0.34, 0.035);
const vec3 TRASLUZ = vec3(1.0, 0.40, 0.12);

varying flat vec3 reino;
varying flat float se_fue;
varying flat float ardor;
varying vec3 quieto;                                                     // dónde está en la pose de modelado: x, alto y, para adelante z
varying float pasa;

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
	// respira: se le hincha el costillar. Y la tela del ala, lejos de los huesos, ondea con el aire
	vec3 al_pecho = (VERTEX - vec3(0.0, 0.42, 0.16)) * vec3(1.0, 1.0, 0.75);
	float tela = textureLod(propio, UV, 2.0).g;
	VERTEX += NORMAL * (0.011 * sin(TIME * 2.1 + COLOR.a * 6.28) * exp(-dot(al_pecho, al_pecho) * 14.0)
			+ 0.013 * tela * tela * (sin(TIME * 8.3 + VERTEX.x * 7.0 - VERTEX.z * 9.0) + 0.6 * sin(TIME * 13.1 - VERTEX.x * 11.0 + VERTEX.z * 5.0 + COLOR.a * 40.0)));
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * NORMAL);
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
	reino = COLOR.rgb;
	se_fue = fract(INSTANCE_CUSTOM.w);
	ardor = length(hueso_mezclado(0.0, INSTANCE_CUSTOM)[3].xyz);
}

void fragment() {
	if (contra_la_camara(FRAGCOORD.xy)) { discard; }
	vec4 c = texture(suyo_color, UV, -0.7);
	vec3 orm = texture(suyo_orm, UV).rgb;
	vec3 p = texture(propio, UV).rgb;
	float borde = 0.0, filo = 0.0;
	if (se_fue > 0.002) {
		// de las puntas para adentro: primero las alas y la cola, al final el pecho
		float r = ruido3(quieto * 9.0) * 0.50 + ruido3(quieto * 37.0) * 0.50, adentro = 1.0 - clamp(length(quieto - vec3(0.0, 0.45, 0.1)) / 2.1, 0.0, 1.0);
		float queda = r * 0.62 + adentro * 0.50 - se_fue * 1.16;
		if (queda < 0.0) {
			discard;
		}
		borde = smoothstep(0.24, 0.05, queda);
		filo = smoothstep(0.055, 0.0, queda);
	}
	ALPHA = p.b;
	ALPHA_SCISSOR_THRESHOLD = 0.45;
	ALPHA_ANTIALIASING_EDGE = 0.10;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(suyo_color, 0));
	vec3 a = pintar(c, vec4(0.5, 0.5, 0.5, 0.45), reino);
	float suyo = clamp(1.0 - 2.0 * c.a, 0.0, 1.0);                         // lo del reino, más vivo: de lejos es lo que dice de quién es
	a = max(mix(vec3(dot(a, PESO_LUZ)), a, mix(1.16, 1.40, suyo)), 0.0) * mix(0.16, 0.50, smoothstep(0.10, 0.95, orm.r));      // con el sol de la partida, si no, se lava; y lo hondo se lee también de lejos
	a = pow(a, vec3(1.16)) * mix(1.20, 1.75, suyo) * mix(1.0, 0.74, p.g);      // la tela del ala, cuero oscuro: lo encendido lo pone el sol cuando la atraviesa
	// de lejos lo del reino se mezcla con el cuero que tiene al lado: se lo junta y se lo aviva, que a 60 casilleros todavía diga de quién es
	a = mix(a, reino * (0.20 + 1.05 * dot(c.rgb, PESO_LUZ)), smoothstep(0.10, 0.45, suyo) * 0.85 * smoothstep(15.0, 42.0, -VERTEX.z));
	ALBEDO = mix(a, a * vec3(0.10, 0.07, 0.06), borde);                  // lo que se deshace, se carboniza primero
	NORMAL_MAP = texture(suyo_normal, UV).rgb;
	NORMAL_MAP_DEPTH = 1.15;
	ROUGHNESS = orm.g;
	METALLIC = orm.b;
	SPECULAR = 0.5;
	AO = max(orm.r, 0.12);
	AO_LIGHT_AFFECT = 0.60;
	pasa = p.g;
	// el fuego: siempre un rescoldo; cuando junta aire, sube del pecho a la boca
	float siempre = smoothstep(0.52, 0.98, p.r), grieta = min(p.r * 2.0, 1.0) * (1.0 - step(0.52, p.r));
	float sube = smoothstep(-0.05, 0.25, ardor * 1.75 - clamp((quieto.z - 0.15) / 1.15, 0.0, 1.0));
	float late = 0.80 + 0.20 * ruido3(quieto * 7.0 + vec3(0.0, TIME * 1.3, -TIME * 2.6));
	float k = grieta * (0.045 + 0.02 * sin(TIME * 1.6) + 1.25 * sube * smoothstep(0.04, 0.30, ardor)) * late;
	// la boca: más caliente hacia la garganta, y los pliegues de la carne quedan oscuros
	k *= mix(0.16, 1.0, smoothstep(1.46, 1.10, quieto.z)) * mix(0.35, 1.0, smoothstep(0.25, 0.85, orm.r)) * mix(0.45, 1.25, smoothstep(0.05, 0.45, c.r));
	EMISSION = mix(BRASA, LLAMA, clamp(k * 0.55, 0.0, 1.0)) * k * 1.9 + c.rgb * siempre * (2.6 + 1.2 * ardor) + mix(vec3(0.55, 0.012, 0.0), vec3(1.6, 0.34, 0.012), filo) * (filo * 1.5 + 0.16 * borde);
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	DIFFUSE_LIGHT += max(nl, 0.0) * ATTENUATION * LIGHT_COLOR / PI;
	// la luz que atraviesa la tela del ala: del otro lado se la ve prendida, y las venas quedan oscuras. Más de frente al sol, más
	float detras = pasa * pasa * smoothstep(0.10, -0.70, nl) * (0.55 + 0.75 * pow(clamp(dot(VIEW, -LIGHT) * 0.5 + 0.5, 0.0, 1.0), 2.0));
	DIFFUSE_LIGHT += detras * TRASLUZ * 2.1 * mix(ATTENUATION, 1.0, 0.35) * LIGHT_COLOR / PI;
	if (nl > 0.0) {
		vec3 h = normalize(VIEW + LIGHT);
		float nh = clamp(dot(NORMAL, h), 0.0, 1.0), nv = max(dot(NORMAL, VIEW), 0.05), lh = clamp(dot(LIGHT, h), 0.0, 1.0);
		float a = ROUGHNESS * ROUGHNESS, a2 = a * a, d = nh * nh * (a2 - 1.0) + 1.0;
		vec3 f0 = mix(vec3(0.045), ALBEDO, METALLIC);
		SPECULAR_LIGHT += a2 / (PI * d * d) * 0.25 / mix(nl * nv, 0.5 * (nl + nv), a) * (f0 + (1.0 - f0) * pow(1.0 - lh, 5.0)) * nl * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT;
	}
}
