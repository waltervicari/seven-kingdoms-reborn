# Los retratos rehechos del panel. **Para que alguien tenga el suyo alcanza con dejar res://arte/interfaz/retratos/NOMBRE.webp**: se encuentra solo, en todos los lugares
# donde se lo ve, y no hay que tocar ningún guion. El que no tiene sigue con el ícono de 1997. Cómo se hace uno: arte/interfaz/retratos/LEEME.md.
# Las armas, los barcos y los edificios de «Construir» son fotos de sus modelos: arte/laminas/construir.sh botones las rehace todas.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name RetratosInterfaz
extends RefCounted

const CARPETA := "res://arte/interfaz/retratos/"
const EDIFICIOS := "res://arte/interfaz/edificios/"
const RANGOS: Array[String] = ["", "_general", "_rey"]      # RANK_*


## caravana, thor... y la gente, por su número de UNIT_*: unidad1, unidad1_general, unidad1_rey.
static func nombre(tipo: int, rango := 0) -> String:
	return Unidades.NOMBRES.get(tipo, "unidad%d" % tipo) + RANGOS[clampi(rango, 0, 2)]


## null si no está rehecho.
static func de(tipo: int, rango := 0) -> Texture2D:
	var ruta := CARPETA + nombre(tipo, rango) + ".webp"
	return load(ruta) if ResourceLoader.exists(ruta) else null


## La foto de un edificio en «Construir». clave: la de su escena, la que da Entidades3D.ficha(), así que la variante de una etnia trae la suya. color: el esquema del
## reino, de 1 a 7. Si a la variante todavía no le sacaron foto, la del que es igual para todos; null si no hay ninguna.
static func de_edificio(clave: String, color: int) -> Texture2D:
	for cual: String in [clave, clave.get_slice("_etnia", 0)]:
		var ruta := "%s%s_r%d.webp" % [EDIFICIOS, cual, color]
		if ResourceLoader.exists(ruta):
			return load(ruta)
	return null
