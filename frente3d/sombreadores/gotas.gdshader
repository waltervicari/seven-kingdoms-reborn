// La lluvia que cae: una caja de gotas alrededor de lo que se mira, cada una un trazo en el mundo. Las de más cerca de la cámara son más largas, más anchas y más
// claras, y lo que está adelante las tapa. Las mueve la placa; guiones/lluvia3d.gd dice cuánto corrieron. No siguen a la cámara: como los copos (copos.gdshader),
// al moverla quedan atrás, y al salir por un lado de la caja entran por el otro. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, skip_vertex_transform;

global uniform float nieve;         // la del suelo: mundo.gdshaderinc
uniform vec3 medio;                // el medio de la caja
uniform vec3 caja;
uniform vec3 corrida;              // cuánto corrieron, en cajas
uniform vec3 cae = vec3(0.0, -1.0, 0.0);      // hacia dónde, de largo 1
uniform float largo = 0.8;         // el del trazo, en casilleros
uniform float blanco = 0.0;        // 1, si el suelo está blanco: ahí se ven más oscuras que él, y no más claras
uniform float cuantas;             // las primeras tantas se ven; la última, a medias

varying float opaca;
varying float en_nieve;

void vertex() {
	vec4 z = INSTANCE_CUSTOM;
	vec3 q = z.xyz + corrida * vec3(1.0, 1.0 + 0.25 * floor(z.w * 3.0), 1.0);      // no todas van igual de rápido
	q = fract(q) - 0.5;
	vec3 o = (VIEW_MATRIX * vec4(medio + q * caja, 1.0)).xyz;
	vec3 baja = (VIEW_MATRIX * vec4(cae, 0.0)).xyz;
	float cerca = smoothstep(-0.10, 0.50, q.y);
	float pixel = -o.z / PROJECTION_MATRIX[1][1] / 540.0;      // lo que mide un píxel de 1080p a esa distancia
	vec3 costado = normalize(cross(baja, normalize(o)));
	VERTEX = o + baja * VERTEX.y * largo * mix(0.55, 1.15, z.w) + costado * VERTEX.x * pixel * mix(1.05, 2.0, cerca);
	NORMAL = vec3(0.0, 0.0, 1.0);
	en_nieve = max(blanco, smoothstep(0.5, 0.9, nieve));
	opaca = (1.0 + 0.8 * en_nieve) * clamp(cuantas - float(INSTANCE_ID), 0.0, 1.0) * smoothstep(0.50, 0.40, max(abs(q.x), max(abs(q.y), abs(q.z)))) * mix(0.48, 0.95, cerca) * mix(0.75, 1.0, z.w);
	POSITION = opaca > 0.0 ? PROJECTION_MATRIX * vec4(VERTEX, 1.0) : vec4(0.0, 0.0, -2.0, 1.0);
}

void fragment() {
	ALBEDO = mix(vec3(0.90, 0.94, 1.0), vec3(0.06, 0.09, 0.14), en_nieve);
	ALPHA = min(opaca * smoothstep(0.0, 0.75, UV.y) * smoothstep(1.0, 0.92, UV.y) * smoothstep(0.0, 0.5, 0.5 - abs(UV.x - 0.5)), 1.0);      // la cola se pierde
}
