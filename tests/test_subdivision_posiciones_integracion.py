"""D-23 (ronda 32): del formulario de subdivisión al COCO real.

Recorrido completo: se elige "Posiciones" en el formulario del vano, se escribe la altura medida
desde arriba convertida a la posición que espera el formulario (H - d - espesor) y se pulsa
Aplicar. Cada balda queda en la altura pedida: su cara inferior (BoundBox Z) está en
z0 + p, con z0 = espesor.

Dos conjuntos distintos: un divisor en un vano de 2250 y dos baldas en un vano de 1500.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

ESPESOR = 18.0
ANCHO_COCO = 600.0


def _texto_desde_arriba(alto_vano, distancias):
    """Texto del formulario (mm desde la cara inferior del vano) para medidas desde arriba."""
    return "; ".join(f"{alto_vano - d - ESPESOR:.1f}" for d in distancias)


@requiere_freecad
@requiere_qt
class SubdivisionPosicionesIntegracionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget

        self.doc = App.newDocument("TestSubdivisionIntegracion")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name
        self.insp = VDOUniversalInspectorWidget()
        self.addCleanup(self.insp.deleteLater)

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _coco(self, alto_vano):
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.core.layout_matriz import Layout

        coco = make_coco(self.doc, {"nombre": f"COCO_Int_{alto_vano:g}",
                                    "alto": alto_vano + 2 * ESPESOR,
                                    "ancho": ANCHO_COCO, "fondo_modulo": 580.0})
        coco.VDO_Divisiones = Layout().dumps()
        self.doc.recompute()
        self.insp.mostrar_objeto(coco)
        return coco

    def _aplicar_desde_formulario(self, texto):
        """Recorrido del usuario: modo Posiciones, texto y Aplicar en el formulario del vano."""
        pagina = self.insp.pagina_vano
        pagina.btn_dock["subdividir"].setChecked(True)
        indice = next((i for i in range(pagina.combo_dist.count())
                       if "Posiciones" in pagina.combo_dist.itemText(i)), None)
        self.assertIsNotNone(indice, "el formulario no ofrece el modo Posiciones")
        pagina.combo_dist.setCurrentIndex(indice)
        pagina.edit_posiciones.setText(texto)
        pagina._aplicar_subdivision()

    def _zmin_baldas(self, coco, alto_vano):
        """Cara inferior de cada balda: sólidos de espesor Z y ancho de hueco interior, dentro
        del vano. La base (ZMin 0) y la tapa (ZMin en alto_vano + espesor) quedan fuera."""
        ancho_interior = ANCHO_COCO - 2 * ESPESOR
        return sorted(
            s.BoundBox.ZMin for s in coco.Shape.Solids
            if abs(s.BoundBox.ZLength - ESPESOR) < 1e-3
            and abs(s.BoundBox.XLength - ancho_interior) < 1e-3
            and ESPESOR - 1e-3 < s.BoundBox.ZMin < alto_vano + ESPESOR - 1e-3)

    def test_divisor_a_590_desde_arriba_en_vano_de_2250(self):
        alto_vano = 2250.0
        coco = self._coco(alto_vano)
        self._aplicar_desde_formulario(_texto_desde_arriba(alto_vano, [590.0]))
        zs = self._zmin_baldas(coco, alto_vano)
        self.assertEqual(len(zs), 1)
        self.assertAlmostEqual(zs[0], ESPESOR + (alto_vano - 590.0 - ESPESOR), places=3)

    def test_dos_baldas_desde_arriba_en_vano_de_1500(self):
        alto_vano = 1500.0
        coco = self._coco(alto_vano)
        self._aplicar_desde_formulario(_texto_desde_arriba(alto_vano, [300.0, 1200.0]))
        zs = self._zmin_baldas(coco, alto_vano)
        self.assertEqual(len(zs), 2)
        self.assertAlmostEqual(zs[0], 300.0, places=3)
        self.assertAlmostEqual(zs[1], 1200.0, places=3)


if __name__ == "__main__":
    unittest.main()
