# El logo dibujado como curvas: cada letra es un contorno hecho a mano, con el del original (M_MAIN, de I_IF.RES) de plantilla. Ningún píxel del viejo
# entra en el nuevo. Las medidas son de esa imagen a ocho veces su tamaño, con el origen en (178, 10); y para abajo.
#   python3 arte/menus/logo_letras.py salida.png     las dibuja encima del original, para controlar
# GPL-2.0-or-later: deriva de un dibujo de Enlight Software. Parte de 7k-moderno.
import re

MITAD = 1784                   # las letras de la derecha se midieron desde ahí

GRANDES = {                    # KINGDOMS
    "K": (0, """M 46 493 L 232 493 C 197 505 181 520 181 550 L 181 730 L 338 560 C 362 532 345 508 292 493 L 466 493 C 445 535 412 545 386 560 C 366 572 350 594 335 614
             L 266 706 C 258 717 260 726 268 736 L 398 898 C 440 952 492 994 552 1019 C 480 1016 408 994 366 946 L 216 762 C 206 750 196 746 180 756 L 178 950 C 180 985 195 1002 226 1019
             L 42 1019 C 84 998 105 985 106 950 L 111 550 C 111 520 92 505 46 493 Z"""),
    "I": (0, "M 486 493 L 666 493 C 627 505 613 520 613 550 L 613 866 C 613 902 627 922 656 940 L 488 940 C 530 922 548 902 550 866 L 553 550 C 553 520 540 505 486 493 Z"),
    "N": (0, """M 664 493 L 772 493 L 1036 812 L 1040 560 C 1040 520 1030 505 984 493 L 1128 493 C 1096 505 1091 520 1091 555 L 1089 946 C 1062 930 1050 922 1030 900 L 765 590
             L 763 880 C 765 912 780 926 810 940 L 652 940 C 695 922 712 905 714 870 L 730 570 C 730 535 705 505 664 493 Z"""),
    "G": (0, """M 1521 491 C 1480 487 1440 484 1400 484 C 1240 484 1134 570 1134 710 C 1134 846 1250 938 1396 938 C 1460 938 1520 924 1570 906 L 1572 704 L 1444 704 C 1480 720 1497 735 1497 765
             L 1497 858 C 1497 880 1465 892 1410 892 C 1300 892 1216 800 1216 684 C 1216 582 1290 523 1390 523 C 1440 523 1490 530 1521 548 Z"""),
    "D": (0, """M 1578 493 L 1795 493 C 1935 493 2013 590 2013 710 C 2013 842 1925 936 1780 936 L 1580 940 C 1612 922 1623 905 1623 870 L 1623 560 C 1623 520 1610 505 1578 493 Z
             M 1696 542 L 1696 852 C 1696 880 1710 892 1740 892 L 1775 892 C 1880 892 1937 812 1937 714 C 1937 602 1880 530 1770 530 L 1712 530 C 1700 530 1696 533 1696 542 Z"""),
    "O": (MITAD, """M 480 484 C 625 484 730 575 730 705 C 730 838 632 940 484 940 C 338 940 231 846 231 716 C 231 584 334 484 480 484 Z
             M 474 522 C 372 522 309 596 309 694 C 309 806 386 895 490 895 C 590 895 651 822 651 724 C 651 612 576 522 474 522 Z"""),
    "M": (MITAD, """M 772 493 L 914 493 L 1046 798 L 1164 493 L 1310 493 C 1270 505 1253 515 1257 555 L 1301 868 C 1306 905 1320 924 1350 940 L 1174 940 C 1214 922 1232 905 1230 880 L 1207 590
             C 1204 562 1190 560 1180 582 L 1048 897 L 1038 897 L 880 588 C 868 562 852 560 850 588 L 824 880 C 822 905 842 924 876 940 L 718 940 C 758 922 770 905 774 870 L 815 555 C 820 515 805 502 772 493 Z"""),
    "S": (MITAD, """M 1702 497 C 1660 489 1610 484 1560 484 C 1440 484 1371 540 1371 625 C 1371 702 1430 748 1520 784 C 1600 816 1650 834 1650 882 C 1650 936 1600 965 1535 965 C 1460 965 1400 935 1354 884
             L 1384 994 C 1430 1006 1480 1013 1530 1013 C 1655 1013 1736 935 1736 835 C 1736 755 1670 720 1580 683 C 1500 650 1451 638 1451 593 C 1451 545 1500 522 1560 522 C 1610 522 1650 531 1666 546 Z"""),
}
MEDIANAS = {                   # SEVEN
    "E": (0, """M 866 142 L 1033 142 L 1033 197 C 1016 179 1000 172 975 172 L 950 172 C 942 172 940 176 940 185 L 940 246 L 985 246 C 1000 246 1006 243 1014 237 L 1014 307 C 1003 286 992 280 975 280 L 940 280
             L 940 350 C 940 370 950 376 970 376 L 1000 376 C 1030 376 1046 368 1070 346 L 1053 410 L 905 410 C 895 410 885 414 868 422 C 888 402 893 385 893 365 L 893 190 C 893 165 885 152 866 142 Z"""),
    "V": (0, """M 1628 138 L 1726 138 C 1711 150 1712 165 1718 185 L 1792 354 L 1850 190 C 1856 165 1845 150 1816 138 L 1916 138 C 1896 150 1888 165 1880 185 L 1798 448 C 1770 436 1752 420 1742 392 L 1662 185
             C 1655 162 1648 148 1628 138 Z"""),
}
CHICAS = {                     # ANCIENT ADVERSARIES: las que no están arriba
    "A": (0, """M 604 1070 L 650 1070 L 692 1200 C 698 1222 704 1238 720 1248 L 638 1248 C 654 1238 660 1228 654 1208 L 646 1184 L 590 1184 L 581 1208 C 575 1228 582 1238 598 1248 L 543 1248 C 561 1238 570 1222 578 1200
             L 612 1105 C 616 1092 614 1080 604 1070 Z M 617 1112 L 598 1162 L 639 1162 Z"""),
    "C": (0, """M 1037 1075 C 1015 1070 995 1067 975 1067 C 925 1067 891 1108 891 1160 C 891 1215 930 1252 980 1252 C 1002 1252 1022 1247 1035 1241 L 1043 1203 C 1028 1222 1008 1231 988 1231 C 949 1231 926 1200 926 1155
             C 926 1112 946 1089 975 1089 C 1000 1089 1020 1095 1034 1114 Z"""),
    "T": (0, """M 1372 1073 L 1507 1073 L 1501 1108 C 1490 1095 1480 1093 1462 1093 L 1456 1093 L 1456 1215 C 1456 1230 1463 1240 1478 1248 L 1406 1248 C 1420 1240 1426 1230 1426 1215 L 1426 1093 L 1415 1093
             C 1395 1093 1385 1096 1372 1108 Z"""),
    "R": (MITAD, """M 398 1073 L 462 1073 C 498 1073 517 1092 517 1118 C 517 1142 500 1159 479 1167 L 515 1215 C 524 1228 534 1240 550 1248 L 506 1251 C 495 1247 488 1238 480 1226 L 446 1173 L 442 1173 L 442 1215
             C 442 1232 447 1240 460 1248 L 396 1248 C 408 1240 412 1232 412 1215 L 412 1100 C 412 1088 408 1080 398 1073 Z
             M 442 1096 L 442 1155 L 452 1155 C 474 1155 486 1142 486 1122 C 486 1103 474 1092 455 1092 L 446 1092 C 443 1092 442 1093 442 1096 Z"""),
    "I": (0, "M 1040 1073 L 1092 1073 C 1083 1080 1081 1088 1081 1098 L 1081 1218 C 1081 1232 1084 1240 1093 1248 L 1039 1248 C 1048 1240 1051 1232 1051 1218 L 1051 1098 C 1051 1088 1049 1080 1040 1073 Z"),
    "N": (0, """M 726 1073 L 765 1073 L 855 1188 L 856 1100 C 856 1086 852 1078 840 1073 L 892 1073 C 882 1078 880 1086 880 1100 L 880 1254 C 868 1250 862 1246 854 1236 L 758 1112 L 758 1218 C 758 1234 762 1242 774 1248
             L 722 1248 C 732 1242 736 1234 736 1218 L 738 1102 C 738 1088 735 1080 726 1073 Z"""),
    "E": (0, """M 1102 1073 L 1204 1073 L 1204 1108 C 1194 1096 1184 1093 1170 1093 L 1146 1093 C 1141 1093 1140 1095 1140 1100 L 1140 1145 L 1168 1145 C 1178 1145 1183 1143 1189 1138 L 1189 1182 C 1183 1170 1176 1167 1166 1167 L 1140 1167
             L 1140 1210 C 1140 1224 1146 1228 1160 1228 L 1176 1228 C 1194 1228 1206 1222 1219 1208 L 1210 1248 L 1101 1248 C 1108 1242 1111 1234 1111 1220 L 1111 1098 C 1111 1086 1108 1078 1102 1073 Z"""),
    "D": (MITAD, """M -40 1073 L 40 1073 C 95 1073 124 1108 124 1158 C 124 1212 90 1248 36 1248 L -41 1248 C -32 1240 -28 1232 -28 1216 L -28 1100 C -28 1088 -31 1080 -40 1073 Z
             M 2 1098 L 2 1218 C 2 1226 8 1229 18 1229 L 32 1229 C 72 1229 93 1200 93 1160 C 93 1118 70 1092 30 1092 L 10 1092 C 4 1092 2 1093 2 1098 Z"""),
    "V": (MITAD, """M 118 1073 L 176 1073 C 167 1079 166 1086 170 1096 L 210 1198 L 240 1100 C 244 1086 240 1078 230 1073 L 278 1073 C 267 1079 262 1088 258 1100 L 208 1256 L 200 1256 L 138 1102 C 133 1088 128 1080 118 1073 Z"""),
    "S": (MITAD, """M 650 1075 C 634 1069 618 1067 604 1067 C 572 1067 552 1086 552 1114 C 552 1140 572 1154 600 1166 C 624 1176 636 1184 636 1200 C 636 1220 620 1231 598 1231 C 578 1231 560 1222 546 1204
             L 555 1243 C 570 1249 584 1252 600 1252 C 640 1252 667 1230 667 1196 C 667 1168 646 1154 616 1141 C 592 1131 581 1124 581 1110 C 581 1096 592 1088 610 1088 C 626 1088 638 1094 647 1108 Z"""),
}

# REBORN, lo nuestro: la R, la E y la N de abajo, la O de KINGDOMS achicada, y la B hecha con las mismas proporciones, que en el logo no hay
LA_B = """M 0 1073 L 62 1073 C 94 1073 110 1088 110 1112 C 110 1132 99 1146 83 1153 C 107 1158 121 1174 121 1199 C 121 1230 98 1248 62 1248 L 0 1248 C 10 1240 14 1232 14 1215 L 14 1100
          C 14 1088 10 1080 0 1073 Z M 44 1096 L 44 1145 L 54 1145 C 70 1145 79 1135 79 1119 C 79 1102 70 1092 54 1092 L 48 1092 C 45 1092 44 1093 44 1096 Z
          M 44 1165 L 44 1218 C 44 1226 48 1229 56 1229 L 62 1229 C 80 1229 89 1216 89 1197 C 89 1176 78 1165 58 1165 Z"""


def reborn(aire=22):
    """[contornos] de las seis letras, con el medio en (0, 0) y 175 de alto"""
    salen, x = [], 0.0
    for l in "REBORN":
        cs = camino(LA_B) if l == "B" else acomodar(camino(GRANDES["O"][1]), (0, 182), (1067, 1253)) if l == "O" else camino(CHICAS[l][1])
        xs = [q[0] for c in cs for q in aplanar(c)]
        corre = x - min(xs)
        salen.append([[(q[0] + corre, q[1] - 1160.5) for q in aplanar(c)] for c in cs])
        x += max(xs) - min(xs) + aire
    medio = (x - aire) / 2
    return [[[(a - medio, b) for a, b in c] for c in cs] for cs in salen]


# Qué va en cada lugar: (grupo, letra, corrimiento en x[, ancho nuevo entre x1 y x2, alto nuevo entre y1 e y2]) sobre donde se la midió
KINGDOMS = [("K",), ("I",), ("N",), ("G",), ("D",), ("O",), ("M",), ("S",)]
SEVEN = [("S", GRANDES, (74, 281), (134, 412)), ("E", MEDIANAS, None, None), ("V", MEDIANAS, None, None), ("E", MEDIANAS, (MITAD + 700, MITAD + 899), None), ("N", GRANDES, (MITAD + 1414, MITAD + 1704), (142, 428))]
ABAJO = [("A", 0), ("N", 0), ("C", 0), ("I", 0), ("E", 0), ("N", 494), ("T", 0),
         ("A", 1028), ("D", 0), ("V", 0), ("E", MITAD + 286 - 1102), ("R", 0), ("S", 0), ("A", MITAD + 668 - 543), ("R", 448), ("I", MITAD + 1002 - 1040), ("E", MITAD + 1071 - 1102), ("S", 625)]
BARRA = [(44, 229), (3528, 229), (3528, 328), (44, 328)]
PUNTAS = [[(44, 76), (108, 229), (44, 229)], [(3528, 76), (3528, 229), (3464, 229)]]
TRIANGULO = [(1526, 46), (2050, 46), (1788, 628)]
ANCHO, ALTO = 446 * 8, 162 * 8


def camino(que, dx=0):
    """'M x y L x y C ... Z' -> [[(punto, manija de llegada, manija de salida), ...], ...]"""
    salen, este = [], []
    for letra, numeros in re.findall(r"([MLCZ])([^MLCZ]*)", que):
        n = [float(v) for v in numeros.split()]
        p = [(n[k] + dx, n[k + 1]) for k in range(0, len(n), 2)]
        if letra == "M":
            este = [[p[0], None, None]]
        elif letra == "L":
            este.append([p[0], None, None])
        elif letra == "C":
            este[-1][2] = p[0]
            este.append([p[2], p[1], None])
        else:
            if este[-1][0] == este[0][0]:      # vuelve al principio con una curva
                este[0][1] = este.pop()[1]
            salen.append(este)
    return salen


def acomodar(cs, x=None, y=None):
    todos = [p for c in cs for p, _, _ in c]
    x1, x2 = min(p[0] for p in todos), max(p[0] for p in todos)
    y1, y2 = min(p[1] for p in todos), max(p[1] for p in todos)
    def va(p):
        if p is None:
            return None
        return ((p[0] - x1) / (x2 - x1) * (x[1] - x[0]) + x[0] if x else p[0], (p[1] - y1) / (y2 - y1) * (y[1] - y[0]) + y[0] if y else p[1])
    return [[[va(p) for p in punto] for punto in c] for c in cs]


def letras():
    """[(renglón, letra, contornos)]"""
    r = []
    for (l,) in KINGDOMS:
        r.append(("kingdoms", l, camino(GRANDES[l][1], GRANDES[l][0])))
    for l, de, x, y in SEVEN:
        r.append(("seven", l, acomodar(camino(de[l][1], de[l][0]), x, y)))
    for l, dx in ABAJO:
        r.append(("abajo", l, camino(CHICAS[l][1], CHICAS[l][0] + dx)))
    return r


def aplanar(c, pasos=12):
    p = []
    for k, (a, _, sale) in enumerate(c):
        b, entra, _ = c[(k + 1) % len(c)]
        p.append(a)
        if sale or entra:
            m, n = sale or a, entra or b
            for j in range(1, pasos):
                t = j / pasos
                p.append(tuple((1 - t) ** 3 * a[e] + 3 * (1 - t) ** 2 * t * m[e] + 3 * (1 - t) * t * t * n[e] + t ** 3 * b[e] for e in (0, 1)))
    return p


if __name__ == "__main__":
    import pathlib, sys
    from PIL import Image, ImageDraw
    viejo = Image.open(pathlib.Path(__file__).parents[1] / "interfaz/limpias/I_IF/M_MAIN.png").convert("RGB").crop((178, 10, 624, 172)).resize((ANCHO, ALTO), Image.LANCZOS)
    d = ImageDraw.Draw(viejo)
    for forma in (BARRA, TRIANGULO, *PUNTAS):
        d.line([*forma, forma[0]], fill=(0, 255, 255), width=3)
    for _, _, cs in letras():
        for c in cs:
            p = aplanar(c)
            d.line([*p, p[0]], fill=(255, 0, 200), width=4)
    viejo.resize((ANCHO // 2, ALTO // 2), Image.LANCZOS).save(sys.argv[1])
