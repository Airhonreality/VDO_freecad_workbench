"""Ronda 15 (división en la raíz): un inserto creado con COCO seleccionado cuelga de ese COCO.

Causa: D-09 (111dcf0) quitó COCO.Hijos, la única escritura del padre que hacía que el árbol de
FreeCAD reclamara al hijo al crearlo. Esa escritura se sustituyó por `padre.touch()` en
asociar_inserto, y D-10 (5343911) lo retiró. Con ParentCOCO escrito, el árbol deja el hijo en la
raíz hasta que el COCO cambie. Sondas: el árbol reubica al hijo solo tras touch del COCO.

Este archivo fija:
- asociar_inserto marca el contenedor como cambiado (headless);
- el árbol real de la GUI cuelga cajón, puerta y división del COCO seleccionado, con dos COCO;
  sin COCO seleccionado, el inserto queda en la raíz (GUI bajo Xvfb; se omite sin xvfb-run).

Ningún nombre ni medida de la referencia aparece en la lógica.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.gui_xvfb import disponible_gui, ejecutar_escenario_gui
from tests.soporte.requisitos import requiere_freecad

_ESCENARIO = """
doc = App.newDocument("EscenarioArbol")
vdo_guard(doc)
coco_a = crear_modulo_interactivo("coco_4c", {"nombre": "COCO_A"}, adjuntar_vista=reparar_viewprovider)
coco_b = crear_modulo_interactivo("coco_4c", {"nombre": "COCO_B"}, adjuntar_vista=reparar_viewprovider)
procesar()
from freecad.vdo.commands import CmdCajonOculta, CmdPanelDivision, CmdPuerta
casos = {
    "division_con_coco_b": crear("panel_division", CmdPanelDivision, [coco_b], "Division_B"),
    "cajon_con_coco_a": crear("cajon_oculta", CmdCajonOculta, [coco_a], "Cajon_A"),
    "puerta_con_coco_a": crear("puerta", CmdPuerta, [coco_a], "Puerta_A"),
    "division_sin_coco": crear("panel_division", CmdPanelDivision, [], "Division_Suelta"),
}
for clave, obj in casos.items():
    resultado[clave] = {"rutas": rutas_de(obj.Label), "etiqueta": obj.Label, "doc": doc.Name}
"""


@requiere_freecad
class AsociarInsertoMarcaContenedorTests(unittest.TestCase):
    """Contrato de la pertenencia: escribir ParentCOCO avisa al contenedor para que el árbol lo
    reclame."""

    def setUp(self):
        self.doc = App.newDocument("DocArbolAsociar")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def test_asociar_inserto_marca_el_contenedor_como_cambiado(self):
        from freecad.vdo.cad.cascada_borrado import asociar_inserto
        from freecad.vdo.commands import CmdCajonOculta
        from freecad.vdo.creacion import crear_modulo_interactivo
        from freecad.vdo.cad.guardian import vdo_guard

        vdo_guard(self.doc)
        coco = crear_modulo_interactivo("coco_4c", {"nombre": "COCO_A"})
        self.doc.recompute()
        self.assertNotIn("Touched", coco.State)
        cajon = crear_modulo_interactivo("cajon_oculta", CmdCajonOculta()._configuracion())
        asociar_inserto(coco, cajon)
        self.assertIn("Touched", coco.State, "el COCO no se marcó: el árbol no reclama el hijo")


@unittest.skipUnless(disponible_gui(), "necesita xvfb-run y el binario gráfico de freecad")
class ArbolGuiCuelgaInsertosDelCocoTests(unittest.TestCase):
    """Flujo de creación en la GUI real: el inserto cuelga del COCO seleccionado en el árbol."""

    @classmethod
    def setUpClass(cls):
        cls.resultado = ejecutar_escenario_gui(_ESCENARIO)

    def setUp(self):
        self.assertIsNotNone(self.resultado, "el escenario GUI no produjo resultado")
        self.assertNotIn("error", self.resultado, self.resultado.get("error", ""))

    def _ruta(self, caso):
        datos = self.resultado[caso]
        return datos["rutas"], datos["doc"], datos["etiqueta"]

    def test_division_con_coco_seleccionado_cuelga_de_ese_coco(self):
        rutas, doc, etiqueta = self._ruta("division_con_coco_b")
        self.assertEqual(rutas, [f"{doc}/COCO_B/{etiqueta}"])

    def test_cajon_con_coco_seleccionado_cuelga_de_ese_coco(self):
        rutas, doc, etiqueta = self._ruta("cajon_con_coco_a")
        self.assertEqual(rutas, [f"{doc}/COCO_A/{etiqueta}"])

    def test_puerta_con_coco_seleccionado_cuelga_de_ese_coco(self):
        rutas, doc, etiqueta = self._ruta("puerta_con_coco_a")
        self.assertEqual(rutas, [f"{doc}/COCO_A/{etiqueta}"])

    def test_sin_coco_seleccionado_la_division_queda_en_la_raiz(self):
        rutas, doc, etiqueta = self._ruta("division_sin_coco")
        self.assertEqual(rutas, [f"{doc}/{etiqueta}"])


if __name__ == "__main__":
    unittest.main()
