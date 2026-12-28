// Un rayo de Thor: una cinta que siempre da la cara, por un camino quebrado con sus ramas (las mallas las arma thor3d.gd). UV: x de borde a borde, de -1 a 1; y, por dónde va, 0
// arriba y 1 en la punta. UV2: x cuánto de grueso; y 1 en una rama. TANGENT: para dónde corre. INSTANCE_CUSTOM: x los segundos que hace; y cuánto dura; z el medio grueso del
// trazo, en casilleros; w 1 si es un arco entre dos cosas, que no baja: ya está. COLOR: el del halo. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, world_vertex_coords;

varying flat vec4 suyo;
varying flat vec3 tinte;
varying float rama;

const float HALO = 11.0;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = COLOR.rgb * COLOR.rgb;
	rama = UV2.y;
	vec3 al_ojo = CAMERA_POSITION_WORLD - VERTEX;
	float fino = length(al_ojo) * 1.1 / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y);      // que el trazo no baje de un píxel
	VERTEX += normalize(cross(TANGENT, al_ojo)) * UV.x * max(suyo.z * UV2.x, fino) * HALO;
}

void fragment() {
	float t = suyo.x, d = abs(UV.x) * HALO, y = UV.y;
	float baja = mix(smoothstep(y - 0.02, y + 0.02, t / 0.07), 1.0, suyo.w);      // la guía baja en 70 ms
	float punta = (1.0 - suyo.w) * smoothstep(0.10, 0.0, abs(t / 0.07 - y)) * step(t, 0.08);
	// golpea, y vuelve a prenderse dos veces por el mismo camino; las ramas, sólo la primera
	float s = max(t - 0.07 * (1.0 - suyo.w), 0.0);
	float luz = exp(-s * 16.0) + 0.75 * step(0.11, s) * exp(-(s - 0.11) * 15.0) + 0.55 * step(0.24, s) * exp(-(s - 0.24) * 9.0);
	luz = mix(luz, exp(-s * 13.0), rama * (1.0 - suyo.w));
	luz = mix(luz, (1.0 - t / suyo.y) * (0.55 + 0.45 * sin(t * 90.0 + y * 20.0)), suyo.w);
	luz *= smoothstep(suyo.y, suyo.y * 0.8, t);
	float eje = exp(-d * d * 0.9), halo = exp(-d * 0.75) * (1.0 - abs(UV.x));
	float k = baja * luz + punta;
	vec3 c = (mix(tinte, vec3(1.0), 0.85) * eje * 5.0 + tinte * halo * 1.5) * k;
	ALBEDO = c;
	ALPHA = clamp((eje * 0.9 + halo * 0.45) * k, 0.0, 1.0);      // tapa algo: así también se lo ve sobre la nieve
	PREMUL_ALPHA_FACTOR = 1.0;
}
