"""QA-D11 por la vía de la UI: cajón y puerta de un COCO 600 en el documento.

Ejercita la lógica de inserción del panel COCO (ui/coco_unified_task.py) sobre objetos reales
de FreeCAD, sin mostrar el panel. Las cifras son las de tests/test_coco_colocacion_vano.py:

- COCO 600 x 720 x 18: cavidad x0 = 18, ancho 564, alto 684. Una celda, nominal (0, 0).
- Cajón oculta (blum_tandem, delta 49): LocalPlacement.x = 18 + 49/2 = 42.5; z = 18.
- Puerta (formulario: ancho = 0, pos_x = 0): PosX = 18 y ancho = 564 (ancho de la celda).
  La hoja parche sobresale 15 mm por lado (ver tests/test_coco_colocacion_vano.py).
"""

import unittest

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

_DOC = "DocColocacionD11"


def _panel_falso():
    """Clase sustituta del panel: solo presta los métodos de inserción de la UI."""
    from freecad.vdo.ui.coco_unified_task import CocoUnifiedTaskPanel as P

    class _PanelFalso:
        _insertar_hijos_vanos = P._insertar_hijos_vanos
        _construir_cajones = P._construir_cajones
        _construir_puerta = P._construir_puerta
        _asignar_propiedades_cajon = P._asignar_propiedades_cajon

    return _PanelFalso


@requiere_freecad
@requiere_qt
class ColocacionInsertosEnDocumentoTests(unittest.TestCase):

    def setUp(self):
        qapplication()
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.core.layout_matriz import Layout
        from freecad.vdo.core.layout_resolucion import resolve_layout
        self.doc = App.newDocument(_DOC)
        self.coco = make_coco(self.doc, {"nombre": "COCO_D11", "ancho": 600.0,
                                         "alto": 720.0, "fondo_modulo": 580.0,
                                         "espesor": 18})
        self.layout = Layout()
        resolved = resolve_layout(self.layout, 564.0, 684.0, 18.0)
        self.resolved_map = {c.label: c for c in resolved.walk_cells()}

    def tearDown(self):
        App.closeDocument(_DOC)

    def _insertar(self, tipo, cfg):
        hijos = []
        _panel_falso()()._insertar_hijos_vanos(
            self.doc, self.coco, {(0, 0): {"tipo": tipo, "config": cfg}},
            self.layout, self.resolved_map, set(), hijos)
        self.doc.recompute()
        return hijos

    def test_cajon_centrado_en_el_vano(self):
        hijos = self._insertar("cajon", {"nombre": "Cajon_D11", "cantidad": 1,
                                         "corredera": "Oculta", "apertura": "Tirador"})
        self.assertEqual(len(hijos), 1)
        base = hijos[0].LocalPlacement.Base
        self.assertAlmostEqual(base.x, 42.5, places=6)
        self.assertAlmostEqual(base.z, 18.0, places=6)

    def test_cajon_usa_la_marca_configurada_en_la_colocacion(self):
        # QA-D19: la colocación tomaba BLUM_TANDEM fijo. Con hafele (delta 45) la caja
        # queda en 18 + 45/2 = 40,5 y la marca guardada es hafele, no blum_tandem.
        hijos = self._insertar("cajon", {"nombre": "Cajon_D19", "cantidad": 1,
                                         "corredera": "Oculta", "apertura": "Tirador",
                                         "marca": "hafele"})
        self.assertEqual(len(hijos), 1)
        cajon = hijos[0]
        self.assertAlmostEqual(cajon.LocalPlacement.Base.x, 40.5, places=6)
        self.assertEqual(str(cajon.MarcaCorredera), "hafele")

    def test_puerta_en_el_vano_con_medida_de_celda(self):
        hijos = self._insertar("puerta", {"nombre": "Puerta_D11", "ancho": 0.0, "alto": 0.0,
                                          "espesor": 18, "pos_x": 0.0, "pos_y": 0.0,
                                          "pos_z": 0.0, "tipo_montaje": "Parche",
                                          "tipo_sistema": "Batiente Vertical"})
        self.assertEqual(len(hijos), 1)
        puerta = hijos[0]
        self.assertAlmostEqual(float(puerta.PosX), 18.0, places=6)
        self.assertAlmostEqual(float(puerta.Ancho), 564.0, places=6)
        self.assertAlmostEqual(float(puerta.Alto), 684.0, places=6)
        # Geometría real de la hoja: 594 de ancho (564 + 2*16 - 2), sobra 15 por lado.
        # LocalPlacement es la posición del objeto (el vano, 18); el sobrante de 15 mm es
        # geometría. La cara queda en el mundo en X = 18 - 15 = 3 y en Z = 18 - 15 = 3.
        self.assertAlmostEqual(puerta.Shape.BoundBox.XLength, 594.0, places=6)
        self.assertAlmostEqual(puerta.LocalPlacement.Base.x, 18.0, places=6)
        self.assertAlmostEqual(puerta.LocalPlacement.Base.z, 18.0, places=6)
        self.assertAlmostEqual(puerta.Shape.BoundBox.XMin, 3.0, places=6)
        self.assertAlmostEqual(puerta.Shape.BoundBox.ZMin, 3.0, places=6)


if __name__ == "__main__":
    unittest.main()
