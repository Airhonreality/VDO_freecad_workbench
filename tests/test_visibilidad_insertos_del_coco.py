"""Ronda 15 (BUG-08, decisión del director): los insertos siguen la visibilidad de su COCO.

Antes, ocultar un COCO dejaba visibles sus cajones y divisiones (U ronda 13, paso 7; sonda GUI):
no había ninguna regla que propagara la visibilidad. Ahora la base de los ViewProviders VDO
(`VDOViewProviderBase.onChanged`) aplica una sola regla a todo lo que el objeto reclama
(`claimChildren`), sin lógica por tipo:
- contenedor oculto: se ocultan sus hijos visibles y se marcan como ocultos por el contenedor;
- contenedor visible: se muestran solo los hijos marcados;
- un hijo que se oculta o muestra a mano pierde la marca, así que mostrar el contenedor no lo
  vuelve a mostrar.

Este archivo fija:
- la regla pura (headless, con vistas falsas): ocultar, mostrar y ocultado a propósito;
- el escenario real en la GUI (xvfb): dos COCO con cajón y división cada uno; ocultar uno no
  cambia el otro; mostrar devuelve los hijos; un hijo ocultado a propósito sigue oculto.
Se omite la parte GUI sin xvfb-run.

Ningún nombre ni medida de la referencia aparece en la lógica.
"""

from __future__ import annotations

import unittest

from tests.soporte.gui_xvfb import disponible_gui, ejecutar_escenario_gui
from tests.soporte.requisitos import requiere_freecad

_ESCENARIO = """
doc = App.newDocument("EscenarioVisibilidad")
vdo_guard(doc)
coco_a = crear_modulo_interactivo("coco_4c", {"nombre": "COCO_A"}, adjuntar_vista=reparar_viewprovider)
coco_b = crear_modulo_interactivo("coco_4c", {"nombre": "COCO_B"}, adjuntar_vista=reparar_viewprovider)
procesar()
from freecad.vdo.commands import CmdCajonOculta, CmdPanelDivision
crear("cajon_oculta", CmdCajonOculta, [coco_a], "Cajon_A")
crear("panel_division", CmdPanelDivision, [coco_a], "Division_A")
crear("cajon_oculta", CmdCajonOculta, [coco_b], "Cajon_B")
crear("panel_division", CmdPanelDivision, [coco_b], "Division_B")
NOMBRES = ["COCO_A", "Cajon_A", "Division_A", "COCO_B", "Cajon_B", "Division_B"]


def vista(nombre):
    return doc.getObject(nombre).ViewObject


def estado():
    return {n: bool(vista(n).Visibility) for n in NOMBRES}


def fijar(nombre, valor):
    vista(nombre).Visibility = valor
    procesar(0.5)


pasos = {"base": estado()}
fijar("COCO_A", False)
pasos["a_oculto"] = estado()
resultado["escena_a_oculto"] = {n: bool(vista(n).isVisible()) for n in ("Cajon_A", "Division_A", "Cajon_B")}
fijar("COCO_A", True)
pasos["a_visible"] = estado()
fijar("COCO_B", False)
pasos["b_oculto"] = estado()
fijar("COCO_B", True)
fijar("Cajon_A", False)
fijar("COCO_A", False)
fijar("COCO_A", True)
pasos["oculto_a_proposito"] = estado()
resultado["pasos"] = pasos
"""


@requiere_freecad
class PropagarVisibilidadReglaTests(unittest.TestCase):
    """La regla pura, con vistas falsas (sin GUI)."""

    class _Vista:
        def __init__(self, visible=True):
            self.Visibility = visible

        def addProperty(self, _tipo, nombre, _grupo, _doc):
            setattr(self, nombre, False)

    def _marca(self, vista):
        from freecad.vdo.cad.propiedades import MARCA_OCULTO_POR_CONTENEDOR as NOMBRE
        return bool(getattr(vista, NOMBRE, False))

    def test_contenedor_oculto_oculta_hijos_visibles_y_los_marca(self):
        from freecad.vdo.cad.propiedades import propagar_visibilidad
        contenedor = self._Vista(visible=False)
        cajon, division = self._Vista(True), self._Vista(True)
        propagar_visibilidad(contenedor, [cajon, division])
        self.assertFalse(cajon.Visibility)
        self.assertFalse(division.Visibility)
        self.assertTrue(self._marca(cajon))
        self.assertTrue(self._marca(division))

    def test_contenedor_visible_muestra_solo_los_marcados(self):
        from freecad.vdo.cad.propiedades import propagar_visibilidad
        contenedor = self._Vista(visible=False)
        cajon = self._Vista(True)
        ocultado_a_mano = self._Vista(False)
        propagar_visibilidad(contenedor, [cajon, ocultado_a_mano])
        contenedor.Visibility = True
        propagar_visibilidad(contenedor, [cajon, ocultado_a_mano])
        self.assertTrue(cajon.Visibility)
        self.assertFalse(ocultado_a_mano.Visibility, "un hijo oculto a mano no se muestra")
        self.assertFalse(self._marca(ocultado_a_mano))


@unittest.skipUnless(disponible_gui(), "necesita xvfb-run y el binario gráfico de freecad")
class VisibilidadGuiInsertosDelCocoTests(unittest.TestCase):
    """Escenario real en la GUI: dos COCO, cada uno con cajón y división."""

    @classmethod
    def setUpClass(cls):
        cls.resultado = ejecutar_escenario_gui(_ESCENARIO)

    def setUp(self):
        self.assertIsNotNone(self.resultado, "el escenario GUI no produjo resultado")
        self.assertNotIn("error", self.resultado, self.resultado.get("error", ""))
        self.pasos = self.resultado["pasos"]

    def _esperar(self, paso, esperado):
        for nombre, valor in esperado.items():
            with self.subTest(paso=paso, objeto=nombre):
                self.assertEqual(self.pasos[paso][nombre], valor)

    def test_base_todo_visible(self):
        self._esperar("base", {n: True for n in self.pasos["base"]})

    def test_ocultar_coco_oculta_sus_insertos_y_no_los_del_otro(self):
        self._esperar("a_oculto", {"COCO_A": False, "Cajon_A": False, "Division_A": False,
                                   "COCO_B": True, "Cajon_B": True, "Division_B": True})
        escena = self.resultado["escena_a_oculto"]
        self.assertFalse(escena["Cajon_A"], "el cajón de COCO_A se ve con COCO_A oculto")
        self.assertFalse(escena["Division_A"], "la división de COCO_A se ve con COCO_A oculto")
        self.assertTrue(escena["Cajon_B"], "el cajón de COCO_B no debe cambiar")

    def test_mostrar_coco_devuelve_sus_insertos(self):
        self._esperar("a_visible", {n: True for n in self.pasos["a_visible"]})

    def test_ocultar_el_otro_coco_no_cambia_a_este(self):
        self._esperar("b_oculto", {"COCO_B": False, "Cajon_B": False, "Division_B": False,
                                   "COCO_A": True, "Cajon_A": True, "Division_A": True})

    def test_hijo_ocultado_a_proposito_sigue_oculto_al_mostrar_el_coco(self):
        self._esperar("oculto_a_proposito", {"COCO_A": True, "Cajon_A": False,
                                             "Division_A": True, "COCO_B": True,
                                             "Cajon_B": True, "Division_B": True})


if __name__ == "__main__":
    unittest.main()
