// El material de los edificios: atlas PBR compartido (UV) + mapa propio de cada edificio (UV2) + datos por vértice + color de reino por objeto.
// Lo incluyen edificio.gdshader, el de siempre, y sombreadores/edificio_piezas.gdshader, el que se le pone mientras se construye, se daña o se cae.
// Lo que cambie acá cambia en los dos: así, al pasar de uno al otro, no se nota.
// propio.rgb = humedad, musgo, hollín, chorreaduras y remiendos (0,5 lineal = sin cambio), propio.a = oclusión. Lo hornea arte/normandos/mapa.py.
// GPL-3.0-or-later. Parte de 7k-moderno.

#include "tintes.gdshaderinc"

uniform sampler2D atlas_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D atlas_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D atlas_orm : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D propio : source_color, filter_linear_mipmap, repeat_disable;
uniform bool con_propio = true;
uniform float grano : hint_range(0.0, 1.0) = 0.65;              // cuánto se mete la mugre del mapa propio en los huecos del relieve
uniform float fuerza_normal : hint_range(0.0, 2.0) = 1.0;
uniform float piso_oclusion : hint_range(0.0, 1.0) = 0.22;      // en la sombra, un rincón es oscuro pero no negro
instance uniform vec3 reino : source_color = vec3(0.64, 0.02, 0.02);

global uniform float nieve_techos;                              // la que hay arriba de las construcciones, de 0 a 1: la pone guiones/nieve3d.gd

global uniform float secas;                                     // 1 en el árido: las plantas de los pueblos no tienen el verde de los otros dos. La pone guiones/mundos3d.gd

const float BRILLO = 0.35;                                      // SPECULAR
const float SOMBRA_CON_SOL = 0.5;                               // AO_LIGHT_AFFECT

// Una planta en el árido: oliva y paja, del tono de los matorrales de afuera. Hoja es lo verde sin azul; el cobre, la teja esmaltada y lo pintado del reino, no
vec3 secar(vec3 base) {
	float luz = dot(base, PESO_LUZ);
	float hoja = smoothstep(1.02, 1.22, base.g / max(base.r, 0.004)) * smoothstep(0.80, 0.55, base.b / max(base.g, 0.004));
	return mix(base, luz * mix(vec3(1.02, 1.06, 0.40), vec3(1.42, 0.98, 0.42), smoothstep(0.03, 0.22, luz)), 0.80 * hoja);
}

// La nieve, en lo que mira para arriba: primero entre teja y teja, después de a manchones. Lo que lleva el color del reino casi no se tapa, que es por donde se
// sabe de quién es. sitio y arriba: dónde está en el mundo, y cuánto mira para arriba, sin el relieve
void nevar(inout vec3 base, inout vec3 orm, vec4 color, float tela, vec3 sitio, float arriba) {
	float donde = 0.5 + 0.28 * sin(sitio.x * 4.7 + 1.9 * sin(sitio.z * 3.1)) + 0.22 * sin(sitio.z * 7.3 + 1.7 * sin(sitio.x * 5.7));
	float junta = nieve_techos * smoothstep(0.30, 0.72, arriba) * (color.a > 0.5 ? 0.31 : 1.0 - 0.9 * tela);
	float hoja = smoothstep(1.02, 1.25, base.g / max(max(base.r, base.b), 0.004));      // en una planta, la mitad: del todo blanca era de papel
	float capa = smoothstep(0.0, 0.55, junta * 1.25 - 0.40 * donde - 0.14 * orm.r) * mix(0.92, 0.50, hoja);      // pareja entre teja y teja: a rayas, de lejos titilaba
	base = mix(base, vec3(0.56, 0.60, 0.655), capa);
	orm = mix(orm, vec3(1.0, 0.92, 0.0), capa);
}

// base = el color; orm = oclusión del relieve, rugosidad y metal; oscuro = la oclusión del vértice y la del mapa propio; tela = cuánto es tela o escudo del
// reino. Devuelve cuán clara es la textura ahí, sin pintar
float material_del_edificio(vec2 uv, vec2 uv2, vec4 color, out vec3 base, out vec3 orm, out float oscuro, out float tela) {
	vec4 c = texture(atlas_color, uv, -0.5);      // un poco más nítido que lo normal: a la cámara de juego las tablillas y las piedras se leen
	orm = texture(atlas_orm, uv).rgb;
	vec4 p = con_propio ? texture(propio, uv2) : vec4(0.5, 0.5, 0.5, 1.0);
	vec3 mugre = p.rgb * 2.0;
	// el mapa propio es chico: el detalle se lo da el relieve del atlas. La mugre entra primero en las juntas, la veta y entre los tallos
	mugre *= mix(vec3(1.0), min(mugre, vec3(1.0)), grano * clamp((1.0 - orm.r) * 2.2, 0.0, 1.0));
	base = pintar(c, color, reino) * mugre;
	oscuro = oclusion_del_vertice(color) * p.a;
	tela = clamp(1.0 - 2.0 * c.a, 0.0, 1.0);
	if (secas > 0.0 && color.a <= 0.5)
		base = mix(secar(base), base, tela);
	return dot(c.rgb, PESO_LUZ);
}
