"""BUG-05 (U, ronda 4): Aceptar con reengrose activo y medidas por fórmula.

Con las fórmulas por defecto (<<Params>>.*) el motor resuelve medidas positivas, pero la
validación del reengrose leía el texto del editor (la fórmula, que no es un número) y
rechazaba el panel con "El panel base debe tener dimensiones positivas.".

La corrección lee las medidas que resuelve el modelo (cad/panel.medidas_resueltas).
"""

from __future__ import annotations

import unittest
from unittest import mock

import FreeCAD as App

from freecad.vdo.cad import panel as P
from freecad.vdo.core import defaults as VDO_D
from freecad.vdo.creacion import crear_modulo_interactivo
from freecad.vdo.ui.panel_task import PanelTaskPanel
from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt


@requiere_freecad
class MedidasResueltasTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestMedidasResueltas")
        App.setActiveDocument(self.doc.Name)

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def test_formulas_por_defecto_dan_las_medidas_del_motor(self):
        obj = crear_modulo_interactivo("panel_division", {"nombre": "Division_Medidas"})
        medidas = P.medidas_resueltas(obj)
        self.assertAlmostEqual(medidas["largo"], VDO_D.ALTO_DEFAULT, places=6)
        self.assertAlmostEqual(medidas["ancho"], VDO_D.FONDO_DEFAULT, places=6)
        self.assertAlmostEqual(medidas["espesor"], VDO_D.ESPESOR_DEFAULT, places=6)

    def test_otra_formula_cambia_la_medida_resuelta(self):
        # Otra fórmula y otro nombre: la lectura sigue a la fórmula, no a un valor fijo.
        obj = crear_modulo_interactivo("panel_division", {"nombre": "Division_Otra"})
        obj.setExpression("Largo", "<<Params>>.ancho")
        self.doc.recompute()
        self.assertAlmostEqual(P.medidas_resueltas(obj)["largo"], VDO_D.ANCHO_DEFAULT, places=6)


@requiere_freecad
class AceptarConFormulasYReengroseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        qapplication()

    def setUp(self):
        self.doc = App.newDocument("TestAceptarFormulas")
        App.setActiveDocument(self.doc.Name)

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def _aceptar_con_reengrose(self, obj):
        """Aceptar con 'Activar reengrose' marcado. Captura el aviso en vez de abrir el diálogo."""
        from freecad.vdo.qt_compat import QtWidgets
        panel = PanelTaskPanel(obj=obj, auto_transaction=False)
        panel.chk_reengrose.setChecked(True)
        avisos = []
        with mock.patch.object(QtWidgets.QMessageBox, "warning",
                               side_effect=lambda *a: avisos.append(a[2])):
            resultado = panel.accept()
        return resultado, avisos

    @requiere_qt
    def test_division_con_formulas_por_defecto_y_reengrose_acepta(self):
        obj = crear_modulo_interactivo("panel_division", {"nombre": "Division_Acepta"})
        resultado, avisos = self._aceptar_con_reengrose(obj)
        self.assertEqual(avisos, [], "no debe mostrarse el aviso de dimensiones")
        self.assertTrue(resultado, "Aceptar con fórmulas por defecto debe aceptar el panel")

    @requiere_qt
    def test_otro_panel_con_otra_formula_y_reengrose_acepta(self):
        obj = crear_modulo_interactivo("panel_division", {"nombre": "Divisor_Otro"})
        obj.setExpression("Ancho", "<<Params>>.espesor * 20")
        self.doc.recompute()
        resultado, avisos = self._aceptar_con_reengrose(obj)
        self.assertEqual(avisos, [])
        self.assertTrue(resultado)


if __name__ == "__main__":
    unittest.main()
