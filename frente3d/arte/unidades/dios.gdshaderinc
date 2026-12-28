// Los dioses esculpidos (arte/unidades/cielo.py): su mapa propio y nada más, en multitud y con esqueleto. CUSTOM0 y CUSTOM1 = huesos y pesos; COLOR = el reino.
// La V viene corrida seis enteros, que acá no cambia nada. INSTANCE_CUSTOM.w = cuánto se fue ya, de 0 a 1: se deshace en brasas del color de «polvo».
// GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"
#include "../normandos/tintes.gdshaderinc"

uniform sampler2D suyo_color : source_color, FILTRO, repeat_enable;      // alfa: la tela del reino, como en los atlas
uniform sampler2D suyo_normal : hint_normal, FILTRO, repeat_enable;
uniform sampler2D suyo_orm : hint_default_white, FILTRO, repeat_enable;
uniform sampler2D propio : hint_default_black, filter_linear_mipmap, repeat_enable;      // rojo, brilla solo; verde, deja pasar la luz; azul, el recorte
uniform vec3 brasa : source_color = vec3(1.0, 0.36, 0.06);               // de qué color brilla
uniform float cuanto_brilla = 2.2;
uniform float brasa_propia : hint_range(0.0, 1.0) = 0.0;                 // 1: brilla del color que tiene pintado, y no del de la brasa
uniform vec3 trasluz : source_color = vec3(1.0, 0.62, 0.30);             // de qué color se ve la luz que lo atraviesa
uniform vec3 polvo : source_color = vec3(1.0, 0.50, 0.14);

varying flat vec3 reino;
varying flat float se_fue;
varying vec3 quieto;                                                     // dónde está en la pose de modelado
varying float pasa;

float dado(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }

float ruido3(vec3 p) {
	vec3 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(dado(i), dado(i + vec3(1, 0, 0)), f.x), mix(dado(i + vec3(0, 1, 0)), dado(i + vec3(1, 1, 0)), f.x), f.y),
			mix(mix(dado(i + vec3(0, 0, 1)), dado(i + vec3(1, 0, 1)), f.x), mix(dado(i + vec3(0, 1, 1)), dado(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void vertex() {
	quieto = VERTEX;
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * NORMAL);
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
	reino = COLOR.rgb;
	se_fue = fract(INSTANCE_CUSTOM.w);
}

void fragment() {
	vec4 c = texture(suyo_color, UV, -0.6);
	vec3 orm = texture(suyo_orm, UV).rgb;
	vec3 p = texture(propio, UV).rgb;
	float borde = 0.0;
	if (se_fue > 0.002) {
		float r = ruido3(quieto * 13.0) * 0.50 + ruido3(quieto * 41.0) * 0.50;
		float queda = r + 0.12 - se_fue * 1.25;
		if (queda < 0.0) {
			discard;
		}
		borde = smoothstep(0.13, 0.0, queda) * smoothstep(0.0, 0.10, se_fue);
	}
#ifdef RECORTE
	ALPHA = p.b;
	ALPHA_SCISSOR_THRESHOLD = 0.40;
	ALPHA_ANTIALIASING_EDGE = 0.10;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(suyo_color, 0));
#endif
	vec3 a = pintar(c, vec4(0.5, 0.5, 0.5, 0.45), reino);
	ALBEDO = max(mix(vec3(dot(a, PESO_LUZ)), a, 1.12), 0.0) * 0.72;      // con el sol de la partida, si no, se lavan
	NORMAL_MAP = texture(suyo_normal, UV).rgb;
	ROUGHNESS = orm.g;
	METALLIC = orm.b;
	SPECULAR = 0.42;
	AO = max(orm.r, 0.20);
	AO_LIGHT_AFFECT = 0.55;
	pasa = p.g;
	EMISSION = mix(brasa, c.rgb, brasa_propia) * p.r * cuanto_brilla + polvo * borde * 5.0;
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	DIFFUSE_LIGHT += max(nl, 0.0) * ATTENUATION * LIGHT_COLOR / PI;
	// la luz que atraviesa la tela del ala o la pluma: del otro lado se la ve prendida
	float detras = pasa * smoothstep(0.05, -0.75, nl) * 0.75;
	DIFFUSE_LIGHT += detras * trasluz * 1.7 * mix(ATTENUATION, 1.0, 0.35) * LIGHT_COLOR / PI;
	if (nl > 0.0) {
		vec3 h = normalize(VIEW + LIGHT);
		float nh = clamp(dot(NORMAL, h), 0.0, 1.0), nv = max(dot(NORMAL, VIEW), 0.05), lh = clamp(dot(LIGHT, h), 0.0, 1.0);
		float a = ROUGHNESS * ROUGHNESS, a2 = a * a, d = nh * nh * (a2 - 1.0) + 1.0;
		vec3 f0 = mix(vec3(0.034), ALBEDO, METALLIC);
		SPECULAR_LIGHT += a2 / (PI * d * d) * 0.25 / mix(nl * nv, 0.5 * (nl + nv), a) * (f0 + (1.0 - f0) * pow(1.0 - lh, 5.0)) * nl * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT;
	}
}
