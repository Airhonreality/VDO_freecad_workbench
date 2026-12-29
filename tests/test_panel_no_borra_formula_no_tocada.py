"""Ronda 8 (fórmula perdida al editar Ancho de un Panel División).

Antes, PanelTaskPanel._aplicar_medidas escribía los tres campos de medida en cada Aceptar.
Si el modo se leía como "Directo" (por una sola propiedad, la de Largo), clearExpression
quitaba la fórmula de Ancho y Espesor aunque el usuario no los hubiera tocado (sonda S4,
firma de la consola de la ronda 9: setExpression('Ancho', None) y Ancho = 580).

Corrección: el panel no escribe un campo cuyo texto y modo no han cambiado desde que se
abrió. Se prueban dos propiedades distintas como caso sin tocar, y un caso en que el
usuario sí cambia Ancho (la edición debe seguir aplicándose).
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt


@requiere_freecad
@requiere_qt
class AceptarSinTocarNoBorraFormulasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        qapplication()

    def setUp(self):
        self.doc = App.newDocument("TestPanelFormulaNoTocada")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _division(self, nombre):
        from freecad.vdo.creacion import crear_modulo_interactivo
        obj = crear_modulo_interactivo("panel_division", {"nombre": nombre})
        self.doc.recompute()
        return obj

    def _expresiones(self, obj):
        return dict(obj.ExpressionEngine or [])

    def _abrir_y_aceptar(self, obj, tocar=lambda panel: None):
        from freecad.vdo.ui.panel_task import PanelTaskPanel
        panel = PanelTaskPanel(obj=obj, auto_transaction=False)
        tocar(panel)
        resultado = panel.accept()
        self.doc.recompute()
        self.assertTrue(resultado, "Aceptar debe aceptar el panel")
        return panel

    def test_quitar_formula_de_largo_y_aceptar_no_borra_ancho_ni_espesor(self):
        obj = self._division("Division_Sin_Largo")
        formulas = self._expresiones(obj)
        obj.clearExpression("Largo")
        self.doc.recompute()
        self.assertIn("Ancho", formulas)
        self.assertIn("Espesor", formulas)

        self._abrir_y_aceptar(obj)

        despues = self._expresiones(obj)
        self.assertEqual(despues.get("Ancho"), formulas["Ancho"])
        self.assertEqual(despues.get("Espesor"), formulas["Espesor"])

    def test_quitar_formula_de_espesor_y_aceptar_no_borra_largo_ni_ancho(self):
        # Otra propiedad, otro caso: la corrección no depende de cuál quedó sin fórmula.
        obj = self._division("Division_Sin_Espesor")
        formulas = self._expresiones(obj)
        obj.clearExpression("Espesor")
        self.doc.recompute()

        self._abrir_y_aceptar(obj)

        despues = self._expresiones(obj)
        self.assertEqual(despues.get("Largo"), formulas["Largo"])
        self.assertEqual(despues.get("Ancho"), formulas["Ancho"])

    def test_si_el_usuario_escribe_ancho_el_valor_sustituye_a_la_formula(self):
        # Control: la edición del usuario sí se aplica.
        obj = self._division("Division_Escribe_Ancho")
        obj.clearExpression("Largo")
        self.doc.recompute()

        self._abrir_y_aceptar(obj, tocar=lambda panel: panel.spin_ancho.setText("610"))

        self.assertNotIn("Ancho", self._expresiones(obj))
        self.assertAlmostEqual(float(obj.Ancho), 610.0, places=3)

    def test_aceptar_sin_tocar_con_formulas_completas_las_conserva(self):
        # Control: el caso normal (las tres fórmulas) sigue igual.
        obj = self._division("Division_Completa")
        formulas = self._expresiones(obj)

        self._abrir_y_aceptar(obj)

        self.assertEqual(self._expresiones(obj), formulas)


if __name__ == "__main__":
    unittest.main()
