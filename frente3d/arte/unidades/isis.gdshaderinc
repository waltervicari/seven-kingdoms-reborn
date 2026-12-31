// El material de Isis (arte/unidades/isis.py): su mapa propio y, en él, de qué es cada cosa, para que la luz le dé a cada una como le da a eso, igual que en
// thor.gdshaderinc. La piel la deja entrar y se pone tibia en el borde de la sombra; el pelo brilla a lo largo de la hebra; la pluma la deja pasar, y su color
// cambia apenas según de dónde se la mire; el oro devuelve el cielo; y el lino, un vello de luz en el canto.
// suyo_color, alfa: la tela del reino. propio: rojo, lo que brilla solo (el disco); verde, lo que deja pasar la luz; azul, la clase; alfa, el recorte de plumas y mechones.
// El hueso aaa_luz no mueve nada: su lugar dice cuánto se enciende (x), y cuánto se deshizo (y). GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"
#include "../../sombreadores/dios_contra_la_camara.gdshaderinc"
#include "../normandos/tintes.gdshaderinc"

uniform sampler2D suyo_color : source_color, FILTRO, repeat_enable;
uniform sampler2D suyo_normal : hint_normal, FILTRO, repeat_enable;
uniform sampler2D suyo_orm : hint_default_white, FILTRO, repeat_enable;
uniform sampler2D propio : hint_default_black, FILTRO, repeat_enable;
uniform vec3 luz_propia : source_color = vec3(1.0, 0.80, 0.42);

const vec3 DISCO = vec3(-0.037, 0.894, 0.024);          // el mismo de poder_isis.gd

varying flat vec3 reino;
varying flat vec2 enciende;
varying vec3 quieto;
varying float cual;                                // la clase, para light()
varying float pasa;
varying float metal_;
varying float rug_;                                // lo pulido de verdad, para la luz del sol: el entorno lo ve más mate
varying vec3 hebra_;                               // para dónde corre el pelo

float dado(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.x + p.y) * p.z);
}

void vertex() {
	se_deja_ver = dios_se_deja_ver(MODEL_MATRIX, CAMERA_POSITION_WORLD);
	quieto = VERTEX;
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	enciende = hueso_mezclado(COLUMNA_LUZ, INSTANCE_CUSTOM)[3].xy;
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * NORMAL);
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
	reino = COLOR.rgb;
}

void fragment() {
	if (contra_la_camara(FRAGCOORD.xy)) { discard; }
	vec4 p = texture(propio, UV);
	float grano = 1.0;
	if (enciende.y > 0.0) {
		grano = dado(floor(quieto * 30.0)) * 0.75 + 0.25 * dado(floor(quieto * 80.0));
		if (grano < enciende.y) {
			discard;
		}
	}
	cual = p.b;
	float cerca_ = clamp(1.7 - length(fwidth(UV)) * 160.0, 0.0, 1.0);      // de lejos el recorte se achica en los mapas chicos: se lo compensa
	ALPHA = p.a;
	ALPHA_SCISSOR_THRESHOLD = mix(0.26, 0.42, cerca_);
	ALPHA_ANTIALIASING_EDGE = 0.14;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(suyo_color, 0));
	float carne = step(cual, 0.1), tela = step(abs(cual - 0.2), 0.1), pelo = step(abs(cual - 0.4), 0.1), ojo = step(abs(cual - 0.8), 0.1), pluma = step(0.9, cual);
	vec4 c = texture(suyo_color, UV, NITIDO);
	vec3 orm = texture(suyo_orm, UV).rgb;
	vec3 a = pintar(c, vec4(0.5, 0.5, 0.5, 0.45), reino);
	a = max(mix(vec3(dot(a, PESO_LUZ)), a, mix(1.0, VIVO, pluma)), vec3(0.0));      // de lejos los colores chicos, juntos, se vuelven grises
	vec3 n = texture(suyo_normal, UV).rgb;
	NORMAL_MAP = n;
	if (!FRONT_FACING) {                  // una lámina no tiene revés; y el de la pluma es más claro y apagado, el de la falda queda en sombra
		NORMAL = -NORMAL;
		a = mix(a, mix(vec3(dot(a, PESO_LUZ)) * vec3(1.02, 0.98, 0.90), a, 0.86) * 0.92, pluma);
		a *= mix(1.0, 0.62, tela);
	}
	vec3 nn = normalize(NORMAL + TANGENT * (n.x * 2.0 - 1.0) * 0.8 + BINORMAL * (n.y * 2.0 - 1.0) * 0.8);
	float cara = clamp(dot(nn, VIEW), 0.0, 1.0);
	float canto = pow(1.0 - clamp(abs(dot(normalize(NORMAL), VIEW)), 0.0, 1.0), 3.5);
	// el tornasol: la misma pluma va del azul al verde, y al violeta en el canto
	vec3 gira = mix(vec3(0.88, 1.10, 1.02), vec3(0.94, 1.02, 1.03), smoothstep(0.25, 0.95, cara));
	a *= mix(vec3(1.0), gira, pluma * 0.55 * smoothstep(0.02, 0.16, a.b));
	float metal = orm.b;
	float o = max(orm.r, 0.18);
	a *= mix(vec3(1.0), vec3(0.95, 0.83, 0.62), tela * step(0.4, c.a));      // el lino dorado, al sol, se lavaba
	a *= mix(vec3(1.0), vec3(0.92, 0.81, 0.70), carne);      // y la piel se iba a blanco
	// de lejos, el kohl, las pestañas y la sombra del pelo se juntaban en un antifaz negro: lo oscuro de la piel no baja de ahí
	a = mix(a, max(a, vec3(0.30, 0.165, 0.10)), carne * (1.0 - cerca_) * 0.80);
	ALBEDO = a * mix(1.0, 0.80, pluma);
	rug_ = orm.g;
	metal_ = metal;
	// el corpiño, en partida, espejaba las piedras de atrás y parecía de vidrio: el oro es gastado, y lo de alrededor apenas se le nota
	ROUGHNESS = mix(max(orm.g, 0.72 * step(0.3, metal)), 0.86, pelo);
	METALLIC = metal * 0.45;
	SPECULAR = mix(0.45, 0.10, max(pelo, pluma));
	AO = o;
	AO_LIGHT_AFFECT = mix(0.50, 0.70, carne);      // la piel, en partida, quedaba chata: la sombra de la barbilla, las mangas y el pelo cuenta más
	pasa = p.g;
	hebra_ = normalize(TANGENT);
	// el oro, a la sombra, se volvía marrón: refleja además un cielo de dibujo, claro arriba, tierra tibia abajo y una franja en el horizonte
	vec3 r = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, nn), 0.0)).xyz;
	vec3 aire = mix(vec3(0.26, 0.17, 0.08), vec3(0.90, 0.90, 0.86), smoothstep(-0.35, 0.65, r.y)) + vec3(0.50, 0.40, 0.24) * exp(-pow((r.y - 0.12) / 0.16, 2.0));
	vec3 brillo_ = aire * a * metal * 0.24 * o * (1.0 - 0.6 * orm.g);
	// lo que le toca de su propio disco
	vec3 al_disco = DISCO - quieto;
	float sol = 0.10 / (0.10 + dot(al_disco, al_disco)) * (0.45 + 0.55 * cara) * o;
	vec3 luz = brillo_ + a * vec3(1.0, 0.72, 0.42) * sol * (0.10 + mix(0.42, 0.12, carne) * enciende.x);
	// el pelo: una franja azulada que corre a lo ancho de las hebras, como si la alumbrara el cielo. En partida el sol pega de arriba y sin esto era una mancha negra
	if (pelo > 0.5) {
		float hb = dot(normalize(hebra_ + nn * (0.35 * c.b - 0.06)), normalize(VIEW + (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz * 0.9));
		float se = sqrt(max(1.0 - hb * hb, 0.0));
		luz += (vec3(0.030, 0.045, 0.095) * pow(se, 26.0) + vec3(0.010, 0.015, 0.034) * pow(se, 5.0)) * smoothstep(0.004, 0.05, a.b) * o * cara;
	}
	// un velo de luz en el contorno, que la despega del fondo: en la piel casi nada
	luz += a * luz_propia * canto * (0.12 * carne + 0.10 * tela + 0.18 * pluma + 0.10 * pelo) + luz_propia * enciende.x * (canto * mix(0.20, 0.06, carne) + pluma * 0.16 * a.r + metal * 0.12 * a.r);
	if (ojo > 0.5 && p.r > 0.5) {         // el disco: el fuego y su cerco vienen dibujados; acá se encienden
		float adentro = 1.0 - smoothstep(0.78, 0.86, length(quieto.xy - DISCO.xy) / 0.083);
		// es oro abombado: lo dibujan la luz y el cielo, y una luz suya, suave, que nace del medio y se apaga hacia el canto. Con el poder, se enciende entero
		float bulto = pow(cara, 1.6);
		a *= vec3(1.0, 0.86, 0.56);
		ALBEDO = a;
		ROUGHNESS = 0.34;
		luz = a * mix(0.26, 0.26 + 0.42 * bulto, adentro) * (1.0 + 1.3 * (1.0 - cerca_)) + aire * a * mix(0.22, 0.34, adentro) * o + c.rgb * enciende.x * mix(0.25, 1.75, adentro);
	}
	if (ojo > 0.5 && p.r < 0.5) {         // el ojo, húmedo: el cielo arriba, y el destello, que viene dibujado para que no se pierda de lejos
		luz += vec3(0.75, 0.82, 0.90) * 0.03 * smoothstep(0.1, 0.9, r.y) + vec3(1.0, 0.97, 0.90) * 0.95 * smoothstep(0.03, 0.26, p.r);
	}
	float quema = enciende.y > 0.0 ? smoothstep(0.22, 0.0, grano - enciende.y) : 0.0;
	EMISSION = luz + luz_propia * quema * 2.4;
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
	// el borde blando de las sombras viene punteado: de cerca parecía un tejido sobre la piel. Se promedia con los tres puntos vecinos; y donde la luz ya pega de
	// refilón, la sombra propia no decide nada (era lo que salpicaba el cuello, la palma y el arranque del ala)
	float at = ATTENUATION;
	if (LIGHT_IS_DIRECTIONAL) {
		vec2 par = 0.5 - mod(floor(FRAGCOORD.xy), 2.0);
		at = clamp(at + par.x * dFdx(at) + par.y * dFdy(at), 0.0, 1.0);
		at = smoothstep(0.06, 0.80, at);
		at = mix(0.45, at, smoothstep(-0.05, 0.42, crudo));
	}
	if (cual < 0.1) at = mix(0.30, 1.0, at);   // en la piel la sombra es más blanda
	if (cual < 0.1) {                         // piel: el rojo llega más lejos que el azul, y dos brillos, el parejo de la piel y el del aceite
		vec3 vuelta = vec3(0.30, 0.13, 0.08);
		vec3 d = clamp((vec3(crudo) + vuelta) / ((1.0 + vuelta) * (1.0 + vuelta)), 0.0, 1.0);
		DIFFUSE_LIGHT += d * at * luz;
		DIFFUSE_LIGHT += pasa * smoothstep(0.1, -0.8, crudo) * vec3(1.0, 0.40, 0.24) * 0.6 * mix(at, 1.0, 0.2) * luz;
		SPECULAR_LIGHT += (brillo(nh, max(nl, 0.02), nv, ROUGHNESS) * 0.75 + brillo(nh, max(nl, 0.02), nv, ROUGHNESS * 0.62) * 0.30) * (0.030 + 0.97 * fresnel) * nl * at * LIGHT_COLOR * SPECULAR_AMOUNT;
	} else if (cual > 0.3 && cual < 0.5) {    // pelo: la hebra corre con la tangente
		vec3 hebra = normalize(hebra_ + NORMAL * 0.12 * (ALBEDO.b - 0.1));
		float th = dot(hebra, h), sen = sqrt(max(1.0 - th * th, 0.0)), tapa = smoothstep(-0.45, 0.35, crudo);
		float th2 = dot(normalize(hebra + NORMAL * 0.16), h), sen2 = sqrt(max(1.0 - th2 * th2, 0.0));
		DIFFUSE_LIGHT += clamp(crudo * 0.65 + 0.35, 0.0, 1.0) * at * luz;
		SPECULAR_LIGHT += (pow(sen, 110.0) * vec3(0.014, 0.017, 0.024) + pow(sen2, 26.0) * vec3(0.0010, 0.0016, 0.0034)) * smoothstep(0.001, 0.030, ALBEDO.b) * 1.4 * tapa * at * LIGHT_COLOR * SPECULAR_AMOUNT;
	} else {
		float pluma = step(0.9, cual), tela = step(cual, 0.3);
		float da = mix(nl, clamp((crudo + 0.22) / 1.4884, 0.0, 1.0), max(pluma, tela));
		DIFFUSE_LIGHT += da * (1.0 - 0.55 * metal_) * at * luz;
		DIFFUSE_LIGHT += pasa * smoothstep(0.05, -0.75, crudo) * vec3(1.0, 0.90, 0.66) * 0.95 * mix(at, 1.0, 0.3) * luz;
		DIFFUSE_LIGHT += tela * pow(1.0 - nv, 4.0) * 0.35 * nl * at * luz;
		vec3 f0 = mix(vec3(0.040), ALBEDO, metal_);
		SPECULAR_LIGHT += brillo(nh, max(nl, 0.02), nv, rug_) * (f0 + (1.0 - f0) * fresnel) * nl * at * LIGHT_COLOR * mix(1.0, SPECULAR_AMOUNT, max(pluma, tela)) * mix(1.0, 0.45, pluma);
	}
}
