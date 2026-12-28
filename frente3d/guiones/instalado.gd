# Dónde está cada cosa cuando el juego se abre desde el instalador y no desde el repositorio (./sk instalador). Al exportarlo lleva la marca «instalado», y al
# lado del programa quedan juego/ (los datos, el 2D y sus bibliotecas), idiomas/ y, si se puso, musica/. En el repositorio, vacío: valen las rutas de siempre.
# Las partidas y las opciones van donde estaban: menu.gd y user://. GPL-3.0-or-later. Parte de 7k-moderno.
class_name Instalado
extends RefCounted


static func si() -> bool:
	return OS.has_feature("instalado")


## La ruta entera de algo que vino con el programa
static func en(que: String) -> String:
	return OS.get_executable_path().get_base_dir().path_join(que) if si() else ""


## Lo que hay que decirle a la simulación
static func opciones() -> Dictionary:
	return {"datos": en("juego/data"), "idiomas": en("idiomas")} if si() else {}


## Donde el juego original deja las partidas
static func partidas() -> String:
	var de := OS.get_environment("APPDATA") if OS.get_name() == "Windows" else OS.get_environment("HOME").path_join(".local/share")
	return de.replace("\\", "/").path_join("7kfans.com/7kaa")


## La música tiene otra licencia y puede no venir: también vale la que alguien dejó junto a sus partidas
static func musica() -> String:
	for carpeta: String in ([en("musica"), partidas().path_join("MUSIC")] if si() else []):
		if FileAccess.file_exists(carpeta.path_join("WAR.WAV")):
			return carpeta
	return ""


## Sin Vulkan, Godot sigue con OpenGL y el mundo se ve roto sin decir por qué: que lo diga, y cómo se arregla. La vista clásica en 2D anda igual
static func avisar_sin_vulkan(idioma: String) -> void:
	if not si() or RenderingServer.get_current_rendering_method() != "gl_compatibility":
		return
	var en_linux := OS.get_name() == "Linux"
	var texto: String = {"es": "El juego en 3D necesita Vulkan, y en esta PC no anda: el mapa se va a ver mal. Hay que instalar el controlador de la placa de video%s.",
		"de": "Das 3D-Spiel benötigt Vulkan, das auf diesem PC nicht läuft: Die Karte wird fehlerhaft dargestellt. Bitte den Grafiktreiber installieren%s.",
	}.get(idioma, "The 3D game needs Vulkan, which is not working on this PC: the map will look broken. Please install your graphics driver%s.")
	var cuales: String = {"es": " (en Ubuntu, Mint y Debian: libvulkan1 y mesa-vulkan-drivers, o el de NVIDIA)", "de": " (Ubuntu, Mint, Debian: libvulkan1 und mesa-vulkan-drivers, oder den von NVIDIA)",
	}.get(idioma, " (Ubuntu, Mint, Debian: libvulkan1 and mesa-vulkan-drivers, or the NVIDIA one)")
	var clasica: String = {"es": " La vista clásica en 2D funciona igual.", "de": " Die klassische 2D-Ansicht funktioniert trotzdem."}.get(idioma, " The classic 2D view still works.")
	OS.alert(texto % (cuales if en_linux else "") + (clasica if VistaClasica.hay() else ""), "Seven Kingdoms")
