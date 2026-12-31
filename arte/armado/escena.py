"""Pasa la escena de un edificio simple a una por piezas. Uso: python3 arte/armado/escena.py frente3d/escenas/edificios/edificio6.tscn [más escenas...]

Cambia el guion por edificio_vivo.gd, agrega el nodo Piezas, con los archivos NOMBRE_piezas del modelo que ya tiene, y saca los fuego_1, fuego_2...: de dónde sale
el humo lo dicen los FOCOS de la obra, que imprime para copiarlos, ya en ejes de Blender. Lo demás, como está: Trabajando, las luces, lo que gira. Correrlo
de nuevo no cambia nada. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import re
import sys

SIMPLE, VIVO, PIEZAS = ("res://guiones/%s.gd" % n for n in ("edificio3d", "edificio_vivo", "piezas3d"))

for archivo in sys.argv[1:]:
    s = open(archivo).read()
    if PIEZAS in s:
        print(f"{archivo}: ya estaba")
        continue
    if f'"{SIMPLE}"' not in s:
        raise SystemExit(f"{archivo}: su guion no es {SIMPLE}: hay que pasarla a mano")
    s = s.replace(f'"{SIMPLE}"', f'"{VIVO}"')
    sobran = [n for n in ("Obra", "Ruina", "Dano1", "Dano2") if f'[node name="{n}"' in s]
    if sobran:
        raise SystemExit(f"{archivo}: tiene {', '.join(sobran)}, que con piezas no van: hay que sacarlos a mano")
    numero = re.search(r'\[node name="Modelo" parent="\." instance=ExtResource\("([^"]+)"\)', s).group(1)
    modelo = re.search(r'\[ext_resource type="PackedScene" path="res://([^"]+)\.glb" id="%s"\]' % re.escape(numero), s).group(1)
    focos = []

    def foco(m):
        x, y, z = (float(q) for q in re.search(r"Vector3\(([^)]*)\)", m.group(0)).group(1).split(","))
        focos.append((x, -z or 0.0, y, 1.0))
        return ""
    s = re.sub(r'\[node name="fuego_\d+"[^\[]*', foco, s)
    a, b = "piezas_guion", "piezas_material"
    ultimo = list(re.finditer(r"^\[ext_resource .*\]\n", s, re.M))[-1].end()
    s = s[:ultimo] + f'[ext_resource type="Script" path="{PIEZAS}" id="{a}"]\n[ext_resource type="Material" path="res://{modelo}_piezas.tres" id="{b}"]\n' + s[ultimo:]
    s = s.rstrip("\n") + f'\n\n[node name="Piezas" type="Node3D" parent="."]\nscript = ExtResource("{a}")\ndatos = "res://{modelo}_piezas"\nmaterial = ExtResource("{b}")\n'
    open(archivo, "w").write(s)
    print(f"{archivo}: por piezas, con {modelo}_piezas. Sus focos: {focos}")
