// El material de la caravana (arte/unidades/caravana.py): un solo mapa, con todo el detalle esculpido, y encima mechones de lana recortados. En multitud y con
// esqueleto: CUSTOM0 y CUSTOM1 = huesos y pesos. CUSTOM2 = el tono, y en el alfa, 0,2 si es un mechón y 0,45 si no. El alfa del mapa es, en un mechón, su recorte;
// en lo demás, el color del reino, como en el atlas de los edificios (tintes.gdshaderinc). La luz es la de los monstruos con pelo: se mete un poco en la sombra, que
// es lo que hace blanda la lana. GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"
#ifdef PUDRE
#include "../restos/pudrir.gdshaderinc"
#endif
#include "../normandos/tintes.gdshaderinc"

uniform sampler2D propio : source_color, FILTRO, repeat_disable;
uniform sampler2D suyo_normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D suyo_orm : hint_default_white, FILTRO, repeat_disable;
uniform vec3 mete = vec3(0.24, 0.17, 0.12);          // cuánto pasa la luz el borde de la sombra, por color

#ifdef QUIETA                      // sin esqueleto ni multitud, en un .glb de edificio: el camello echado del mercado
instance uniform vec3 reino : source_color = vec3(0.64, 0.02, 0.02);
#else
varying flat vec3 reino;
#endif
varying vec4 del_vertice;
varying float es_metal;

void vertex() {
#ifdef QUIETA
	del_vertice = COLOR;
#else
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
	reino = COLOR.rgb;
	del_vertice = CUSTOM2;
#endif
}

void fragment() {
	bool mechon = del_vertice.a < 0.3;
	vec4 c = texture(propio, UV, NITIDEZ);
	vec3 o = texture(suyo_orm, UV).rgb;
	ALPHA = mechon ? c.a : 1.0;
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	ALPHA_ANTIALIASING_EDGE = 0.05;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(propio, 0));
	es_metal = o.b;
	ALBEDO = pintar(vec4(c.rgb, mechon ? 1.0 : c.a), del_vertice, reino) * mix(vec3(0.62, 0.56, 0.54), vec3(1.0), smoothstep(0.0, 0.85, o.r));
	if (!FRONT_FACING) {               // la hoja de atrás recibe la luz como la de adelante
		NORMAL = -NORMAL;
	}
	NORMAL_MAP = texture(suyo_normal, UV).rgb;
	AO = o.r;
	AO_LIGHT_AFFECT = 0.35;
	ROUGHNESS = o.g;
	METALLIC = o.b;
	SPECULAR = 0.3;
#ifdef PUDRE
#ifndef ENTERO
	if (!mechon && !FRONT_FACING) {    // por un agujero de la tela no se ve el revés, que quedaba negro
		discard;
	}
#endif
	PUDRIR                             // un mechón se abre donde se abre la piel de abajo: las dos miran el mismo punto
	es_metal = METALLIC;
#endif
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	if (del_vertice.a < 0.3) {         // un mechón es fino: la hoja que mira para el otro lado deja pasar buena parte de la luz. Sin esto salía gris al lado de las demás
		nl = max(nl, -0.55 * nl);
	}
	vec3 pasa = mete * (1.0 - es_metal);
	DIFFUSE_LIGHT += clamp((vec3(nl) + pasa) / (1.0 + pasa), 0.0, 1.0) * ATTENUATION * LIGHT_COLOR * (1.0 - es_metal) / PI;
	if (nl > 0.0) {
		vec3 h = normalize(VIEW + LIGHT);
		float nh = clamp(dot(NORMAL, h), 0.0, 1.0), nv = max(dot(NORMAL, VIEW), 0.05), lh = clamp(dot(LIGHT, h), 0.0, 1.0);
		float a = ROUGHNESS * ROUGHNESS, a2 = a * a;
		float d = nh * nh * (a2 - 1.0) + 1.0;
		float v = 0.25 / mix(nl * nv, 0.5 * (nl + nv), a);
		vec3 f0 = mix(vec3(0.028), ALBEDO, es_metal);
		SPECULAR_LIGHT += a2 / (PI * d * d) * v * (f0 + (1.0 - f0) * pow(1.0 - lh, 5.0)) * nl * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT;
	}
}
