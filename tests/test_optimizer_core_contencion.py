"""Ninguna pieza colocada puede sobresalir de su tablero (defecto QA GUI).

Causa del defecto: _placements_tablero dibujaba cada pieza con sus medidas sin girar
(it["w"], it["h"]) aunque _pack_bin la hubiera reservado girada. Una pieza rotada
quedaba en un hueco y se dibujaba en otro, fuera del tablero.
"""
import os
import sys
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from freecad.vdo.core.optimizer_core import optimize  # noqa: E402


def _fuera_del_tablero(sheets, board_w, board_h):
    malas = []
    for hoja in sheets:
        for p in hoja["placements"]:
            if (p["x"] < -1e-6 or p["y"] < -1e-6
                    or p["x"] + p["w"] > board_w + 1e-6
                    or p["y"] + p["h"] > board_h + 1e-6):
                malas.append(p)
    return malas


def _pieza(nombre, w, h):
    return {"name": nombre, "material": "melamina", "thickness": 18, "w": w, "h": h}


class TestContencionPiezasRotadas(unittest.TestCase):

    def test_pieza_girada_queda_dentro_del_tablero(self):
        """Caso mínimo: P2 (300x900) se gira a 900x300 bajo P1 (1000x300)."""
        piezas = [_pieza("P1", 1000, 300), _pieza("P2", 300, 900)]
        sheets, unplaced = optimize(piezas, 1000, 1000, kerf=0, margin=0)
        self.assertEqual(unplaced, [])
        rotadas = [p for h in sheets for p in h["placements"] if p["rotated"]]
        self.assertTrue(rotadas, "el caso debe forzar al menos una pieza girada")
        self.assertEqual(_fuera_del_tablero(sheets, 1000, 1000), [])

    def test_medidas_dibujadas_son_las_colocadas(self):
        """La pieza girada conserva sus dos medidas, intercambiadas."""
        piezas = [_pieza("P1", 1000, 300), _pieza("P2", 300, 900)]
        sheets, _ = optimize(piezas, 1000, 1000, kerf=0, margin=0)
        p2 = next(p for h in sheets for p in h["placements"] if p["name"] == "P2")
        self.assertTrue(p2["rotated"])
        self.assertEqual(sorted([p2["w"], p2["h"]]), [300, 900])
        self.assertEqual(p2["w"], 900)
        self.assertEqual(p2["h"], 300)

    def test_kerf_y_margen_se_respetan_con_rotacion(self):
        """Con kerf y margen, la pieza girada sigue dentro de la zona útil."""
        piezas = [_pieza("P1", 800, 250), _pieza("P2", 250, 700), _pieza("P3", 300, 400)]
        sheets, _ = optimize(piezas, 1200, 1000, kerf=3, margin=10)
        self.assertEqual(_fuera_del_tablero(sheets, 1200, 1000), [])
        for hoja in sheets:
            for p in hoja["placements"]:
                self.assertGreaterEqual(p["x"], 10 - 1e-6)
                self.assertGreaterEqual(p["y"], 10 - 1e-6)


if __name__ == "__main__":
    unittest.main()
