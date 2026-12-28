// Casas: las cuentas de pueblo3d.gd para que dos casas de un pueblo no se metan una en la otra. GPL-3.0-or-later.
//
// Son las mismas que estaban en el guion, con los mismos números: ahí una mudanza de un pueblo mezclado llegaba a 40 ms en un solo cuadro. Cada casa es un
// diccionario: d (su lugar), x y z (para dónde mira), c y m (en cada altura, el centro y la mitad de su planta), nueva, y va (cuánto se corre).
// Un par son dos números seguidos: el lugar de cada una en la lista.
#pragma once

#include <godot_cpp/classes/object.hpp>
#include <godot_cpp/variant/packed_float64_array.hpp>
#include <godot_cpp/variant/packed_int32_array.hpp>
#include <godot_cpp/variant/packed_vector3_array.hpp>
#include <godot_cpp/variant/typed_array.hpp>

class Casas : public godot::Object {
	GDCLASS(Casas, godot::Object)

public:
	// Los que están tan cerca que se podrían tocar
	static godot::PackedInt32Array vecinas(const godot::Array &casas);
	// Cuánto se pisa cada par
	static godot::PackedFloat64Array empujes(const godot::Array &casas, const godot::PackedInt32Array &pares);
	// Corre las nuevas ("va") hasta que no se pisen, o hasta donde se pueda. tope: cuánto se corre una, como mucho
	static void apartar(const godot::Array &casas, const godot::PackedInt32Array &pares, double tope);
	// Cuánto se pisan entre todas
	static double encima(const godot::Array &casas, const godot::PackedInt32Array &pares);
	// Lo que ocupa una malla, vista desde arriba, entre cada altura y la que sigue. caras: las de Mesh.get_faces()
	static godot::Array plantas(const godot::PackedVector3Array &caras, const godot::PackedFloat64Array &alturas);

protected:
	static void _bind_methods();
};
