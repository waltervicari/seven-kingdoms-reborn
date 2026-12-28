// El terreno mientras se trabaja: pasto pisado, la zanja de los cimientos que se cava y se tapa, y el polvo y la tierra que deja un
// derrumbe. Es una sola lámina sobre el suelo y se saca cuando el edificio queda en pie. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, diffuse_burley, specular_schlick_ggx;

uniform sampler2D mascara : hint_default_black, filter_linear, repeat_disable;     // R: por dónde va la zanja; G: lo que se pisa
uniform sampler2D tierra_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;   // alfa: relieve
uniform sampler2D tierra_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float repite = 1.9;
uniform vec3 tono = vec3(0.92, 1.02, 1.18);
instance uniform vec4 obra = vec4(0.0);     // avance, cuánto se ve lo de la obra, cuánta tierra dejó el derrumbe, cuánto queda de ella
instance uniform float tapa = 0.0;          // la obra se dejó con la zanja abierta: se rellena desde los bordes

void fragment() {
	vec4 c = texture(tierra_color, UV * repite);
	float grande = texture(tierra_color, UV * repite * 0.23 + 0.37).a;
	vec2 m = texture(mascara, UV).rg;
	// lo pisado: entra por los huecos del pasto, y de a poco: con la primera estaca todavía no hay nada
	float barro = smoothstep(0.30, 0.85, m.g * smoothstep(0.0, 0.05, obra.x) + (c.a - 0.5) * 0.5 + (grande - 0.5) * 0.6) * smoothstep(0.004, 0.03, obra.x) * obra.y;
	// la zanja se cava desde atrás para adelante, por los dos lados a la vez, y se tapa con la primera hilada
	float vuelta = abs(atan(UV.x - 0.5, 0.5 - UV.y)) / PI + (grande - 0.5) * 0.15;
	float cava = smoothstep(0.0, 0.10, (obra.x - 0.005) / 0.045 - vuelta * 0.9) * (1.0 - smoothstep(0.0, 0.10, (obra.x - 0.10) / 0.10 - vuelta * 0.9)) * obra.y;
	cava *= 1.0 - smoothstep(0.75, 1.0, tapa);
	float borde = m.r + (c.a - 0.5) * 0.20 - tapa * 0.60;
	float hondo = smoothstep(0.45, 0.62, borde) * cava;
	float lomo = smoothstep(0.12, 0.34, borde) * (1.0 - smoothstep(0.40, 0.55, borde)) * cava * (1.0 - tapa);
	// el lado de la zanja que mira al sol y el que no
	vec2 px = vec2(0.006);
	float cuesta = (texture(mascara, UV + vec2(-px.x, -px.y)).r - texture(mascara, UV + px).r) * 4.0 * cava * (1.0 - tapa);
	// después de caer: tierra clara y polvo, más donde estaba el edificio
	float ruina = smoothstep(0.25, 1.05, m.g * obra.z * 1.05 + (c.a - 0.5) * 0.45 + (grande - 0.5) * 0.8) * obra.w;
	vec3 base = c.rgb * tono * (0.70 + 0.55 * grande);
	vec3 col = base * (1.0 + 0.18 * lomo) * (1.0 + clamp(cuesta, -0.45, 0.35));
	col = mix(col, base * vec3(0.30, 0.27, 0.25), hondo);
	col = mix(col, mix(base * 0.62, vec3(0.20, 0.155, 0.11), 0.45 + 0.35 * c.a), ruina);
	ALBEDO = col;
	ALPHA = clamp(max(max(barro * 0.80, max(hondo, lomo * 0.95)), ruina * 0.92), 0.0, 1.0);
	NORMAL_MAP = texture(tierra_normal, UV * repite).rgb;
	NORMAL_MAP_DEPTH = 1.0 + lomo;
	ROUGHNESS = 0.96;
	SPECULAR = 0.2;
}
