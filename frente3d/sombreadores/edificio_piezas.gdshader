// El material de siempre, arte/normandos/edificio.gdshaderinc, con cada pieza que se mueve sola y con las marcas del daño: grietas y hollín. Se pone
// sólo mientras hace falta (guiones/piezas3d.gd); con todo en su lugar se ve igual: de cerca cambian unas líneas finas de sombra en los aleros, porque
// acá las caras se dibujan de los dos lados. Cada edificio tiene su .tres, NOMBRE_piezas.tres, con su mapa propio: lo escribe arte/normandos/taller.py.
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
stencil_mode write, 2;      // tapa: al que quede detrás se lo ve como silueta (silueta.gdshaderinc)
#include "piezas.gdshaderinc"
#include "res://arte/normandos/edificio.gdshaderinc"

uniform sampler2D grietas : hint_default_black, filter_linear_mipmap_anisotropic, repeat_enable;     // R: grietas; G: manchas
uniform float cuarteado : hint_range(0.0, 1.0) = 1.0;               // 0: lo que no se raja, como la nieve y la paja
uniform vec3 color_polvo : source_color = vec3(0.56, 0.49, 0.40);
uniform vec4 focos[3];                                            // de dónde sale el humo cuando está dañado; w = cuánto pesa

varying float suelta;
varying flat float planta;                                        // 1 en las hojas
varying vec3 lugar;                                               // dónde va, en el edificio terminado

void vertex() {
	lugar = VERTEX;
	vec3 v = VERTEX, n = NORMAL, tg = TANGENT;
	float s;
	piezas_mover(v, n, tg, CUSTOM0.xy, MODEL_MATRIX, s);
	VERTEX = v;
	NORMAL = n;
	TANGENT = tg;
	suelta = s;
	planta = pz_malla != PZ_UTILERIA && int(texelFetch(pz_tabla, ivec2(int(max(CUSTOM0.x, 0.0) + 0.5), 3), 0).z + 0.5) == 5 ? 1.0 : 0.0;
}

void fragment() {
	vec3 base, orm;
	float oscuro, tela;
	float luz = material_del_edificio(UV, UV2, COLOR, base, orm, oscuro, tela);
	if (nieve_techos > 0.0)
		nevar(base, orm, COLOR, tela, (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y);
	float rugosa = orm.g;
	if (pz_ahora.z < 0.75) {                                       // también mientras cae o se desarma: lo quemado, quemado queda
		float falta = 1.0 - pz_ahora.z;                            // cuánta vida le falta
		// hollín: sube desde los focos y se abre en abanico
		float h = 0.0;
		vec2 marca = texture(grietas, vec2(lugar.x + lugar.z, lugar.y) * 0.9).rg;
		for (int i = 0; i < 3; i++) {
			vec3 d = lugar - focos[i].xyz;
			d.y -= clamp(d.y, 0.0, 0.55);                          // para arriba llega más lejos
			h = max(h, focos[i].w * (1.0 - smoothstep(0.10, 0.34 + 0.50 * falta, length(d) - 0.22 * marca.g)));
		}
		h *= smoothstep(0.30, 0.75, falta);
		base = mix(base, vec3(0.035, 0.030, 0.027) * (0.6 + marca.g), h * 0.90);
		rugosa = mix(rugosa, 0.97, h);
		// grietas, más donde manda el ruido
		float zona = smoothstep(1.05 - 0.75 * falta, 1.25 - 0.75 * falta, marca.g + 0.12);
		float r = marca.r * zona * smoothstep(0.28, 0.6, falta) * cuarteado;
		base *= 1.0 - 0.88 * r;
		oscuro *= 1.0 - 0.5 * r;
	}
	if (abs(pz_ahora.x - 3.0) < 0.5) {                                        // lo que cayó queda cubierto de polvo
		float p = suelta * smoothstep(1.2, 4.2, pz_ahora.y) * (0.18 + 0.40 * (1.0 - orm.r) + 0.20 * texture(grietas, lugar.xz * 0.8).g);
		base = mix(base, color_polvo * (0.45 + 0.75 * luz), clamp(p, 0.0, 0.55));
	}
	oscuro = mix(oscuro, max(oscuro, 0.80), suelta);
	if (planta > 0.5 && !FRONT_FACING)       // el revés de una hoja se alumbra como el derecho: Godot le da vuelta la normal, y las que traen las dos caras salían negras
		NORMAL = -NORMAL;
	ALBEDO = base;
	NORMAL_MAP = texture(atlas_normal, UV).rgb;
	NORMAL_MAP_DEPTH = fuerza_normal;
	ROUGHNESS = rugosa;
	METALLIC = orm.b;
	SPECULAR = BRILLO;
	AO = max(orm.r * oscuro, piso_oclusion);
	AO_LIGHT_AFFECT = SOMBRA_CON_SOL;
}
