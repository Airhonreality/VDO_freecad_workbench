"""R21-03 (ronda 22): cancelar un comando no deja en el documento las hojas Params y Params_Melamina.

Antes, el guardián creaba las hojas antes de abrir la transacción del módulo (creacion.py), así
que cancelar solo quitaba el módulo y las hojas quedaban en el documento del usuario. Ahora van
dentro de la transacción: cancelar las deshace y aceptar las conserva.

Límite conocido (no cubierto aquí): mientras el panel está abierto, las hojas ya existen en el
documento, porque la pieza de un panel usa <<Params>> al crearse (cad/panel.py). Quitarlo del
todo es una decisión de diseño pendiente.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from freecad.vdo.core.aperturas import APERTURA_TIRADOR
from tests.soporte.qt import qapplication
from tests.soporte.requisitos import requiere_freecad, requiere_qt

MODULOS = ("panel_estandar", "panel_fachada", "panel_division", "coco_4c", "zocalo",
           "puerta", "cajon_oculta")
HOJAS = {"Params", "Params_Melamina"}
# Configuración que pasa el comando real además de la spec (commands.py, CmdPuerta).
CONFIG_DEL_COMANDO = {"puerta": {"sistema_apertura": APERTURA_TIRADOR}}


@requiere_freecad
@requiere_qt
class ParamsNoPersistenAlCancelarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._qapp = qapplication()

    def setUp(self):
        self.doc = App.newDocument("TestParamsCancelar")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _abrir_y_resolver(self, clave, resolver):
        """Crea el módulo con un panel falso que se resuelve con `resolver(on_accept, on_cancel)`."""
        from freecad.vdo.creacion import crear_modulo_interactivo

        def abrir_panel(spec, obj, on_accept, on_cancel):
            resolver(on_accept, on_cancel)

        def colocar(obj, on_done=None, on_cancel=None):
            on_done()

        crear_modulo_interactivo(clave, CONFIG_DEL_COMANDO.get(clave), abrir_panel=abrir_panel,
                                 colocar=colocar)

    def test_cancelar_no_deja_hojas_ni_objetos_en_el_documento(self):
        for clave in MODULOS:
            with self.subTest(modulo=clave):
                self._abrir_y_resolver(clave, lambda aceptar, cancelar: cancelar())
                nombres = [obj.Name for obj in self.doc.Objects]
                self.assertEqual(nombres, [],
                                 "cancelar debe dejar el documento como estaba")

    def test_aceptar_conserva_las_hojas_del_entorno(self):
        for clave in MODULOS:
            with self.subTest(modulo=clave):
                self._abrir_y_resolver(clave, lambda aceptar, cancelar: aceptar())
                nombres = {obj.Name for obj in self.doc.Objects}
                self.assertTrue(HOJAS <= nombres,
                                "aceptar debe conservar Params y Params_Melamina")
                for nombre in HOJAS:
                    self.doc.removeObject(nombre)


if __name__ == "__main__":
    unittest.main()
