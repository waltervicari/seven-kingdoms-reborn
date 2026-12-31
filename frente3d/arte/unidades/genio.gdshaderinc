// El genio: su piel curtida, la seda, el oro, el pelo y la lana, en un solo mapa propio de 2048 (arte/unidades/genio.py), en multitud y con esqueleto.
// CUSTOM0 y CUSTOM1 = huesos y pesos; COLOR = el reino. atlas_color: el alfa es 0,5 en lo común; de ahí a 1 se tiñe del reino, y de ahí a 0 brilla solo.
// atlas_orm: oclusión, rugosidad, y en el azul de 0 a 0,5 cuánto tiene de piel (casi 0,5: fina, y la luz la atraviesa) y de 0,5 a 1 cuánto de metal. El primer hueso
// (aaa_luz) no mueve nada: lo que se corre dice cuánto le brillan los ojos (x), cuánto lo blanquea el polvo (y) y cuánto se deshizo ya (z).
// De cerca, además, el grano más fino de genio_detalle.webp. GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"
#include "../../sombreadores/dios_contra_la_camara.gdshaderinc"
#include "../../sombreadores/ruido_fuego.gdshaderinc"

uniform sampler2D atlas_color : source_color, FILTRO, repeat_disable;
uniform sampler2D atlas_normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D atlas_orm : hint_default_white, FILTRO, repeat_disable;
uniform sampler2D propio : source_color, filter_linear_mipmap, repeat_disable;      // el mismo que atlas_color: lo pide ./sk probar unidades
#ifdef CERCA
uniform sampler2D detalle : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec2 repite = vec2(19.0, 17.0);             // cuántas veces entra en el mapa: en la piel y en la seda
#endif
uniform vec3 mete = vec3(0.24, 0.13, 0.06);         // la luz que se mete por debajo de la piel y ablanda el borde de la sombra
uniform vec3 sangre : source_color = vec3(0.95, 0.42, 0.16);    // de qué color la atraviesa donde es fina
uniform vec3 brillo = vec3(1.4);                    // cuánto brilla, de su color, lo que brilla solo
uniform vec3 se_va : source_color = vec3(0.62, 0.52, 0.40);     // y en qué polvo se deshace

const vec3 PESO_LUZ = vec3(0.3, 0.59, 0.11);
varying flat vec3 reino;
varying flat vec3 luz;
varying vec3 quieto;
varying float de_piel;
varying float fina;
varying float seda;

void vertex() {
	se_deja_ver = dios_se_deja_ver(MODEL_MATRIX, CAMERA_POSITION_WORLD);
	quieto = VERTEX;
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * NORMAL);
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
	reino = COLOR.rgb;
	luz = hueso_mezclado(0.0, INSTANCE_CUSTOM)[3].xyz;
}

void fragment() {
	if (contra_la_camara(FRAGCOORD.xy)) { discard; }
	float orilla = 0.0;
	if (luz.z > 0.003) {                            // se deshace de abajo para arriba, a jirones
		vec2 q = vec2(quieto.x * 5.0 + quieto.z * 3.0, quieto.y * 5.0 - quieto.z * 2.0);
		float n = ruido(q) * 0.5 + ruido(q * 2.7 + 5.0) * 0.32 + ruido(q * 6.5 + 9.0) * 0.18;
		float queda = n * 0.55 + clamp(quieto.y * 0.42 + 0.12, 0.0, 0.85) * 0.75 + 0.06 - luz.z * 1.5;
		if (queda < 0.0) {
			discard;
		}
		orilla = smoothstep(0.10, 0.0, queda);
	}
	vec4 c = texture(atlas_color, UV, -0.5);
	vec3 orm = texture(atlas_orm, UV).rgb;
	float claro = dot(c.rgb, PESO_LUZ), tela = clamp(2.0 * c.a - 1.0, 0.0, 1.0);
	float p = clamp(orm.b * 2.0, 0.0, 1.0) * step(orm.b, 0.56);
	de_piel = smoothstep(0.15, 0.60, p);
	fina = smoothstep(0.84, 0.98, p);
	METALLIC = smoothstep(0.56, 0.95, orm.b);
	seda = tela * smoothstep(0.75, 0.55, orm.g);
	// como en tintes.gdshaderinc: el amarillo es el difícil, y va más oscuro
	vec3 de_tela = mix(mix(reino, vec3(dot(reino, PESO_LUZ)), 0.10), reino * 0.72, smoothstep(0.42, 0.56, dot(reino, PESO_LUZ)));
	vec3 base = mix(c.rgb, de_tela * (0.10 + 1.30 * claro), tela);
	vec2 n = texture(atlas_normal, UV).rg;
	ROUGHNESS = orm.g;
#ifdef CERCA
	vec2 d1 = texture(detalle, UV * repite.x).rg - 0.5, d2 = texture(detalle, UV * repite.y).ba - 0.5;
	n += d1 * 0.42 * de_piel + d2 * 0.55 * seda;
	float hondo = dot(d1, d1) * 9.0 * de_piel;
	base *= 1.0 - 0.45 * hondo;
	ROUGHNESS = clamp(ROUGHNESS + 0.30 * hondo, 0.05, 1.0);
#endif
	ALBEDO = mix(base, se_va, luz.y) * mix(mix(vec3(1.0), vec3(0.70, 0.52, 0.40), de_piel), vec3(1.0), smoothstep(0.0, 0.9, orm.r));
	EMISSION = c.rgb * brillo * clamp(1.0 - 2.0 * c.a, 0.0, 1.0) * (0.55 + 6.0 * luz.x) + se_va * luz.y * 0.35 + vec3(0.45, 1.3, 0.35) * orilla * 1.6;
	NORMAL_MAP = vec3(n, 1.0);
	AO = orm.r;
	AO_LIGHT_AFFECT = 0.40;
}

void light() {
	float nl = dot(NORMAL, LIGHT), nv = max(dot(NORMAL, VIEW), 0.05);
	vec3 w = mete * de_piel;
	DIFFUSE_LIGHT += clamp((vec3(nl) + w) / (1.0 + w), 0.0, 1.0) * ATTENUATION * LIGHT_COLOR / PI;
	// lo que atraviesa la oreja, del otro lado
	DIFFUSE_LIGHT += sangre * fina * smoothstep(0.05, -0.80, nl) * 0.75 * mix(ATTENUATION, 1.0, 0.30) * LIGHT_COLOR / PI;
	if (nl > 0.0) {
		vec3 h = normalize(VIEW + LIGHT);
		float nh = clamp(dot(NORMAL, h), 0.0, 1.0), lh = clamp(dot(LIGHT, h), 0.0, 1.0);
		float a = max(ROUGHNESS * ROUGHNESS, 0.01), a2 = a * a, d = nh * nh * (a2 - 1.0) + 1.0;
		vec3 f0 = mix(vec3(0.032), ALBEDO, METALLIC);
		SPECULAR_LIGHT += a2 / (PI * d * d) * (0.25 / mix(nl * nv, 0.5 * (nl + nv), a)) * (f0 + (1.0 - f0) * pow(1.0 - lh, 5.0)) * nl * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT;
		// la seda se prende en el canto y en el lomo del pliegue
		DIFFUSE_LIGHT += seda * (0.55 * pow(1.0 - nv, 3.0) + 0.40 * pow(nh, 9.0)) * nl * ATTENUATION * LIGHT_COLOR / PI;
	}
}
