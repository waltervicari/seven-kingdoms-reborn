// Un copo de polvo o de humo: un cartel que mira a la cámara, con volumen pintado (la luz le pega de un lado), que crece, se frena y se
// deshace en jirones. Nace en INSTANCE_CUSTOM.x y todo lo demás es una cuenta (guiones/nubes.gd). GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, skip_vertex_transform, vertex_lighting, diffuse_lambert_wrap, specular_disabled, fog_disabled;

uniform sampler2D copos : hint_default_black, filter_linear_mipmap, repeat_disable;      // 2 x 2 dibujos; RG: hacia dónde mira la superficie; B: qué tan afuera está; A: cuánto tapa
uniform sampler2D profundidad : hint_depth_texture, filter_nearest, repeat_disable;
uniform float sube = 0.10;
uniform float frena = 2.4;
uniform vec3 viento = vec3(0.10, 0.0, -0.03);
uniform vec3 sol = vec3(-0.50, 0.62, 0.60);       // de dónde viene la luz, en la pantalla: con las dos luces del juego, de la izquierda
instance uniform float reloj = 0.0;
instance uniform float queda = 1.0;

varying float edad;
varying vec2 lugar;
varying flat vec2 giro;
varying flat float radio;
varying flat float ralo;                         // el polvo que ya salió de la huella es un velo: deja ver a la tropa de al lado

void vertex() {
	float t = reloj - INSTANCE_CUSTOM.x;
	edad = t / INSTANCE_CUSTOM.y;
	float azar = fract(float(INSTANCE_ID) * 0.61803);
	if (t < 0.0 || edad >= 1.0) {
		POSITION = vec4(0.0, 0.0, 0.0, 1.0);
		VERTEX = vec3(0.0);
	} else {
		float abre = 1.0 - pow(1.0 - edad, 2.2);
		radio = mix(INSTANCE_CUSTOM.z, INSTANCE_CUSTOM.w, abre);
		vec3 w = MODEL_MATRIX[3].xyz + MODEL_MATRIX[0].xyz * (1.0 - exp(-t * frena)) / frena + vec3(0.0, sube * t * (0.5 + azar), 0.0) + viento * t * t * 0.35;
		ralo = 1.0 - 0.60 * smoothstep(1.1, 2.0, length(w.xz - NODE_POSITION_WORLD.xz));
		float a = azar * TAU + (azar - 0.5) * 0.8 * t;
		giro = vec2(cos(a), sin(a));
		vec2 q = VERTEX.xy * 2.0;
		q = vec2(q.x * giro.x - q.y * giro.y, q.x * giro.y + q.y * giro.x);
		VERTEX = (VIEW_MATRIX * vec4(w, 1.0)).xyz + vec3(q * radio, 0.0);
		// el que nace en el suelo no se mete abajo: se corre hacia la cámara
		VERTEX.z += radio * 0.35;
		POSITION = PROJECTION_MATRIX * vec4(VERTEX, 1.0);
	}
	// la luz se calcula en las cuatro puntas, como la de algo que mira para arriba, y el volumen lo pone el dibujo: por píxel, con
	// tantos copos encimados, costaba más que todo el derrumbe
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz + vec3(0.0, 0.0, 0.8));
	lugar = (UV + vec2(float(INSTANCE_ID % 2), float((INSTANCE_ID / 2) % 2))) * 0.5;
}

void fragment() {
	vec4 c = texture(copos, lugar);
	if (c.a < 0.01) {
		discard;                                                    // las puntas del cartel, un tercio: no vale la pena seguir
	}
	// nace denso, se abre enseguida y se deshace por lo fino: cada vez queda menos que el centro de cada grumo
	float corte = smoothstep(0.10, 1.0, edad) * 0.62;
	float a = smoothstep(corte, corte + 0.75, c.a) * COLOR.a * ralo;
	a *= smoothstep(0.0, 0.07, edad) * pow(1.0 - edad, 1.25) * queda;
	float d = texture(profundidad, SCREEN_UV).r;
	float fondo = -PROJECTION_MATRIX[3][2] / (d + PROJECTION_MATRIX[2][2]);
	a *= clamp((VERTEX.z - fondo) / (radio * 0.55 + 0.02), 0.0, 1.0);
	if (a < 0.012) {
		discard;                                                    // ni se ve, y la luz es lo caro
	}
	vec2 n = (c.rg - 0.5) * 2.0;
	n = vec2(n.x * giro.x - n.y * giro.y, n.x * giro.y + n.y * giro.x);
	float luz = 0.5 + 0.5 * dot(normalize(vec3(n * 1.25, 0.55)), normalize(sol));
	ALBEDO = COLOR.rgb * (0.66 + 0.55 * c.b) * (0.44 + 0.76 * luz * luz);
	ALPHA = a;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
