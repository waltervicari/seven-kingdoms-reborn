// El material de los edificios quietos. Todo lo que hace está en edificio.gdshaderinc, que comparte con el de la obra y el derrumbe.
// Cada edificio tiene su .tres con su mapa propio, y lo usan sus dos versiones; lo que no tiene mapa propio va con normando.tres.
// GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
stencil_mode write, 2;      // tapa: al que quede detrás se lo ve como silueta (silueta.gdshaderinc)
#include "edificio.gdshaderinc"

void fragment() {
	vec3 base, orm;
	float oscuro, tela;
	material_del_edificio(UV, UV2, COLOR, base, orm, oscuro, tela);
	if (nieve_techos > 0.0)
		nevar(base, orm, COLOR, tela, (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y);
	ALBEDO = base;
	NORMAL_MAP = texture(atlas_normal, UV).rgb;
	NORMAL_MAP_DEPTH = fuerza_normal;
	ROUGHNESS = orm.g;
	METALLIC = orm.b;
	SPECULAR = BRILLO;
	AO = max(orm.r * oscuro, piso_oclusion);
	AO_LIGHT_AFFECT = SOMBRA_CON_SOL;
}
