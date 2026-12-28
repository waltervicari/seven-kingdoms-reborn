// La nieve que cae: una caja de copos alrededor de lo que se mira. Los mueve la placa; guiones/nieve3d.gd dice cuánto corrieron. No siguen a la cámara: al
// moverla quedan atrás, y al salir por un lado de la caja entran por el otro. Los copos no son del todo blancos: contra el suelo
// nevado, que está al sol, se ven apenas más oscuros, y contra lo demás, claros. GPL-3.0-or-later
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, skip_vertex_transform;

uniform vec3 medio;                // el medio de la caja
uniform vec3 caja;
uniform vec3 corrida;              // cuánto corrieron, en cajas
uniform float hora;
uniform float cuantos;             // los primeros tantos se ven; el último, a medias

varying float opaco;

void vertex() {
	vec4 z = INSTANCE_CUSTOM;
	float cerca = fract(z.w * 7.13);
	vec3 q = z.xyz + corrida * vec3(1.0, mix(0.75, 1.30, z.w), 1.0);
	q.xz += vec2(sin(hora * mix(0.7, 1.6, z.w) + z.x * 40.0), cos(hora * mix(0.5, 1.3, z.w) + z.z * 40.0)) * 0.006;      // va y viene
	q = fract(q) - 0.5;
	vec3 o = (VIEW_MATRIX * vec4(medio + q * caja, 1.0)).xyz;
	VERTEX = o + vec3(VERTEX.xy * -o.z / PROJECTION_MATRIX[1][1] * mix(3.4, 8.0, cerca) / 1080.0, 0.0);      // de 3 a 8 píxeles en 1080p, esté cerca o lejos
	NORMAL = vec3(0.0, 0.0, 1.0);
	opaco = clamp(cuantos - float(INSTANCE_ID), 0.0, 1.0) * smoothstep(0.50, 0.42, max(abs(q.x), max(abs(q.y), abs(q.z)))) * mix(0.55, 0.95, cerca);
	POSITION = opaco > 0.0 ? PROJECTION_MATRIX * vec4(VERTEX, 1.0) : vec4(0.0, 0.0, -2.0, 1.0);
}

void fragment() {
	float d = length(UV - 0.5) * 2.0;
	ALBEDO = mix(vec3(0.80, 0.83, 0.87), vec3(0.58, 0.63, 0.70), smoothstep(0.0, 0.8, d));
	ALPHA = opaco * smoothstep(1.0, 0.45, d);
}
