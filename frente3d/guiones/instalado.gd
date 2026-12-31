# Dónde está cada cosa cuando el juego se abre desde el instalador y no desde el repositorio (./sk instalador). Al exportarlo lleva la marca «instalado», y al
# lado del programa quedan juego/ (los datos, el 2D y sus bibliotecas), idiomas/ y, si se puso, musica/. En el repositorio, vacío: valen las rutas de siempre.
# Las partidas y las opciones van donde estaban: menu.gd y user://. GPL-3.0-or-later. Parte de 7k-moderno.
class_name Instalado
extends RefCounted


static func si() -> bool:
	return OS.has_feature("instalado")


## La de la Tienda de Microsoft: la actualiza la Tienda, y en su carpeta no se puede escribir. Lo dice un archivo que pone tienda.py
static func de_la_tienda() -> bool:
	return si() and FileAccess.file_exists(en("tienda.txt"))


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


const VENTANA_DE_ANTES := "7k-moderno"      # como se llamaba en la 1.0


## El acceso del menú de Linux dice cómo se llama la ventana, y si no es ése la barra de tareas no le pone nuestro ícono. En la 1.0 se llamaba de otra manera, y
## una actualización sólo cambia lo que está en la carpeta del juego: lo corrige el juego nuevo al abrir. Nada más que ese valor, y sólo si el acceso abre este juego
static func acomodar_acceso() -> void:
	if not si() or OS.get_name() != "Linux":
		return
	var casa := OS.get_environment("HOME")
	var datos := OS.get_environment("XDG_DATA_HOME")
	var ruta := (datos if datos else casa.path_join(".local/share")).path_join("applications/7k-moderno.desktop")      # igual que instalar.sh
	if not FileAccess.file_exists(ruta):
		return
	var es := FileAccess.get_file_as_bytes(ruta)
	var grupo := ""
	var abre := ""
	var donde := -1
	var desde := 0
	while desde < es.size():
		var fin := es.find(10, desde)
		if fin < 0:
			fin = es.size()
		var renglon := es.slice(desde, fin).get_string_from_utf8()
		if renglon.begins_with("["):
			grupo = renglon.strip_edges()
		elif grupo == "[Desktop Entry]" and renglon.contains("="):
			var vale := renglon.substr(renglon.find("=") + 1).strip_edges()
			match renglon.get_slice("=", 0).strip_edges():
				"Exec": abre = vale
				"StartupWMClass": donde = desde + renglon.find(VENTANA_DE_ANTES) if vale == VENTANA_DE_ANTES else -1
		desde = fin + 1
	if donde < 0 or not _abre_este(abre, casa):
		return
	var queda := es.slice(0, donde)
	queda.append_array(str(ProjectSettings.get_setting("application/config/name")).to_utf8_buffer())
	queda.append_array(es.slice(donde + VENTANA_DE_ANTES.length()))
	ruta = _de_verdad(ruta)      # si es un enlace, que lo siga siendo
	if not FileAccess.open(ruta, FileAccess.READ_WRITE):
		return
	# entero al lado, y recién entonces en su lugar: nunca queda a medias
	var nuevo := ruta.get_base_dir().path_join(".7k-moderno.desktop.nuevo")
	var f := FileAccess.open(nuevo, FileAccess.WRITE)
	if not f:
		return
	f.store_buffer(queda)
	f.close()
	FileAccess.set_unix_permissions(nuevo, FileAccess.get_unix_permissions(ruta))
	if FileAccess.get_file_as_bytes(nuevo) != queda or DirAccess.rename_absolute(nuevo, ruta) != OK:
		DirAccess.remove_absolute(nuevo)


# La ruta puede tener agregados de quien juega alrededor. La carpeta personal puede ser un enlace: el acceso la nombra por ahí, y el programa sabe la de verdad
static func _abre_este(abre: String, casa: String) -> bool:
	var yo := OS.get_executable_path()
	if _nombra(abre, yo):
		return true
	var instalado := casa.path_join(".local/opt/7k-moderno/7k-moderno")
	return _nombra(abre, instalado) and _de_verdad(instalado) == yo


static func _nombra(abre: String, programa: String) -> bool:
	for c in ["\\", "\"", "`", "$"]:      # como lo escribe instalar.sh
		programa = programa.replace(c, "\\\\" + c)
	programa = programa.replace("%", "%%")
	var k := abre.find(programa)
	var sigue := k + programa.length()
	return k >= 0 and (k == 0 or abre[k - 1] in "\"' =") and (sigue == abre.length() or abre[sigue] in "\"' ")


# Sin enlaces en el medio. A mano, porque OS.execute pasa por la terminal, y una carpeta con «$» en el nombre salía cambiada
static func _de_verdad(ruta: String) -> String:
	var d := DirAccess.open("/")
	for vez in 40:      # un enlace puede dar vueltas
		var camino := "/"
		var otra := ""
		for parte in ruta.split("/", false):
			var aca := camino.path_join(parte)
			if d and not otra and d.is_link(aca):
				var va := d.read_link(aca)
				aca = va if va.is_absolute_path() else camino.path_join(va).simplify_path()
				otra = aca
			camino = aca
		if not otra:
			break
		ruta = camino
	return ruta


## Sin Vulkan, Godot sigue con OpenGL y el mundo se ve roto sin decir por qué: que lo diga, y cómo se arregla. La vista clásica en 2D anda igual
static func avisar_sin_vulkan(idioma: String, hay_clasica: bool) -> void:
	if not si() or RenderingServer.get_current_rendering_method() != "gl_compatibility":
		return
	var en_linux := OS.get_name() == "Linux"
	var texto: String = {"es": "El juego en 3D necesita Vulkan, y en esta PC no anda: el mapa se va a ver mal. Hay que instalar el controlador de la placa de video%s.",
		"de": "Das 3D-Spiel benötigt Vulkan, das auf diesem PC nicht läuft: Die Karte wird fehlerhaft dargestellt. Bitte den Grafiktreiber installieren%s.",
		"it": "Il gioco in 3D ha bisogno di Vulkan, che su questo PC non funziona: la mappa si vedrà male. Bisogna installare il driver della scheda grafica%s.",
	}.get(idioma, "The 3D game needs Vulkan, which is not working on this PC: the map will look broken. Please install your graphics driver%s.")
	var cuales: String = {"es": " (en Ubuntu, Mint y Debian: libvulkan1 y mesa-vulkan-drivers, o el de NVIDIA)", "de": " (Ubuntu, Mint, Debian: libvulkan1 und mesa-vulkan-drivers, oder den von NVIDIA)",
		"it": " (Ubuntu, Mint, Debian: libvulkan1 e mesa-vulkan-drivers, o quello di NVIDIA)",
	}.get(idioma, " (Ubuntu, Mint, Debian: libvulkan1 and mesa-vulkan-drivers, or the NVIDIA one)")
	var clasica: String = {"es": " La vista clásica en 2D funciona igual.", "de": " Die klassische 2D-Ansicht funktioniert trotzdem.", "it": " La vista classica in 2D funziona lo stesso."}.get(idioma, " The classic 2D view still works.")
	OS.alert(texto % (cuales if en_linux else "") + (clasica if hay_clasica else ""), "Seven Kingdoms")
