# De quién es cada lugar, pintado sobre el terreno: el 2D lo hace al pedir por segunda vez el mapa de reinos (minimapa3d.gd). Apagado no cuesta nada.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Territorio3D
extends MeshInstance3D


func _init() -> void:
	name = "Territorio"
	var cuadro := QuadMesh.new()
	cuadro.size = Vector2(2, 2)
	mesh = cuadro
	cast_shadow = SHADOW_CASTING_SETTING_OFF
	extra_cull_margin = 16384.0
	visible = false
	var m := ShaderMaterial.new()
	m.shader = load("res://sombreadores/territorio3d.gdshader")
	m.render_priority = 126            # justo antes de la niebla: lo que no se ve, tampoco se pinta
	material_override = m


func mirar(minimapa: Minimapa3D) -> void:
	visible = minimapa.modo == Minimapa3D.REINOS and minimapa.en_el_suelo and minimapa.territorio() != null
	if visible:
		var m := material_override as ShaderMaterial
		m.set_shader_parameter("territorio", minimapa.territorio())
		m.set_shader_parameter("colores", minimapa.entidades.colores)
