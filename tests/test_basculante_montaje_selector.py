"""Ronda 35 (R34-03, D-44): el basculante tiene el mismo selector de montaje que el batiente.

El panel real (PuertaTaskPanel) muestra el selector Montaje para "Basculante Horizontal", con la
misma lista que el batiente y Parche por defecto. El motor ya respeta el montaje para cualquier
hoja: Embebida deja el BoundBox en W (sin sobresalir); Parche añade 15 mm por lado.

Dos medidas distintas (1036 x 580 y 1055 x 580). Ninguna constante de la referencia en el código.
"""

import unittest

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

ESPESOR = 18.0
SOBRESALIDO_PARCHE = 15.0  # por lado, fachada de Parche (R19-03; D-18 fija Embebida en la referencia)
MEDIDAS = ((1036.0, 580.0), (1055.0, 580.0))


@requiere_freecad
@requiere_qt
class BasculanteMontajeSelectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        self.doc = App.newDocument("DocBasculanteMontaje")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _puerta(self, tipo_sistema, W, H, montaje=None):
        from freecad.vdo.cad.puerta import make_puerta
        config = {"nombre": f"P_{tipo_sistema[:4]}_{W:g}", "tipo_sistema": tipo_sistema,
                  "ancho": W, "alto": H, "espesor": int(ESPESOR), "sentido_apertura": "Izquierda"}
        if montaje is not None:
            config["tipo_montaje"] = montaje
        obj = make_puerta(self.doc, config)
        self.doc.recompute()
        return obj

    def _panel(self, obj):
        from freecad.vdo.ui.puerta_task import PuertaTaskPanel
        return PuertaTaskPanel(obj=obj, auto_transaction=False)

    def _aceptar_con_montaje(self, W, H, montaje):
        """Recorrido del usuario: elige el montaje en el panel y acepta."""
        obj = self._puerta("Basculante Horizontal", W, H)
        panel = self._panel(obj)
        indice = panel.combo_montaje.findText(montaje)
        self.assertGreaterEqual(indice, 0, f"el selector no ofrece {montaje}")
        panel.combo_montaje.setCurrentIndex(indice)
        self.assertTrue(panel.accept())
        self.doc.recompute()
        return obj.Shape.BoundBox

    def test_el_selector_de_montaje_es_visible_para_el_basculante(self):
        panel = self._panel(self._puerta("Basculante Horizontal", 1036.0, 580.0))
        self.assertFalse(panel.combo_montaje.parentWidget().isHidden(),
                         "el grupo Montaje del basculante está oculto")
        textos = [panel.combo_montaje.itemText(i) for i in range(panel.combo_montaje.count())]
        self.assertEqual(textos, ["Parche", "Semiparche", "Embebida"])

    def test_el_basculante_arranca_con_parche_por_defecto(self):
        obj = self._puerta("Basculante Horizontal", 1036.0, 580.0)
        panel = self._panel(obj)
        self.assertEqual(panel.combo_montaje.currentText(), "Parche")
        self.assertEqual(str(obj.TipoMontaje), "Parche")

    def test_el_batiente_sigue_mostrando_su_selector(self):
        # Control: el selector del batiente no cambia con esta ronda.
        panel = self._panel(self._puerta("Batiente Vertical", 450.0, 590.0))
        self.assertFalse(panel.combo_montaje.parentWidget().isHidden())

    def test_el_sentido_del_basculante_sigue_oculto(self):
        # El sentido comparte grupo con el montaje hoy: no debe aparecer como efecto lateral.
        panel = self._panel(self._puerta("Basculante Horizontal", 1036.0, 580.0))
        self.assertTrue(panel.combo_sentido.parentWidget().isHidden())

    def test_embebida_no_sobresale_del_vano(self):
        for W, H in MEDIDAS:
            with self.subTest(W=W, H=H):
                bb = self._aceptar_con_montaje(W, H, "Embebida")
                self.assertAlmostEqual(bb.XLength, W, places=3)
                self.assertAlmostEqual(bb.XMin, 0.0, places=3)
                self.assertAlmostEqual(bb.ZLength, H, places=3)

    def test_parche_sobresale_quince_por_lado_control(self):
        for W, H in MEDIDAS:
            with self.subTest(W=W, H=H):
                bb = self._aceptar_con_montaje(W, H, "Parche")
                self.assertAlmostEqual(bb.XLength, W + 2 * SOBRESALIDO_PARCHE, places=3)
                self.assertAlmostEqual(bb.XMin, -SOBRESALIDO_PARCHE, places=3)


if __name__ == "__main__":
    unittest.main()
