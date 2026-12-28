// Las nubes que le van debajo de los pies al Dominamentes: bocanadas de cara a la cámara, con cuerpo, que se deshilachan al irse y no cortan contra lo que tocan.
// COLOR: el suyo. INSTANCE_CUSTOM: x cuánto tapa; y el azar; z cuánta luz violeta le llega de abajo; w cuán vieja es, de 0 (apretada) a 1 (hilachas).
// Lo pone guiones/dominamentes3d.gd. GPL-3.0-or-later. Parte de 7k-moderno.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, specular_disabled, diffuse_lambert_wrap;

uniform float claro = 0.0;                                        // 1 sobre la nieve: blancas no se despegaban del suelo, y van más hondas
uniform sampler2D humo : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D fondo : hint_depth_texture, repeat_disable, filter_nearest;
varying flat vec4 suyo;
varying flat vec3 tinte;
varying flat vec2 gira;
varying flat float talla;

void vertex() {
	suyo = INSTANCE_CUSTOM;
	tinte = COLOR.rgb * COLOR.rgb;
	float a = suyo.y * 6.28 + TIME * (suyo.y - 0.5) * 0.7;
	gira = vec2(cos(a), sin(a));
	talla = length(MODEL_MATRIX[0].xyz);
	VERTEX = vec3(VERTEX.xy * talla, 0.0);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

void fragment() {
	vec2 p = UV - 0.5;
	mat2 g = mat2(gira, vec2(-gira.y, gira.x));
	vec4 h = texture(humo, g * p + 0.5, 1.6);
	if (h.a * suyo.x < 0.012) {      // las esquinas vacías del cartel: ni se alumbran
		discard;
	}
	float grano = texture(humo, transpose(g) * p * 0.55 + 0.5 + vec2(TIME * 0.02 * (suyo.y - 0.5)), 1.0).r;      // el mismo humo, más grande y girado al revés: lo come al envejecer
	float r = length(p) * 2.0;
	vec2 b = p * vec2(2.0, -2.0);
	NORMAL = normalize(vec3(b * 0.9 + (h.rg - 0.5) * 1.5, sqrt(max(1.0 - r * r, 0.0)) + 0.30));
	float alto = smoothstep(-0.8, 0.7, b.y);
	ALBEDO = tinte * (0.45 + 0.85 * h.r) * mix(vec3(0.50, 0.46, 0.66), vec3(1.06), alto) * mix(vec3(1.0), mix(vec3(0.44, 0.40, 0.58), vec3(0.88, 0.86, 0.97), alto), claro);
	BACKLIGHT = tinte * 0.40;
	EMISSION = (tinte * 0.7 + vec3(0.30, 0.10, 0.55) * (1.0 - alto)) * suyo.z;
	ROUGHNESS = 1.0;
	float tapa = clamp(h.a * 1.35, 0.0, 1.0) * smoothstep(1.0, 0.40, r);
	tapa = smoothstep(suyo.w * 0.55, suyo.w * 0.55 + 0.95, tapa * (0.60 + 0.80 * grano));
	vec4 q = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, textureLod(fondo, SCREEN_UV, 0.0).r, 1.0);
	tapa *= clamp((VERTEX.z - q.z / q.w) / (0.22 * talla) + 0.12, 0.0, 1.0);
	ALPHA = clamp(tapa * suyo.x * (1.0 + 0.35 * claro), 0.0, 1.0);
}
