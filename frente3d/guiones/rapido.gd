# Lo que está hecho dos veces, en GDScript y en Rust (frente3d/rust/LEEME.md): cuál se usa, y el que avisa si no dan lo mismo.
#
#   (nada)               las de Rust que están en DE_FABRICA; lo demás, con los guiones
#   --cuentas=rust       todas las de Rust. Si la biblioteca no está, las de GDScript, sin decir nada
#   --cuentas=guion      las de GDScript, como siempre
#   --cuentas=las_dos    se muestran las de GDScript, y al lado corren las de Rust: cada número distinto se avisa con su cuadro y su unidad
#
# También SK_CUENTAS=..., para las pruebas. Una pieza se pide con pieza("Clase"): null quiere decir «hacelo como siempre». Nunca nombrar la clase de Rust en un
# guion: sin la biblioteca no compilaría.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Rapido
extends RefCounted

enum { GUION, RUST, LAS_DOS }

# Las piezas que van de fábrica, una por renglón: sólo las que ya dan igual y no tardan más (LEEME.md). Las otras, hasta entonces, con --cuentas=rust o las_dos
const DE_FABRICA: Array[StringName] = [
	&"Ubicar",      # 28-12
	&"Marcas",      # 28-12
	&"CuentasMinimapa",
	&"CuentasMapa",
]
const CON_GUION := ["--prueba=laminas", "--prueba=pelea", "--prueba=ver_pelea", "--todas_realistas"]      # ponen gente a mano o leen las filas por su orden: si no se dice otra cosa, con los guiones
const CUANTOS_AVISA := 20

static var modo := -1
static var sin_elegir := false        # nadie dijo cuáles: valen las de fábrica
static var distintos := 0            # números que no dieron igual
static var comparados := 0
static var avisos: Array[String] = []


static func elegido() -> int:
	if modo < 0:
		var dice := OS.get_environment("SK_CUENTAS")
		for a in OS.get_cmdline_user_args():
			if a.begins_with("--cuentas="):
				dice = a.get_slice("=", 1)
		if not dice and Array(OS.get_cmdline_user_args()).any(func(a: String) -> bool: return a in CON_GUION):
			dice = "guion"
		sin_elegir = dice not in ["guion", "rust", "las_dos"]
		modo = {"guion": GUION, "las_dos": LAS_DOS}.get(dice, RUST)
	return modo


## Si está la biblioteca. La busca donde la deja ./sk compilar y, en un juego instalado, en la carpeta «rapido» de al lado del programa; y la carga la primera vez que hace falta.
static func hay() -> bool:
	if ClassDB.class_exists(&"Ubicar"):
		return true
	var biblioteca := "rapido.dll" if OS.has_feature("windows") else "librapido.so"
	for carpeta: String in [ProjectSettings.globalize_path("res://bin/rapido"), OS.get_executable_path().get_base_dir().path_join("rapido")]:
		if carpeta and FileAccess.file_exists(carpeta.path_join("rapido.gdextension")) and FileAccess.file_exists(carpeta.path_join(biblioteca)):
			return GDExtensionManager.load_extension(carpeta.path_join("rapido.gdextension")) == GDExtensionManager.LOAD_STATUS_OK
	return false


## La pieza de Rust que se llama así, o null si no se la pidió o no está.
static func pieza(clase: StringName) -> Object:
	if elegido() == GUION or sin_elegir and clase not in DE_FABRICA:
		return null
	return ClassDB.instantiate(clase) if hay() and ClassDB.class_exists(clase) else null


## Con las dos a la par: a y b, los números de lo mismo. De quién son sólo se arma si hay que avisar.
static func comparar(que: String, cuadro: int, quien: int, guion: PackedFloat32Array, rust: PackedFloat32Array) -> void:
	comparados += guion.size()
	if guion == rust:
		return
	for k in maxi(guion.size(), rust.size()):
		var a: Variant = guion[k] if k < guion.size() else null
		var b: Variant = rust[k] if k < rust.size() else null
		if a != b:
			distintos += 1
			if avisos.size() < CUANTOS_AVISA:
				avisos.append("%s, cuadro %d, unidad %d, número %d: el guion da %s y Rust %s" % [que, cuadro, quien, k, a, b])
				print("DISTINTO ", avisos[-1])
