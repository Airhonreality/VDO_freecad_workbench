"""D-23 (ronda 31): en un COCO real, cada balda con posición queda en la altura pedida (BoundBox Z).

El vano interior de un COCO de alto A mide A - 2 espesores. Para que el vano mida H, el COCO se
crea con alto H + 2 espesores. La cara inferior de cada balda debe quedar en
z0 + p, con z0 = espesor (cara interior inferior de la cavidad).

Dos vanos (1500 y 2250) y dos conjuntos de posiciones distintos. Control: sin posiciones, el
reparto es equiespaciado y no cambia.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad

ESPESOR = 18.0
ANCHO_COCO = 600.0


@requiere_freecad
class BaldasEnPosicionCocoTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestBaldasPosicionCoco")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _coco(self, nombre, alto_vano, posiciones):
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.core.layout_matriz import Layout
        from freecad.vdo.core.layout_modelo import AXIS_Y

        layout = Layout()
        if posiciones is None:
            layout.set_split(layout.get_cell(0, 0), AXIS_Y, 3)
        else:
            layout.set_split_posiciones(layout.get_cell(0, 0), posiciones, alto_vano, ESPESOR)
        obj = make_coco(self.doc, {"nombre": nombre, "alto": alto_vano + 2 * ESPESOR,
                                   "ancho": ANCHO_COCO, "fondo_modulo": 580.0})
        obj.VDO_Divisiones = layout.dumps()
        self.doc.recompute()
        return obj

    def _zmin_baldas(self, obj, alto_coco):
        """Cara inferior de cada balda: sólidos de espesor Z, ancho de hueco interior y dentro
        del vano. La base (ZMin 0) y la tapa (ZMin en alto - espesor) tienen el mismo ancho
        interior y quedan fuera por su altura."""
        ancho_interior = ANCHO_COCO - 2 * ESPESOR
        return sorted(
            s.BoundBox.ZMin for s in obj.Shape.Solids
            if abs(s.BoundBox.ZLength - ESPESOR) < 1e-3
            and abs(s.BoundBox.XLength - ancho_interior) < 1e-3
            and ESPESOR - 1e-3 < s.BoundBox.ZMin < alto_coco - 2 * ESPESOR - 1e-3)

    def test_divisor_a_590_desde_arriba_en_vano_de_2250(self):
        alto = 2250.0
        p = alto - 590.0 - ESPESOR
        obj = self._coco("COCO_Baldas_2250", alto, [p])
        zs = self._zmin_baldas(obj, alto + 2 * ESPESOR)
        self.assertEqual(len(zs), 1)
        self.assertAlmostEqual(zs[0], ESPESOR + p, places=3)

    def test_baldas_a_300_y_1200_desde_abajo_en_vano_de_1500(self):
        obj = self._coco("COCO_Baldas_1500", 1500.0, [300.0, 1200.0])
        zs = self._zmin_baldas(obj, 1500.0 + 2 * ESPESOR)
        self.assertEqual(len(zs), 2)
        self.assertAlmostEqual(zs[0], ESPESOR + 300.0, places=3)
        self.assertAlmostEqual(zs[1], ESPESOR + 1200.0, places=3)

    def test_sin_posiciones_el_reparto_es_equiespaciado(self):
        alto = 1500.0
        obj = self._coco("COCO_Igual_1500", alto, None)
        zs = self._zmin_baldas(obj, alto + 2 * ESPESOR)
        altura_tramo = (alto - 2 * ESPESOR) / 3
        self.assertEqual(len(zs), 2)
        self.assertAlmostEqual(zs[0], ESPESOR + altura_tramo, places=3)
        self.assertAlmostEqual(zs[1], ESPESOR + 2 * altura_tramo + ESPESOR, places=3)


if __name__ == "__main__":
    unittest.main()
