"""Lista de corte y optimizador de corte: lógica pura (sin FreeCAD).

Cubre la capa `core/`: lectura del CSV, expansión a piezas unitarias,
cantos, reglas de extracción de contenedores, y el empaquetado MaxRects.

El mueble de referencia es un COCO_4C de 600 x 720 x 580 mm, espesor 18 mm,
con una división vertical y valores por defecto (tapa externa, base
interna, fondo delgado de calibre 6 mm, ranura de 3 mm). Sus medidas se
calculan a mano aquí y se contrastan con el COCO real en
`tests/test_lista_corte_coco_ejemplo.py`.

Cálculo a mano (mm):
  Laterales (x2): fondo 580 x alto 720 - 18 (tapa externa resta un espesor)
                  = 580 x 702.
  Base:           ancho 600 - 2 x 18 (base interna) = 564 x fondo 580.
  Techo:          ancho 600 (tapa externa) x fondo 580 = 600 x 580.
  Fondo (6 mm):   cavidad 564 + 2 x 3 = 570 x cavidad alto (720 - 36) + 6
                  = 690.
  División:       fondo - calibre 6 - ranura 3 = 571 (largo) x cavidad alto
                  684 (ancho), espesor 18.

  Superficie de las piezas de 18 mm: 2 x 407160 + 327120 + 348000 + 390564
                                     = 1880004 mm2.
  Superficie del fondo de 6 mm:      570 x 690 = 393300 mm2.
  Tablero 2440 x 1830 = 4465200 mm2. Aprovechamiento de 18 mm:
  1880004 / 4465200 = 42.1 %.
"""

import csv
import os
import random
import tempfile
import unittest

from freecad.vdo.core import optimizer_core as opt
from freecad.vdo.core import optimizer_core_resumen as resumen_mod
from freecad.vdo.core import optimizer_lista_corte as lista

CABECERA = ["Length", "Width", "Thickness", "Quantity", "Material", "Name",
            "Unit Cost", "Total Cost", "Edge N", "Edge S", "Edge E", "Edge W",
            "Group", "Operation"]

MELAMINA = "melamina_standar"
TABLERO_W, TABLERO_H = 2440.0, 1830.0


def _fila(largo, ancho, espesor, cantidad, nombre, cantos=("FX",) * 4):
    fila = [largo, ancho, espesor, cantidad, MELAMINA, nombre, "0.00", "0.00"]
    fila += list(cantos) + ["", ""]
    return fila


def _escribir_csv(filas):
    """Escribe un CSV temporal con cabecera y filas; devuelve la ruta."""
    fd, ruta = tempfile.mkstemp(suffix=".csv")
    with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(CABECERA)
        for fila in filas:
            w.writerow(fila)
    return ruta


def _piezas_coco_ejemplo():
    """Las seis piezas del COCO de referencia, como salen de la lista de corte."""
    return [
        _fila(580, 702, 18, 2, "COCO_4C_Lateral_Izq",
              ("FX", "FX", "FX", "RIG")),
        _fila(564, 580, 18, 1, "COCO_4C_Base", ("FX", "RIG", "FX", "FX")),
        _fila(600, 580, 18, 1, "COCO_4C_Techo", ("FX", "RIG", "FX", "FX")),
        _fila(571, 684, 18, 1, "COCO_4C_Division_X_col_002",
              ("FX", "FX", "FX", "RIG")),
        _fila(570, 690, 6, 1, "COCO_4C_Fondo"),
    ]


class TestLecturaCsv(unittest.TestCase):
    def test_ignora_fila_total_y_lee_cantos(self):
        ruta = _escribir_csv([
            _fila(580, 702, 18, 2, "Lateral", ("FX", "FX", "FX", "rig")),
            [],
            ["TOTAL COSTO MATERIAL", "", "", "", "", "", "", "12.00"],
        ])
        try:
            piezas = lista.read_cutting_csv(ruta)
        finally:
            os.remove(ruta)
        self.assertEqual(len(piezas), 1)
        p = piezas[0]
        self.assertEqual((p["length"], p["width"], p["thickness"]), (580.0, 702.0, 18.0))
        self.assertEqual(p["qty"], 2)
        self.assertEqual(p["cantos"]["oeste"], "RIG")
        self.assertEqual(p["cantos"]["norte"], "FX")

    def test_expand_pieces_numera_unidades(self):
        parts = [{"name": "Estante", "length": 500.0, "width": 300.0,
                  "thickness": 18.0, "qty": 3, "material": MELAMINA,
                  "cantos": {}}]
        piezas = lista.expand_pieces(parts)
        self.assertEqual([p["name"] for p in piezas],
                         ["Estante #1", "Estante #2", "Estante #3"])
        self.assertEqual({(p["w"], p["h"]) for p in piezas}, {(300.0, 500.0)})


class TestCantos(unittest.TestCase):
    def test_descontar_cantos_resta_solo_el_borde_correspondiente(self):
        # Norte/Sur restan sobre el ancho (w); Este/Oeste sobre el largo (h).
        pieza = {"w": 300.0, "h": 500.0,
                 "cantos": {"norte": "RIG", "sur": "FX",
                            "este": "FX", "oeste": "SMRG"}}
        self.assertEqual(lista._medidas_corte(pieza, descontar_cantos=True), (298.0, 499.0))
        self.assertEqual(lista._medidas_corte(pieza, descontar_cantos=False), (300.0, 500.0))


class TestReglasDeExtraccion(unittest.TestCase):
    def test_paneles_json_vacio_y_valido(self):
        self.assertEqual(lista.paneles_desde_json(""), [])
        self.assertEqual(lista.paneles_desde_json(None), [])
        self.assertEqual(lista.paneles_desde_json('[{"nombre": "A"}]'), [{"nombre": "A"}])

    def test_paneles_json_invalido_lanza_value_error(self):
        with self.assertRaises(ValueError):
            lista.paneles_desde_json("{no es json")
        with self.assertRaises(ValueError):
            lista.paneles_desde_json('{"nombre": "A"}')

    def test_contenedor_materializado_solo_con_hijos_panel(self):
        self.assertFalse(lista.contenedor_materializado([]))
        self.assertFalse(lista.contenedor_materializado(["cajon", "puerta"]))
        self.assertTrue(lista.contenedor_materializado(["cajon", "panel"]))

    def test_grupo_de_entradas_por_nombre_o_label(self):
        entradas = [
            {"nombre": "COCO_Lateral", "grupo": "PACHA-1", "operacion": "encolar"},
            {"nombre": "COCO_Base"},
        ]
        self.assertEqual(lista.grupo_de_entradas(entradas, ("otro", "COCO_Lateral")),
                         {"grupo": "PACHA-1", "operacion": "encolar"})
        self.assertIsNone(lista.grupo_de_entradas(entradas, ("COCO_Base",)))
        self.assertIsNone(lista.grupo_de_entradas(entradas, ("desconocido",)))


class TestMuebleCocoReferencia(unittest.TestCase):
    """Números calculados a mano del COCO 4C 600 x 720 x 580 (ver cabecera)."""

    def test_superficies_a_mano(self):
        self.assertEqual(2 * 580 * 702 + 564 * 580 + 600 * 580 + 571 * 684, 1880004)
        self.assertEqual(570 * 690, 393300)
        self.assertEqual(int(TABLERO_W * TABLERO_H), 4465200)

    def test_optimizador_por_grupo_material_espesor(self):
        ruta = _escribir_csv(_piezas_coco_ejemplo())
        try:
            parts = lista.read_cutting_csv(ruta)
        finally:
            os.remove(ruta)
        grupos = opt.optimize_by_group(lista.expand_pieces(parts), TABLERO_W, TABLERO_H,
                                       kerf=4.0, margin=10.0)
        por_espesor = {g["thickness"]: g for g in grupos}
        self.assertEqual(set(por_espesor), {6.0, 18.0})

        g18 = por_espesor[18.0]
        self.assertEqual(g18["n_pieces"], 5)
        self.assertEqual(len(g18["sheets"]), 1)
        self.assertEqual(g18["unplaced"], [])
        self.assertEqual(g18["sheets"][0]["used_area"], 1880004.0)
        self.assertAlmostEqual(g18["sheets"][0]["efficiency"], 42.1, places=1)
        medidas = sorted((min(p["w"], p["h"]), max(p["w"], p["h"]))
                         for p in g18["sheets"][0]["placements"])
        self.assertEqual(medidas, sorted([
            (564.0, 580.0), (571.0, 684.0), (580.0, 702.0), (580.0, 702.0),
            (580.0, 600.0)]))

        g6 = por_espesor[6.0]
        self.assertEqual(g6["n_pieces"], 1)
        self.assertEqual(len(g6["sheets"]), 1)
        self.assertEqual(g6["sheets"][0]["used_area"], 393300.0)

    def test_resumen_global_del_mueble(self):
        ruta = _escribir_csv(_piezas_coco_ejemplo())
        try:
            parts = lista.read_cutting_csv(ruta)
        finally:
            os.remove(ruta)
        grupos = opt.optimize_by_group(lista.expand_pieces(parts),
                                       TABLERO_W, TABLERO_H, kerf=4.0, margin=10.0)
        r = resumen_mod.resumen_global(grupos, TABLERO_W, TABLERO_H)
        # 2 laterales + base + techo + division (18 mm) + fondo (6 mm) = 6 unidades
        self.assertEqual(r["n_total"], 6)
        self.assertEqual(r["n_placed"], 6)
        self.assertEqual(r["n_unplaced"], 0)
        self.assertEqual(r["n_boards"], 2)
        self.assertAlmostEqual(r["used_area_m2"], 2.273304, places=6)
        self.assertAlmostEqual(r["board_area_m2"], 2 * 4.4652, places=6)


class TestRotacionRegresion(unittest.TestCase):
    """Regresión: la pieza rotada debe ocupar sus medidas giradas."""

    def test_pieza_rotada_tiene_medidas_giradas_y_cabe(self):
        pieces = [{"name": "A", "w": 50.0, "h": 100.0, "thickness": 18,
                   "material": MELAMINA, "cantos": {}}]
        sheets, unplaced = opt.optimize(pieces, 100.0, 60.0, kerf=0.0, margin=0.0,
                                        allow_rotation=True)
        self.assertEqual(unplaced, [])
        pl = sheets[0]["placements"][0]
        self.assertTrue(pl["rotated"])
        self.assertEqual((pl["w"], pl["h"]), (100.0, 50.0))
        self.assertLessEqual(pl["y"] + pl["h"], 60.0)


class TestInvariantesEmpaquetado(unittest.TestCase):
    """Ninguna pieza fuera del tablero, sin solapes, dimensiones conservadas."""

    def _comprobar(self, piezas, board_w, board_h, kerf, margin, rotar):
        sheets, unplaced = opt.optimize(piezas, board_w, board_h, kerf=kerf,
                                        margin=margin, allow_rotation=rotar)
        eps = 1e-6
        colocados = []
        for sh in sheets:
            for pl in sh["placements"]:
                colocados.append(pl)
                self.assertGreaterEqual(pl["x"], margin - eps)
                self.assertGreaterEqual(pl["y"], margin - eps)
                self.assertLessEqual(pl["x"] + pl["w"], board_w - margin + eps)
                self.assertLessEqual(pl["y"] + pl["h"], board_h - margin + eps)
            for i, a in enumerate(sh["placements"]):
                for b in sh["placements"][i + 1:]:
                    gap_x = max(b["x"] - (a["x"] + a["w"]), a["x"] - (b["x"] + b["w"]))
                    gap_y = max(b["y"] - (a["y"] + a["h"]), a["y"] - (b["y"] + b["h"]))
                    # Dos piezas no se solapan si hay hueco en algun eje; el
                    # kerf garantiza que ese hueco sea al menos la sierra.
                    self.assertGreaterEqual(max(gap_x, gap_y), kerf - eps,
                                            f"solape o kerf insuficiente: {a['name']} / {b['name']}")
        # Conservación: colocadas + no colocadas = total, y dimensiones de origen.
        self.assertEqual(len(colocados) + len(unplaced), len(piezas))
        esperadas = sorted((min(p["w"], p["h"]), max(p["w"], p["h"]))
                           for p in piezas
                           if p["name"] not in {u["name"] for u in unplaced})
        obtenidas = sorted((min(p["w"], p["h"]), max(p["w"], p["h"])) for p in colocados)
        self.assertEqual(esperadas, obtenidas)
        return sheets, unplaced

    def test_piezas_aleatorias_respetan_tablero_y_kerf(self):
        rng = random.Random(20261227)
        piezas = []
        for i in range(60):
            piezas.append({"name": f"P{i}", "w": float(rng.randint(60, 900)),
                           "h": float(rng.randint(60, 700)), "thickness": 18,
                           "material": MELAMINA, "cantos": {}})
        for rotar in (True, False):
            with self.subTest(rotar=rotar):
                self._comprobar(piezas, TABLERO_W, TABLERO_H, 4.0, 10.0, rotar)

    def test_pieza_mayor_que_el_tablero_queda_sin_colocar(self):
        piezas = [
            {"name": "Cabe", "w": 900.0, "h": 900.0, "thickness": 18,
             "material": MELAMINA, "cantos": {}},
            {"name": "NoCabe", "w": 1100.0, "h": 200.0, "thickness": 18,
             "material": MELAMINA, "cantos": {}},
        ]
        sheets, unplaced = self._comprobar(piezas, 1000.0, 1000.0, 4.0, 10.0, True)
        self.assertEqual(len(sheets), 1)
        self.assertEqual([u["name"] for u in unplaced], ["NoCabe"])

    def test_margen_mayor_que_tablero_se_rechaza(self):
        with self.assertRaises(ValueError):
            opt.optimize([], 100.0, 100.0, margin=60.0)


if __name__ == "__main__":
    unittest.main()
