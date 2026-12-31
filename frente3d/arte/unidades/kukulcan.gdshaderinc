// El material de Kukulcán (arte/unidades/kukulcan.py): escamas de oro viejo, mosaico de turquesa, oro, jade y plumas. Parte de dios_sol.gdshaderinc, con tres cosas
// que son sólo suyas: el tornasol del quetzal, el aire que mueve cada pluma con su demora, y las plumas finas que dejan pasar la luz.
// atlas_color: el alfa es 1 en las plumas, y en lo demás dice qué se tiñe (tintes.gdshaderinc). propio: oclusión, rugosidad, metal, y en el alfa 0 si no hay nada, 0,5
// macizo y de ahí a 1 cuánto brilla. UV2: cuánto lo mueve el aire (0 en la raíz, 1 en la punta) y su demora. El primer hueso (aaa_luz) no mueve nada: su lugar dice
// cuánto se enciende (x), cuánto se deshizo (y) y cuánto viento le da (z). GPL-3.0-or-later. Parte de 7k-moderno.
#include "../normandos/huesos.gdshaderinc"
#include "../../sombreadores/dios_contra_la_camara.gdshaderinc"
#include "../normandos/tintes.gdshaderinc"
#include "kukulcan_deshace.gdshaderinc"

uniform sampler2D atlas_color : source_color, FILTRO, repeat_disable;
uniform sampler2D atlas_normal : hint_normal, FILTRO, repeat_disable;
uniform sampler2D propio : hint_default_white, FILTRO, repeat_disable;
uniform vec3 luz_propia : source_color = vec3(1.0, 0.66, 0.26);      // del color de esto se enciende
uniform float tornasol : hint_range(0.0, 1.0) = 0.8;                 // cuánto cambian las plumas verdes según de dónde se las mire

varying flat vec3 reino;
varying vec4 del_vertice;
varying flat vec3 estado;
varying vec3 en_reposo;
varying vec2 pluma_de;

void vertex() {
	se_deja_ver = dios_se_deja_ver(MODEL_MATRIX, CAMERA_POSITION_WORLD);
	mat4 m = piel(floor(CUSTOM0 * 255.0 + 0.5), CUSTOM1, INSTANCE_CUSTOM);
	vec4 e = hueso_mezclado(0.0, INSTANCE_CUSTOM)[3];
	estado = vec3(e.x, e.y, clamp(-e.z, 0.0, 1.0));
	en_reposo = VERTEX;
	pluma_de = UV2;
	VERTEX = (m * vec4(VERTEX, 1.0)).xyz;
	NORMAL = normalize(mat3(m) * NORMAL);
	TANGENT = normalize(mat3(m) * TANGENT);
	BINORMAL = normalize(mat3(m) * BINORMAL);
	// el aire: una ráfaga lenta que recorre el manto, y encima el temblor de cada pluma
	float blando = UV2.x * UV2.x, t = TIME + INSTANCE_CUSTOM.w;
	float rafaga = sin(t * 1.9 - en_reposo.z * 2.2 + en_reposo.y * 1.7 + UV2.y * 2.5);
	float tiembla = sin(t * 5.3 + UV2.y * 41.0) + 0.6 * sin(t * 8.9 + UV2.y * 97.0);
	VERTEX += NORMAL * blando * (0.017 * (rafaga + 0.6) + 0.0045 * tiembla) * (1.0 + 1.3 * estado.z);
	VERTEX += BINORMAL * blando * 0.008 * sin(t * 2.7 + UV2.y * 23.0) * (1.0 + estado.z);
	if (estado.y > 0.0) {      // al irse, lo que está por quemarse se levanta y se abre, como ceniza
		float suelto = smoothstep(0.45, 0.0, aguanta(en_reposo) - estado.y);
		VERTEX += (NORMAL * 0.05 + vec3(0.0, 0.10, 0.0)) * suelto * bruma(en_reposo * 5.0 + estado.y * 2.0);
	}
	reino = COLOR.rgb;
	del_vertice = CUSTOM2;
}

void fragment() {
	if (contra_la_camara(FRAGCOORD.xy)) { discard; }
	LEJOS
	vec4 p = LEER(propio);
	float grano = estado.y > 0.0 ? aguanta(en_reposo) : 1.0;
	if (grano < estado.y) {
		discard;
	}
	// el filo de las plumas, suavizado con las muestras del borde de la pantalla
	ALPHA = min(p.a * 2.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = CORTE;
	ALPHA_ANTIALIASING_EDGE = 0.05;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(propio, 0));
	vec4 c = LEER(atlas_color);
	vec3 n = LEER(atlas_normal).rgb;
	bool pluma = c.a > 0.75;
	vec3 color;
	if (pluma && del_vertice.a > 0.5) {      // del color del reino: el dibujo es claro, así que no va la pintura de los techos (pintar)
		color = mix(reino, reino * 0.80, smoothstep(0.42, 0.56, dot(reino, PESO_LUZ))) * (0.06 + 1.10 * dot(c.rgb, PESO_LUZ)) * del_vertice.rgb * 2.0;
	} else if (pluma) {
		color = c.rgb * del_vertice.rgb * 2.0;
	} else {
		color = pintar(c, del_vertice, reino);
	}
	// el tornasol: el quetzal es verde de frente, turquesa de costado y casi violeta al ras. Cada barba, un poco distinta
	vec2 barba = (n.xy * 2.0 - 1.0);
	vec3 cara = normalize(NORMAL + TANGENT * barba.x * 0.55 + BINORMAL * barba.y * 0.55);
	float roce = 1.0 - clamp(abs(dot(cara, VIEW)), 0.0, 1.0);
	float verde = smoothstep(0.02, 0.16, c.g - max(c.r, c.b * 0.92)) * (1.0 - p.b) * tornasol * (pluma ? 1.0 : 0.55);
	float fase = roce * 1.25 + (pluma_de.y - 0.5) * 0.30 + (c.g - 0.3) * 0.2;
	vec3 brillo = mix(mix(vec3(0.16, 0.50, 0.05), vec3(0.0, 0.42, 0.15), smoothstep(0.05, 0.34, fase)), mix(vec3(0.0, 0.32, 0.42), vec3(0.17, 0.09, 0.55), smoothstep(0.80, 1.15, fase)), smoothstep(0.35, 0.80, fase));
	color = mix(color, brillo * (0.01 + 1.05 * dot(color, vec3(0.25, 0.70, 0.05))), verde * 0.86);
	NORMAL_MAP = n;
	NORMAL_MAP_DEPTH = pluma ? 0.75 : 1.15;
	float o = p.r * oclusion_del_vertice(del_vertice);
	// en lo hondo del manto no llega el cielo: sin esto, las plumas son recortes planos
	color *= mix(0.42, 1.0, smoothstep(0.05, 0.75, o)) * (pluma ? 0.46 + 0.54 * pluma_de.x : 1.0);
	ALBEDO = color;
	AO = max(o, 0.15);
	AO_LIGHT_AFFECT = 0.40;
	ROUGHNESS = clamp(pluma ? mix(max(p.g, 0.60), 0.40, verde) : p.g, 0.05, 1.0);
	METALLIC = pluma ? 0.55 * verde : p.b;
	SPECULAR = pluma ? 0.28 * (1.0 - 0.7 * roce) : 0.5;
	BACKLIGHT = pluma ? color * 0.26 : vec3(0.0);
	float brilla = max(p.a - 0.52, 0.0) * 2.1;
	float quema = estado.y > 0.0 ? smoothstep(0.10, 0.0, grano - estado.y) : 0.0;
	float canto = roce * roce * roce;
	EMISSION = color * brilla * (1.1 + 2.6 * estado.x) + luz_propia * (estado.x * (0.01 + 0.24 * canto) * (0.25 + color.g) + estado.x * (pluma ? 0.02 * pluma_de.x : 0.0)) + mix(vec3(0.9, 0.16, 0.02), vec3(1.0, 0.62, 0.20), quema * quema) * quema * 2.0;
}
