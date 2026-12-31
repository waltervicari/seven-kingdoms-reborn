// uNkulunkulu: piel aceitada, pelo de verdad, cuero, vidrio, bronce y plantas en un solo mapa propio, en multitud y con esqueleto. Lo hace arte/unidades/unkulunkulu.py.
// CUSTOM0 y CUSTOM1 = huesos y pesos; COLOR = el reino. CUSTOM2: x, a qué altura del pelo está (0, la piel); y, el tono; z, qué es: hasta 0,4 cuánto pelo tiene, 0,6 una
// hoja, 1 un mechón recortado. UV2, el lugar en la textura del pelo: rojo, hasta dónde llega cada pelo; verde, su tono; azul, cuatro mechones con la raíz abajo.
// atlas_color y atlas_orm, como en carne.gdshaderinc. El hueso aaa_luz no mueve nada: lo que se corre dice cuánto brilla (x), cuánto se blanquea (y) y cuánto se deshizo (-z).
// La luz de su lámina, que le cae de arriba, la pone este material: no hace falta ninguna lámpara. Nada se mueve por su cuenta: en pausa, todo quieto.
// GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"
#include "../../sombreadores/dios_contra_la_camara.gdshaderinc"
#include "../../sombreadores/ruido_fuego.gdshaderinc"

uniform sampler2D atlas_color : source_color, FILTRO, repeat_disable;
uniform sampler2D atlas_normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D atlas_orm : hint_default_white, FILTRO, repeat_disable;
uniform sampler2D propio : source_color, filter_linear_mipmap, repeat_disable;      // el mismo que atlas_color: lo pide ./sk probar unidades
uniform sampler2D pelo : FILTRO, repeat_enable;
uniform vec3 mete = vec3(0.16, 0.075, 0.05);        // la luz que se mete por debajo de la piel y ablanda el borde de la sombra
uniform vec3 brillo = vec3(1.6);
uniform vec3 se_va : source_color = vec3(1.0, 1.0, 0.8);
uniform vec3 del_cielo : source_color = vec3(0.80, 0.78, 1.0);       // la luz que le cae de arriba

const vec3 PESO_LUZ = vec3(0.3, 0.59, 0.11);
varying flat vec3 reino;
varying flat vec3 luz;
varying vec3 molde;                // dónde está cada punto en la pose de modelado
varying vec3 es;
varying float de_piel;
varying float de_pelo;
varying float de_hoja;

void vertex() {
	se_deja_ver = dios_se_deja_ver(MODEL_MATRIX, CAMERA_POSITION_WORLD);
	molde = VERTEX;
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * NORMAL);
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
	if (CUSTOM2.z > 0.8) {             // un mechón toma un solo punto del mapa: no tiene para dónde mirar, y sin esto salía negro
		TANGENT = normalize(cross(NORMAL, vec3(0.13, 0.97, 0.21)));
		BINORMAL = cross(NORMAL, TANGENT);
	}
	reino = COLOR.rgb;
	es = CUSTOM2.xyz;
	luz = hueso_mezclado(0.0, INSTANCE_CUSTOM)[3].xyz;
}

void fragment() {
	if (contra_la_camara(FRAGCOORD.xy)) { discard; }
	vec4 c = texture(atlas_color, UV, -0.5);
	vec3 orm = texture(atlas_orm, UV).rgb;
	float claro = dot(c.rgb, PESO_LUZ), del_reino = clamp(2.0 * c.a - 1.0, 0.0, 1.0);
	float mechon = step(0.8, es.z), capa = es.x * (1.0 - mechon), tupido = clamp(es.z / 0.4, 0.0, 1.0) * step(es.z, 0.45);
	de_hoja = step(0.5, es.z) * step(es.z, 0.7);
	vec4 p = texture(pelo, UV2);
	float hay = 1.0, sombra = 1.0;
	if (mechon > 0.5) {
		float mayor = max(c.r, max(c.g, c.b)), menor = min(c.r, min(c.g, c.b));
		if (claro > 0.07 && menor > 0.70 * mayor) {             // la barba y las cejas: un mechón que nace en un hueco oscuro no sale oscuro entero
			c.rgb = max(c.rgb, vec3(0.30, 0.28, 0.26));
		}
		hay = p.b * 1.6;
		float cerca = clamp(1.6 - 42.0 * length(fwidth(UV2)), 0.0, 1.0);         // de lejos queda el mechón entero, y no un picadillo de pelos claros y oscuros
		hay = mix(max(hay, 0.75 * step(0.10, p.b)), hay, cerca);
		sombra = mix(0.74, 1.14, es.x) * mix(0.70, 1.30, es.y) * mix(mix(0.80, 1.12, smoothstep(0.30, 0.55, p.b)), mix(0.42, 1.55, smoothstep(0.36, 0.92, p.b)), cerca);
	} else if (tupido > 0.02) {
		float cerca = clamp(1.6 - 180.0 * length(fwidth(UV2)), 0.0, 1.0);        // de lejos no se ve cada pelo: queda la mata
		if (capa > 0.01) {
			hay = clamp((p.r - capa) / mix(0.30, 0.10, cerca) + 0.5, 0.0, 1.0) * (1.0 - del_reino);
		}
		sombra = mix(1.0, mix(0.34, 1.26, pow(capa, 0.8)) * mix(0.66, 1.34, p.g), tupido);
	}
	// como en tintes.gdshaderinc: el amarillo es el difícil, y va más oscuro
	vec3 de_tela = mix(mix(reino, vec3(dot(reino, PESO_LUZ)), 0.08), reino * 0.72, smoothstep(0.42, 0.56, dot(reino, PESO_LUZ)));
	vec3 base = mix(c.rgb, de_tela * (0.08 + 1.45 * claro), del_reino);
	de_piel = clamp(orm.b * 2.0, 0.0, 1.0) * step(orm.b, 0.56) * (1.0 - de_hoja);
	de_pelo = max(mechon, step(0.02, tupido));
	METALLIC = smoothstep(0.56, 0.95, orm.b);
	if (!FRONT_FACING && mechon > 0.5) {      // Godot da vuelta sola la normal de lo que se ve de atrás; un mechón recibe la luz igual de los dos lados
		NORMAL = -NORMAL;
	}
	vec3 n = texture(atlas_normal, UV).rgb * 2.0 - 1.0;
	n.z = sqrt(max(1.0 - dot(n.xy, n.xy), 0.0));
	vec3 mundo = (INV_VIEW_MATRIX * vec4(normalize(TANGENT * n.x + BINORMAL * n.y + NORMAL * n.z), 0.0)).xyz;
	ALBEDO = mix(base * sombra, se_va, luz.y * 0.08) * mix(mix(vec3(1.0), vec3(0.80, 0.58, 0.48), de_piel), vec3(1.0), smoothstep(0.0, 0.9, orm.r));
	// de arriba, fría; y sobre la piel, en los lomos, casi un reflejo
	float cae = pow(max(mundo.y, 0.0), 2.0) * smoothstep(0.1, 1.2, molde.y) * orm.r;
	EMISSION = ALBEDO * del_cielo * cae * (0.15 + 0.75 * luz.x);
	EMISSION += c.rgb * brillo * clamp(1.0 - 2.0 * c.a, 0.0, 1.0) * (1.0 - mechon) * (0.75 + 3.2 * luz.x);
	if (orm.g < 0.12) {                // el ojo: la chispa que lo hace estar vivo
		vec3 r = reflect(-VIEW, normalize(NORMAL));
		EMISSION += vec3(0.95, 0.97, 1.0) * smoothstep(0.955, 0.985, dot(r, normalize(vec3(-0.35, 0.62, 0.70)))) * 0.9;
	}
	if (luz.z < -0.002) {              // se deshace: de abajo para arriba, a manchones, con el borde encendido
		vec3 q = molde * 7.0;
		float r = ruido(q.xy + q.zz * 0.71) * 0.6 + ruido(q.zy * 2.3 + q.xx * 1.7) * 0.4;
		float queda = r * 0.55 + clamp(molde.y + 0.35, 0.0, 1.9) * 0.55 + luz.z * 1.60;
		hay *= step(0.0, queda);
		EMISSION += se_va * smoothstep(0.09, 0.0, queda) * 2.4;
	}
	EMISSION += (se_va * 0.015 + ALBEDO * 0.45) * luz.y;
	NORMAL_MAP = mix(texture(atlas_normal, UV).rgb, vec3(0.5, 0.5, 1.0), mechon);
	NORMAL_MAP_DEPTH = 1.0 - 0.6 * de_pelo;
	ROUGHNESS = mix(orm.g, 0.62, mechon);
	AO = orm.r;
	AO_LIGHT_AFFECT = 0.40;
	ALPHA = hay;
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	ALPHA_ANTIALIASING_EDGE = 0.05;
	ALPHA_TEXTURE_COORDINATE = UV2 * vec2(textureSize(pelo, 0));
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	vec3 w = mix(mete * de_piel, vec3(0.34, 0.30, 0.24), de_pelo);
	DIFFUSE_LIGHT += clamp((vec3(nl) + w) / (1.0 + w), 0.0, 1.0) * ATTENUATION * LIGHT_COLOR / PI;
	DIFFUSE_LIGHT += vec3(0.75, 0.95, 0.35) * de_hoja * max(-nl, 0.0) * 0.8 * ATTENUATION * LIGHT_COLOR / PI;      // la hoja, a contraluz
	// la pelusa: contra la luz, el borde del pelo se enciende
	float canto = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	DIFFUSE_LIGHT += de_pelo * canto * clamp(0.35 + 0.65 * nl, 0.0, 1.0) * 0.9 * ATTENUATION * LIGHT_COLOR / PI;
	if (nl > 0.0) {
		vec3 h = normalize(VIEW + LIGHT);
		float nh = clamp(dot(NORMAL, h), 0.0, 1.0), nv = max(dot(NORMAL, VIEW), 0.05), lh = clamp(dot(LIGHT, h), 0.0, 1.0);
		vec3 f0 = mix(vec3(0.034), ALBEDO, METALLIC), f = f0 + (1.0 - f0) * pow(1.0 - lh, 5.0);
		float suma = 0.0;
		for (int i = 0; i < 2; i++) {      // la piel, dos brillos: el ancho del cuerpo y el chico del aceite
			float r = i == 0 ? ROUGHNESS : ROUGHNESS * 0.68;
			float a = max(r * r, 0.01), a2 = a * a, d = nh * nh * (a2 - 1.0) + 1.0;
			suma += a2 / (PI * d * d) * (0.25 / mix(nl * nv, 0.5 * (nl + nv), a)) * (i == 0 ? 1.0 : 0.30 * de_piel);
		}
		SPECULAR_LIGHT += suma * f * nl * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT * (1.0 - 0.55 * de_pelo);
	}
}
