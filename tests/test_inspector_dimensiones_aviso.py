"""Aviso y restauración de medidas no válidas en el inspector y en el panel COCO (D-05).

Una medida rechazada (negativa, cero, NaN) no se escribe en el objeto, no deja
entrada de deshacer, muestra un aviso y devuelve la cabecera o el campo al
último valor válido. Se prueba sin diálogos: el aviso se sustituye por un mock.
"""

from __future__ import annotations

import os
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt


@requiere_freecad
@requiere_qt
class InspectorDimensionesAvisoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget

        self.doc = App.newDocument("TestInspectorDimensionesAviso")
        self.obj = make_coco(self.doc, {"nombre": "COCO_I", "ancho": 600.0,
                                        "alto": 720.0, "fondo_modulo": 580.0,
                                        "espesor": 18})
        self.doc.recompute()
        self.avisos: list[str] = []
        parche = mock.patch(
            "freecad.vdo.ui.inspector_acciones.avisar_medida_invalida",
            side_effect=lambda _padre, mensaje: self.avisos.append(mensaje))
        parche.start()
        self.addCleanup(parche.stop)
        self.insp = VDOUniversalInspectorWidget()
        self.addCleanup(self.insp.deleteLater)
        self.insp.cargar_coco(self.obj)

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def _editar_cabecera(self, ancho=600.0, alto=720.0, fondo=580.0, espesor=18.0):
        self.insp._on_dimensiones_header_cambiadas(ancho, alto, fondo, espesor)

    def test_ancho_negativo_avisa_y_restaura_la_cabecera(self):
        self._editar_cabecera(ancho=-100.0)
        self.assertEqual(len(self.avisos), 1)
        self.assertIn("Ancho", self.avisos[0])
        self.assertEqual(float(self.obj.Ancho), 600.0)
        self.assertNotIn("Invalid", self.obj.State)
        self.assertEqual(self.insp.micro_header.spin_w.value(), 600.0)

    def test_cero_en_alto_y_fondo_avisa_sin_tumbar_el_objeto(self):
        self._editar_cabecera(alto=0.0)
        self._editar_cabecera(fondo=0.0)
        self.assertEqual(len(self.avisos), 2)
        self.assertEqual(float(self.obj.Alto), 720.0)
        self.assertEqual(float(self.obj.FondoModulo), 580.0)
        self.assertNotIn("Invalid", self.obj.State)

    def test_nan_no_pasa_al_objeto(self):
        self._editar_cabecera(ancho=float("nan"))
        self.assertEqual(len(self.avisos), 1)
        self.assertEqual(float(self.obj.Ancho), 600.0)

    def test_rechazo_no_deja_entrada_de_deshacer(self):
        antes = self.doc.UndoCount
        self._editar_cabecera(ancho=-100.0)
        self.assertEqual(self.doc.UndoCount, antes)

    def test_valor_valido_se_escribe_sin_aviso_y_deshace(self):
        antes = self.doc.UndoCount
        self._editar_cabecera(ancho=550.0)
        self.assertEqual(self.avisos, [])
        self.assertEqual(float(self.obj.Ancho), 550.0)
        self.assertEqual(self.doc.UndoCount, antes + 1)
        self.doc.undo()
        self.doc.recompute()
        self.assertEqual(float(self.obj.Ancho), 600.0)

    def test_espesor_que_no_cabe_se_rechaza_y_restaura(self):
        self._editar_cabecera(ancho=600.0, espesor=300.0)
        self.assertEqual(len(self.avisos), 1)
        self.assertEqual(int(self.obj.Espesor), 18)
        self.assertEqual(self.insp.micro_header.spin_e.value(), 18.0)

    def test_panel_coco_rechaza_ancho_negativo_sin_escribir(self):
        from freecad.vdo.ui.coco_unified_task import CocoUnifiedTaskPanel

        with mock.patch(
                "freecad.vdo.ui.coco_unified_task.avisar_medida_invalida",
                side_effect=lambda _padre, mensaje: self.avisos.append(mensaje)):
            panel = CocoUnifiedTaskPanel(self.obj, on_accept=None, on_cancel=None,
                                         auto_transaction=False)
            panel.form_coco.campos["ancho"].widget.setValue(-100.0)
            aceptado = panel.accept()
        self.assertFalse(aceptado)
        self.assertEqual(len(self.avisos), 1)
        self.assertIn("Ancho", self.avisos[0])
        self.assertEqual(float(self.obj.Ancho), 600.0)
        self.assertNotIn("Invalid", self.obj.State)
        self.assertEqual(panel.form_coco.campos["ancho"].widget.value(), 600.0)


@requiere_freecad
@requiere_qt
class InspectorDocumentoCerradoTests(unittest.TestCase):
    """D-23: el inspector sigue vivo tras cerrar el documento de su COCO.

    Al cerrar el documento, el objeto queda borrado. Una edición que llegue después
    (p. ej. focus-out de un spinbox al destruir el inspector) no debe tocar el objeto.
    """

    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget

        self.doc = App.newDocument("TestInspectorDocumentoCerrado")
        self.nombre_doc = self.doc.Name
        self.obj = make_coco(self.doc, {"nombre": "COCO_C", "ancho": 600.0,
                                        "alto": 720.0, "fondo_modulo": 580.0,
                                        "espesor": 18})
        self.doc.recompute()
        self.insp = VDOUniversalInspectorWidget()
        self.addCleanup(self.insp.deleteLater)
        self.insp.cargar_coco(self.obj)

    def tearDown(self):
        try:
            App.getDocument(self.nombre_doc)
        except NameError:  # el documento ya estaba cerrado
            return
        App.closeDocument(self.nombre_doc)

    def test_editar_cabecera_con_documento_cerrado_no_lanza(self):
        App.closeDocument(self.nombre_doc)
        self.insp._on_dimensiones_header_cambiadas(550.0, 720.0, 580.0, 18.0)


if __name__ == "__main__":
    unittest.main()
