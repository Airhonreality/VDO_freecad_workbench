"""Nivel 2: el módulo nace con su vista adjuntada (BUG-08, ronda 6).

Un Part::FeaturePython creado sin el ViewProvider de VDO queda con DisplayMode None y su
nodo no entra en la escena: isVisible() es False aunque Visibility sea True. La interfaz
inyecta la función que adjunta la vista, igual que el panel y la colocación. Estos tests
fijan que se llama con el objeto recién creado y antes de abrir el panel.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from freecad.vdo.creacion import crear_modulo_interactivo
from tests.soporte.requisitos import requiere_freecad


@requiere_freecad
class AdjuntarVistaAlNacerTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestVistaAlNacer")
        App.setActiveDocument(self.doc.Name)

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def _interfaz(self, orden):
        def adjuntar(obj):
            orden.append(("adjuntar", obj.Name))

        def abrir_panel(spec, obj, on_accept, on_cancel):
            orden.append(("panel", obj.Name))
            on_accept()

        def colocar(obj, on_done, on_cancel):
            orden.append(("colocar", obj.Name))
            on_done()

        return adjuntar, abrir_panel, colocar

    def _comprobar_orden(self, clave, config):
        orden = []
        adjuntar, abrir_panel, colocar = self._interfaz(orden)
        obj = crear_modulo_interactivo(
            clave, config, abrir_panel=abrir_panel, colocar=colocar,
            adjuntar_vista=adjuntar)
        self.assertIsNotNone(obj)
        self.assertEqual(orden[0], ("adjuntar", obj.Name),
                         "la vista debe adjuntarse antes de abrir el panel")
        self.assertIn(("panel", obj.Name), orden)
        self.assertLess(orden.index(("adjuntar", obj.Name)),
                        orden.index(("panel", obj.Name)))

    def test_coco_adjunta_la_vista_antes_del_panel(self):
        self._comprobar_orden("coco_4c", {"nombre": "Coco_Vista_A"})

    def test_coco_con_otras_medidas_adjunta_la_vista_antes_del_panel(self):
        self._comprobar_orden("coco_4c", {
            "nombre": "Coco_Vista_B", "alto": 900.0, "ancho": 450.0,
            "fondo_modulo": 350.0, "espesor": 16})

    def test_panel_division_adjunta_la_vista_antes_del_panel(self):
        self._comprobar_orden("panel_division", {"nombre": "Division_Vista"})

    def test_sin_adjuntar_vista_el_flujo_no_cambia(self):
        # Sin GUI no hay vista que adjuntar: el módulo se crea igual que antes.
        obj = crear_modulo_interactivo("coco_4c", {"nombre": "Coco_Sin_Vista"})
        self.assertIsNotNone(self.doc.getObject(obj.Name))


@requiere_freecad
class CableadoVistaEnComandoTests(unittest.TestCase):
    """El comando de creación con GUI pasa la función que adjunta la vista."""

    def test_comando_coco_con_gui_inyecta_adjuntar_vista(self):
        from unittest import mock

        from freecad.vdo import commands
        from freecad.vdo.ui.view_providers import reparar_viewprovider

        capturadas = {}

        def falsa(clave, config=None, **kwargs):
            capturadas.update(kwargs)
            return None

        with mock.patch.object(commands, "_gui_activa", return_value=True), \
                mock.patch("freecad.vdo.creacion.crear_modulo_interactivo", falsa):
            commands.CmdCoco4C().Activated()

        self.assertIs(capturadas.get("adjuntar_vista"), reparar_viewprovider)


if __name__ == "__main__":
    unittest.main()
