"""Ronda 33 (D-37, D-24): el formulario de la puerta muestra y escribe marco, baldas y relleno.

Se usa el panel real (PuertaTaskPanel) con la especificación de datos/formularios.py. Las
baldas no válidas (validar_posiciones, D-23) avisan y no aplican nada al documento.
Medidas: 450 x 590 y 600 x 800, como en la prueba de geometría.
"""

import unittest
from unittest import mock

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt


@requiere_freecad
@requiere_qt
class PuertaMarcoFormularioTests(unittest.TestCase):
    def setUp(self):
        qapplication()
        self.doc = App.newDocument("DocPuertaMarcoFormulario")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _puerta(self, W, H):
        from freecad.vdo.cad.puerta import make_puerta
        obj = make_puerta(self.doc, {"nombre": "P_form", "tipo_sistema": "Batiente Vertical",
                                     "tipo_montaje": "Embebida", "ancho": W, "alto": H,
                                     "espesor": 18})
        self.doc.recompute()
        return obj

    def _panel(self, obj):
        from freecad.vdo.ui.puerta_task import PuertaTaskPanel
        return PuertaTaskPanel(obj=obj, auto_transaction=False)

    def test_los_campos_nuevos_existen_con_sus_valores_por_defecto(self):
        panel = self._panel(self._puerta(450.0, 590.0))
        self.assertEqual(panel.spin_marco.value(), 0.0)
        # Ronda 34 (R33-02): el combo muestra la etiqueta y guarda la clave como dato.
        self.assertEqual(panel.combo_material_marco.currentData(), "melamina_standar")
        self.assertEqual(panel.combo_material_marco.currentText(), "Melamina Estándar")
        self.assertEqual(panel.edit_posiciones.text(), "")
        self.assertEqual(panel.spin_espesor_balda.value(), 18.0)
        self.assertEqual(panel.combo_relleno.currentText(), "Panel")

    def test_cargar_muestra_las_propiedades_de_la_puerta(self):
        obj = self._puerta(600.0, 800.0)
        obj.AnchoMarco = 40.0
        obj.MaterialMarco = "mdf"
        obj.PosicionesBaldas = "300; 600"
        obj.EspesorBalda = 18.0
        obj.Relleno = "Vidrio"
        self.doc.recompute()
        panel = self._panel(obj)
        self.assertEqual(panel.spin_marco.value(), 40.0)
        self.assertEqual(panel.combo_material_marco.currentData(), "mdf")
        self.assertEqual(panel.edit_posiciones.text(), "300; 600")
        self.assertEqual(panel.combo_relleno.currentText(), "Vidrio")

    def test_aceptar_escribe_marco_baldas_y_relleno(self):
        obj = self._puerta(450.0, 590.0)
        panel = self._panel(obj)
        panel.spin_marco.setValue(40.0)
        # El usuario elige por la etiqueta; el panel guarda la clave (dato del combo).
        panel.combo_material_marco.setCurrentIndex(
            panel.combo_material_marco.findData("roble_rh"))
        panel.edit_posiciones.setText("300")
        panel.spin_espesor_balda.setValue(18.0)
        panel.combo_relleno.setCurrentText("Vidrio")
        self.assertTrue(panel.accept())
        self.assertEqual(float(obj.AnchoMarco), 40.0)
        self.assertEqual(str(obj.MaterialMarco), "roble_rh")
        self.assertEqual(str(obj.PosicionesBaldas), "300")
        self.assertEqual(float(obj.EspesorBalda), 18.0)
        self.assertEqual(str(obj.Relleno), "Vidrio")

    def test_balda_no_valida_avisa_y_no_aplica(self):
        # Con marco 40 en 450 x 590, la balda en 40 queda justo en el borde del hueco.
        obj = self._puerta(450.0, 590.0)
        panel = self._panel(obj)
        panel.spin_marco.setValue(40.0)
        panel.edit_posiciones.setText("40")
        with mock.patch("freecad.vdo.ui.puerta_task.avisar_medida_invalida") as aviso:
            self.assertFalse(panel.accept())
        aviso.assert_called_once()
        self.assertEqual(float(obj.AnchoMarco), 0.0, "no se aplica ni el marco")
        self.assertEqual(str(obj.PosicionesBaldas), "", "no se aplican las baldas")

    def test_marco_que_ocupa_toda_la_puerta_avisa_y_no_aplica(self):
        obj = self._puerta(450.0, 590.0)
        panel = self._panel(obj)
        panel.spin_marco.setValue(300.0)
        with mock.patch("freecad.vdo.ui.puerta_task.avisar_medida_invalida") as aviso:
            self.assertFalse(panel.accept())
        aviso.assert_called_once()
        self.assertEqual(float(obj.AnchoMarco), 0.0)


if __name__ == "__main__":
    unittest.main()
