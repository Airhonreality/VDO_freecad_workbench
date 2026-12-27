"""Prueba GUI: el módulo recién creado se dibuja (defecto P1 QA GUI).

Requiere FreeCAD con GUI (GuiUp). Usa el adjuntor real de ui/interfaz y comprueba el
estado de presentación que el usuario ve: proxy VDO instalado, modo de visualización
activo y el objeto visible en la vista. Sin GUI se omite.
"""

from __future__ import annotations

import unittest

import FreeCAD as App
import FreeCADGui as Gui

from freecad.vdo.creacion import crear_modulo_interactivo
from freecad.vdo.ui.interfaz import adjuntar_vista
from tests.soporte.requisitos import requiere_gui


@requiere_gui(motivo="necesita ViewProvider y vista 3D")
class ModuloCreadoSeDibujaTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestGuiVP")
        App.setActiveDocument(self.doc.Name)

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def _crear_coco_con_vista(self, nombre):
        obj = crear_modulo_interactivo("coco_4c", {"nombre": nombre}, adjuntar_vista=adjuntar_vista)
        obj.ViewObject.Visibility = True
        self.doc.recompute()
        return obj

    def test_coco_tiene_proxy_vdo_y_modo_de_visualizacion(self):
        obj = self._crear_coco_con_vista("COCO_GUI_PROXY")
        proxy = getattr(obj.ViewObject, "Proxy", None)
        self.assertIsNotNone(proxy, "el COCO recién creado debe tener proxy VDO")
        self.assertTrue(hasattr(proxy, "get_panel_class"))
        raiz = obj.ViewObject.RootNode
        conmutador = [raiz.getChild(i) for i in range(raiz.getNumChildren())
                      if type(raiz.getChild(i)).__name__ == "SoSwitch"]
        self.assertTrue(conmutador, "el RootNode debe contener el SoSwitch de visualización")
        self.assertNotEqual(conmutador[0].whichChild.getValue(), -1,
                            "whichChild=-1 significa que nada se dibuja")

    def test_coco_visible_en_la_vista(self):
        obj = self._crear_coco_con_vista("COCO_GUI_VISIBLE")
        self.assertTrue(obj.ViewObject.Visibility)
        self.assertTrue(obj.ViewObject.isVisible(),
                        "el COCO debe estar visible en la vista 3D")
        self.assertIsNotNone(Gui.ActiveDocument.getObject(obj.Name))
