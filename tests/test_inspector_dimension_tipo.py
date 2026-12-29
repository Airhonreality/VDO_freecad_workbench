"""D-05 (ronda 7): el inspector no lee medidas de COCO de un objeto que no es COCO.

Un PANEL tiene Ancho y Espesor, así que la vigía de dimensiones lo entrega, pero no tiene
Alto ni FondoModulo. Antes, _on_dimension_cambiada restauraba la cabecera con esas medidas y
lanzaba AttributeError ('FeaturePython' object has no attribute 'Alto'). La regla sale del
tipo del modelo (core/view_base._es_coco), no del nombre del objeto. Se prueban un PANEL y un
COCO con medidas distintas.
"""

from __future__ import annotations

import unittest
from unittest import mock

import FreeCAD as App

from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt


@requiere_freecad
@requiere_qt
class InspectorDimensionPorTipoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        from freecad.vdo.creacion import crear_modulo_interactivo
        from freecad.vdo.cad.coco import make_coco
        from freecad.vdo.ui.universal_inspector import VDOUniversalInspectorWidget

        self.doc = App.newDocument("TestInspectorDimensionTipo")
        self.nombre_doc = self.doc.Name
        self.panel = crear_modulo_interactivo("panel_division", {"nombre": "Division_Tipo"})
        self.coco = make_coco(self.doc, {"nombre": "COCO_Tipo", "ancho": 650.0,
                                         "alto": 900.0, "fondo_modulo": 350.0, "espesor": 16})
        self.doc.recompute()
        self.insp = VDOUniversalInspectorWidget()
        self.addCleanup(self.insp.deleteLater)

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def test_panel_no_tiene_alto_y_el_inspector_no_lo_lee(self):
        # Precondición del caso: el PANEL tiene Ancho y Espesor, pero no Alto.
        self.assertFalse(hasattr(self.panel, "Alto"))
        self.insp.mostrar_objeto(self.panel)

        with mock.patch.object(self.insp, "_restaurar_cabecera") as cabecera, \
                mock.patch.object(self.insp, "_actualizar_vista_completa") as vista:
            self.panel.Ancho = 520.0
            self.doc.recompute()

        cabecera.assert_not_called()
        vista.assert_not_called()

    def test_cambio_de_dimension_en_panel_no_lanza_excepcion(self):
        self.insp.mostrar_objeto(self.panel)

        # Llamada directa al manejador: antes lanzaba AttributeError al leer Alto.
        self.insp._on_dimension_cambiada(self.panel)

    def test_cambio_de_ancho_en_coco_sigue_refrescando_la_cabecera(self):
        # Control con otro tipo y otras medidas: el COCO sí refresca la cabecera.
        from freecad.vdo.cad.coco import asignar_dimensiones_coco

        self.insp.cargar_coco(self.coco)
        asignar_dimensiones_coco(self.coco, {"ancho": 780.0})
        self.doc.recompute()

        self.assertAlmostEqual(self.insp.micro_header.spin_w.value(), 780.0, places=3)


if __name__ == "__main__":
    unittest.main()
