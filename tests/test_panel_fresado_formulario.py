"""Ronda 26 (D-22): el formulario del panel escribe y lee N, w y d del fresado.

El formulario escribe las tres propiedades del panel (única fuente) al aceptar, y las vuelve a
leer al abrirlo. Un valor que el motor rechaza (p. ej. profundidad igual al espesor) se avisa y no
se escribe nada. Los rangos de los campos salen de core/panel_core (N) y core/zocalo_core (w y d).
"""

from __future__ import annotations

import unittest
from unittest import mock

import FreeCAD as App

from freecad.vdo.cad.panel import crear_pieza
from freecad.vdo.core.panel_core import RANGO_NUMERO_SURCOS
from freecad.vdo.core.zocalo_core import RANGO_MEDIDA_POSITIVA
from freecad.vdo.qt_compat import QtWidgets
from freecad.vdo.ui.panel_task import PanelTaskPanel
from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt


def _panel_vertical(doc, nombre, largo, ancho, espesor):
    return crear_pieza(doc, {
        "nombre": nombre,
        "orientacion": "vertical",
        "largo": largo,
        "ancho": ancho,
        "espesor": espesor,
        "usar_params": False,
    })


@requiere_freecad
@requiere_qt
class FormularioFresadoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        qapplication()

    def setUp(self):
        self.doc = App.newDocument("TestFresadoFormulario")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _aceptar(self, panel):
        """Aceptar del formulario. Captura el aviso en vez de abrir el diálogo."""
        avisos = []
        with mock.patch.object(QtWidgets.QMessageBox, "warning",
                               side_effect=lambda *a: avisos.append(a[2])):
            resultado = panel.accept()
        return resultado, avisos

    def test_el_formulario_escribe_las_tres_propiedades_y_el_motor_las_aplica(self):
        largo, ancho, espesor = 2250.0, 565.0, 18.0
        obj = _panel_vertical(self.doc, "Columna_Form", largo, ancho, espesor)
        panel = PanelTaskPanel(obj=obj, auto_transaction=False)
        panel.spin_surcos.setValue(4)
        panel.spin_surco_ancho.setValue(6.0)
        panel.spin_surco_profundidad.setValue(8.0)

        resultado, avisos = self._aceptar(panel)

        self.assertTrue(resultado, avisos)
        self.assertEqual(obj.VDO_Fresado_Surcos, 4)
        self.assertAlmostEqual(float(obj.VDO_Fresado_AnchoSurco), 6.0, places=6)
        self.assertAlmostEqual(float(obj.VDO_Fresado_Profundidad), 8.0, places=6)
        self.doc.recompute()
        esperado = ancho * largo * espesor - 4 * 6.0 * 8.0 * largo
        self.assertAlmostEqual(obj.Shape.Volume, esperado, delta=1.0)

    def test_al_abrir_el_formulario_muestra_lo_que_tiene_el_panel(self):
        obj = _panel_vertical(self.doc, "Central_Form", 1590.0, 1035.0, 18.0)
        obj.VDO_Fresado_Surcos = 3
        obj.VDO_Fresado_AnchoSurco = 10.0
        obj.VDO_Fresado_Profundidad = 5.0
        panel = PanelTaskPanel(obj=obj, auto_transaction=False)
        self.assertEqual(panel.spin_surcos.value(), 3)
        self.assertAlmostEqual(panel.spin_surco_ancho.value(), 10.0, places=6)
        self.assertAlmostEqual(panel.spin_surco_profundidad.value(), 5.0, places=6)

    def test_valor_que_el_motor_rechaza_avisa_y_no_escribe(self):
        obj = _panel_vertical(self.doc, "Columna_Rechazo", 2250.0, 565.0, 18.0)
        panel = PanelTaskPanel(obj=obj, auto_transaction=False)
        panel.spin_surcos.setValue(4)
        panel.spin_surco_ancho.setValue(6.0)
        panel.spin_surco_profundidad.setValue(18.0)  # igual al espesor: atraviesa el tablero

        resultado, avisos = self._aceptar(panel)

        self.assertFalse(resultado)
        self.assertEqual(len(avisos), 1, "debe mostrarse un aviso del fresado")
        self.assertEqual(obj.VDO_Fresado_Surcos, 0, "no debe quedar escrito con un valor rechazado")

    def test_los_rangos_salen_de_la_fuente_unica(self):
        obj = _panel_vertical(self.doc, "Columna_Rangos", 2250.0, 565.0, 18.0)
        panel = PanelTaskPanel(obj=obj, auto_transaction=False)
        self.assertEqual(panel.spin_surcos.minimum(), RANGO_NUMERO_SURCOS[0])
        self.assertEqual(panel.spin_surcos.maximum(), RANGO_NUMERO_SURCOS[1])
        self.assertAlmostEqual(panel.spin_surco_ancho.minimum(), RANGO_MEDIDA_POSITIVA[0])
        self.assertAlmostEqual(panel.spin_surco_profundidad.minimum(), RANGO_MEDIDA_POSITIVA[0])
        panel.spin_surcos.setValue(-3)
        self.assertEqual(panel.spin_surcos.value(), 0, "un número de surcos negativo no entra")


@requiere_freecad
@requiere_qt
class InspectorFresadoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        qapplication()

    def setUp(self):
        self.doc = App.newDocument("TestFresadoInspector")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def test_la_pagina_del_panel_muestra_los_tres_valores(self):
        from freecad.vdo.ui.inspector_pagina_pieza import PaginaPieza
        obj = _panel_vertical(self.doc, "Columna_Inspector", 2250.0, 565.0, 18.0)
        obj.VDO_Fresado_Surcos = 4
        obj.VDO_Fresado_AnchoSurco = 6.0
        obj.VDO_Fresado_Profundidad = 8.0
        pagina = PaginaPieza()
        pagina.cargar_panel(obj)
        self.assertEqual(pagina.lbl_surcos.text(), "4")
        self.assertEqual(pagina.lbl_surco_ancho.text(), "6.0")
        self.assertEqual(pagina.lbl_surco_profundidad.text(), "8.0")


if __name__ == "__main__":
    unittest.main()
