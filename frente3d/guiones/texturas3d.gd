# Las texturas en la calidad baja, a la mitad: ocupan la cuarta parte de la memoria de la placa. No hay otra versión de cada archivo: Godot guarda cada
# textura con todos sus tamaños, uno la mitad del otro, y acá se vuelve a leer del disco desde el segundo. Se cambia adentro de la placa, donde ya está
# (texture_replace): ni los materiales ni quien los usa se enteran. De vuelta, lo mismo con el archivo entero.
#
# Entran las de los modelos y las del suelo, de 1024 para arriba y comprimidas. Los mapas del mundo y el ruido, nunca: ésos dicen cosas. Y tampoco nada de la
# interfaz (paneles, menús, láminas, retratos, fotos, cursor): se recorta con medidas fijas, y a la mitad los marcos quedan corridos y sin filete (G-108). Por eso
# se nombran las carpetas que sí, las DEL_MUNDO: una nueva queda entera hasta que se la sume acá. Lo comprueba probar niveles3d.
# Las de la gente (arte/personas) van aparte: con las diez etnias enteras, el juego pasaría de 1 GB. En la media van todas a la mitad (825 MB); en la alta,
# entero sólo el color de la piel, la ropa y el pelo: el relieve y el brillo, a la mitad, no se distinguen ni de cerca.
#
# Lo llama nitidez3d.gd al cambiar el nivel, y cada tanto en la baja, por lo que se haya cargado después. GPL-3.0-or-later. Parte de 7k-moderno.
class_name Texturas3D

const CARPETA := "res://arte"
const DEL_MUNDO: Array[String] = ["edificios", "etnias", "gente", "normandos", "objetos", "obra", "personas", "restos", "terreno", "unidades"]
const PERSONAS := "res://arte/personas/"
const DESDE := 1024
const CABEZA := 36          # lo que hay antes de la primera imagen en un .ctex o un .ctexarray de Godot 4 (CompressedTexture2D::_load_data)

static var _rutas: PackedStringArray = []
static var _a_la_mitad := {}                 # ruta -> true


## Si ésa va a la mitad en este nivel.
static func a_la_mitad(ruta: String) -> bool:
	if not es_del_mundo(ruta):
		return false
	if Nivel3D.de("texturas_a_la_mitad"):
		return true
	var cuales: int = Nivel3D.de("personas_a_la_mitad") if ruta.begins_with(PERSONAS) else 0
	return cuales == 2 or cuales == 1 and not "_color" in ruta


static func es_del_mundo(ruta: String) -> bool:
	return ruta.trim_prefix(CARPETA + "/").get_slice("/", 0) in DEL_MUNDO


## Lleva todas las que están cargadas al tamaño que toca. Devuelve cuántas cambió.
static func acomodar() -> int:
	if RenderingServer.get_rendering_device() == null:      # sin placa no hay nada que achicar
		return 0
	if _rutas.is_empty():
		for c in DEL_MUNDO:
			_buscar(CARPETA.path_join(c))
	var van := 0
	for r in _rutas:
		var mitad := a_la_mitad(r)
		if not ResourceLoader.has_cached(r):
			_a_la_mitad.erase(r)                 # se soltó: la próxima vez entra entera
		elif _a_la_mitad.has(r) != mitad and _cambiar(load(r), mitad):
			van += 1
			if mitad:
				_a_la_mitad[r] = true
			else:
				_a_la_mitad.erase(r)
	return van


static func _buscar(carpeta: String) -> void:
	for d in DirAccess.get_directories_at(carpeta):
		_buscar(carpeta.path_join(d))
	for a in DirAccess.get_files_at(carpeta):
		if not a.ends_with(".import"):
			continue
		var c := ConfigFile.new()
		if c.load(carpeta.path_join(a)) == OK and c.get_value("remap", "importer", "") in ["texture", "2d_array_texture"] and c.get_value("remap", "metadata", {}).get("vram_texture", false):      # y no compress/mode: al exportar, Godot saca [params]
			_rutas.append(carpeta.path_join(a.trim_suffix(".import")))


static func _cambiar(t: Texture, mitad: bool) -> bool:
	var f := FileAccess.open(t.load_path, FileAccess.READ)      # la importada, que es la que eligió Godot para esta placa
	if f == null or t.get_width() < DESDE and t.get_height() < DESDE:
		return false
	f.seek(CABEZA)
	var capas: Array[Image] = []
	for k in t.get_layers() if t is TextureLayered else 1:
		var i := _leer(f, 1 if mitad else 0)
		if i == null:
			return false
		capas.append(i)
	var nueva := RenderingServer.texture_2d_layered_create(capas, RenderingServer.TEXTURE_LAYERED_2D_ARRAY) if t is TextureLayered else RenderingServer.texture_2d_create(capas[0])
	RenderingServer.texture_replace(t.get_rid(), nueva)
	return true


# Una imagen comprimida para la placa, sin sus primeros tamaños
static func _leer(f: FileAccess, saltea: int) -> Image:
	var clase := f.get_32()
	var ancho := f.get_16()
	var alto := f.get_16()
	var tamanos := f.get_32()
	var formato := f.get_32() as Image.Format
	if clase != 0 or tamanos < saltea or not formato in [Image.FORMAT_DXT1, Image.FORMAT_DXT5, Image.FORMAT_RGTC_R, Image.FORMAT_RGTC_RG, Image.FORMAT_BPTC_RGBA]:
		return null
	var por_bloque := 8 if formato in [Image.FORMAT_DXT1, Image.FORMAT_RGTC_R] else 16
	var bytes := func(k: int) -> int: return ceili(maxi(ancho >> k, 1) / 4.0) * ceili(maxi(alto >> k, 1) / 4.0) * por_bloque
	for k in saltea:
		f.seek(f.get_position() + bytes.call(k))
	var quedan := 0
	for k in range(saltea, tamanos + 1):
		quedan += bytes.call(k)
	return Image.create_from_data(ancho >> saltea, alto >> saltea, tamanos > saltea, formato, f.get_buffer(quedan))
