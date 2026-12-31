// Lo que le toca al color del suelo de una ciudad. Por dónde se pisa, y cuánto, lo dice Relieve::pisar() en el mapa: acá sólo se lo pinta. No lee texturas.
// GPL-3.0-or-later. Parte de 7k-moderno.

// La nieve que queda entre las casas está pisada y con barro. Blanca del todo, a manchones sobre la tierra, tapaba a la gente que pasa
#ifdef NEVADO
const vec3 NIEVE_PISADA = vec3(0.285, 0.250, 0.218);
vec3 pisoteada(vec3 hierba, float tierra) { return mix(hierba, NIEVE_PISADA, 0.85 * smoothstep(0.03, 0.34, tierra)); }
#else
vec3 pisoteada(vec3 hierba, float tierra) { return hierba; }
#endif

#ifdef ARIDO
// En lo árido no hay matas que corten el borde: donde las hay, el corte por altura parece pasto que ralea, y acá era papel roto. La tierra se funde de a poco
// con el llano. a1 y a2: peso y material de los dos que se leen. Se les resta el que quedó afuera, así cuando uno reemplaza a otro entra desde cero
float fundida(float b2, vec2 a1, vec2 a2, float alto1, float alto2) {
	if (max(a1.y, a2.y) > 2.5) return b2;      // la roca y la playa, como siempre
	float fuera = clamp(1.0 - a1.x - a2.x, 0.0, a2.x);
	float b = (a2.x - fuera) / max(a1.x + a2.x - 2.0 * fuera, 0.001);
	return smoothstep(0.10, 0.90, b + (alto2 - alto1) * 0.30 * smoothstep(0.0, 0.25, b));
}
// Lo pisado, un punto más oscuro que el polvo por donde se pasa siempre, que es lo seco del mapa: si no, las calles no se distinguen.
// También el llano cuarteado que queda entre las casas. cuanta: la del mapa, 0 a 1
vec3 calles(float cuanta, float mojado, float playa) { return mix(vec3(1.0), vec3(0.72, 0.665, 0.59), smoothstep(0.04, 0.55, cuanta) * smoothstep(0.022, 0.066, mojado) * (1.0 - smoothstep(0.0, 0.2, playa))); }
#else
float fundida(float b2, vec2 a1, vec2 a2, float alto1, float alto2) { return b2; }
vec3 calles(float cuanta, float mojado, float playa) { return vec3(1.0); }
#endif
