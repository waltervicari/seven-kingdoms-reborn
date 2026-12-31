# Los retratos rehechos del panel. **Para que alguien tenga el suyo alcanza con dejar res://arte/interfaz/retratos/NOMBRE.webp**: se encuentra solo, en todos los lugares
# donde se lo ve, y no hay que tocar ningún guion. El que no tiene sigue con el ícono de 1997. Cómo se hace uno: arte/interfaz/retratos/LEEME.md.
# Las armas, los barcos y los edificios de «Construir» son fotos de sus modelos: arte/laminas/construir.sh botones las rehace todas.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name RetratosInterfaz
extends RefCounted

const CARPETA := "res://arte/interfaz/retratos/"
const VIVOS := "res://arte/interfaz/retratos_vivos/"
const EDIFICIOS := "res://arte/interfaz/edificios/"
const CARGOS: Array[String] = ["", "_general", "_rey", "_aldeano", "_constructor", "_minero", "_obrero", "_cientifico"]      # en el orden de Gente.ASPECTOS


## caravana, thor... y la gente, por su número de UNIT_* y su cargo: unidad1 (el soldado), unidad1_general, unidad1_minero. El cargo lo dice Gente.cargo(); sólo cuenta en la gente.
static func nombre(tipo: int, cargo := 0) -> String:
	return Unidades.NOMBRES[tipo] if Unidades.NOMBRES.has(tipo) else "unidad%d%s" % [tipo, CARGOS[cargo]]


## null si no está rehecho.
static func de(tipo: int, cargo := 0) -> Texture2D:
	var ruta := CARPETA + nombre(tipo, cargo) + ".webp"
	return load(ruta) if ResourceLoader.exists(ruta) else null


## El video en que respira, o "" si no tiene: las armas y los barcos se quedan quietos. Lo muestra RetratoVivo.
static func vivo(tipo: int, cargo := 0) -> String:
	var ruta := VIVOS + nombre(tipo, cargo) + ".ogv"
	return ruta if ResourceLoader.exists(ruta) else ""


## La foto de un edificio en «Construir». clave: la de su escena, la que da Entidades3D.clave_de(), así que la variante de una etnia trae la suya. color: el esquema del
## reino, de 1 a 7. Si a la variante todavía no le sacaron foto, la del que es igual para todos; null si no hay ninguna.
static func de_edificio(clave: String, color: int) -> Texture2D:
	for cual: String in [clave, clave.get_slice("_etnia", 0)]:
		var ruta := "%s%s_r%d.webp" % [EDIFICIOS, cual, color]
		if ResourceLoader.exists(ruta):
			return load(ruta)
	return null
