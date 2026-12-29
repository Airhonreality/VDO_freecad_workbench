"""R15-04 (ronda 16): el ancho por defecto de un cajón se deriva del interior del COCO que lo contiene.

Antes, LI y ancho de módulo salían de la especificación fija (564 y 600), y un cajón de 600 no
cabía en un COCO de 1770 con tres en fila. Ahora el COCO seleccionado da las medidas: LI es su
cavidad interior (ancho − 2 espesores) y el ancho de módulo es el ancho del COCO.

El flujo es el de la GUI: `CmdCajonOculta` toma el COCO de la selección y la factoría crea el
cajón. Se usan dos COCO de anchos distintos. Las expectativas se leen del propio COCO, no de un
número de la referencia. Sin COCO, el cajón conserva la especificación (caso sin contenedor).
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad

_DOC = "TestCajonAnchoPorCoco"
ANCHOS_COCO = (1770.0, 2115.0)


@requiere_freecad
class CajonAnchoPorCocoTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument(_DOC)
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _coco_de_ancho(self, nombre, ancho):
        from freecad.vdo.creacion import crear_modulo_interactivo
        coco = crear_modulo_interactivo("coco_4c", {"nombre": nombre, "ancho": ancho})
        self.doc.recompute()
        return coco

    def _cajon_en(self, coco, nombre):
        """Cajón creado con el COCO seleccionado, como en la GUI (sin panel ni colocación)."""
        from freecad.vdo.commands import CmdCajonOculta
        from freecad.vdo.creacion import crear_modulo_interactivo
        seleccion = [coco] if coco is not None else []
        cfg = CmdCajonOculta()._configuracion_con_contenedor(seleccion)
        cfg["nombre"] = nombre
        cajon = crear_modulo_interactivo("cajon_oculta", cfg)
        self.doc.recompute()
        return cajon

    def test_el_cajon_por_defecto_ocupa_el_interior_del_coco(self):
        for i, ancho in enumerate(ANCHOS_COCO):
            with self.subTest(ancho_coco=ancho):
                coco = self._coco_de_ancho(f"COCO_ancho_{i}", ancho)
                cajon = self._cajon_en(coco, f"Cajon_ancho_{i}")
                espesor = float(coco.Espesor)
                self.assertAlmostEqual(float(cajon.AnchoModulo), float(coco.Ancho), places=6)
                self.assertAlmostEqual(
                    float(cajon.AnchoLibre), float(coco.Ancho) - 2.0 * espesor, places=6)

    def test_el_cajon_por_defecto_cabe_dentro_del_coco(self):
        for i, ancho in enumerate(ANCHOS_COCO):
            with self.subTest(ancho_coco=ancho):
                coco = self._coco_de_ancho(f"COCO_cabe_{i}", ancho)
                cajon = self._cajon_en(coco, f"Cajon_cabe_{i}")
                self.assertLessEqual(float(cajon.AnchoModulo), float(coco.Ancho) + 1e-6)
                self.assertLessEqual(cajon.Shape.BoundBox.XLength, float(coco.Ancho) + 1e-6)
                self.assertTrue(cajon.Shape.isValid())

    def test_dos_cocos_de_distinto_ancho_dan_cajones_distintos(self):
        coco_a = self._coco_de_ancho("COCO_dif_A", ANCHOS_COCO[0])
        coco_b = self._coco_de_ancho("COCO_dif_B", ANCHOS_COCO[1])
        caj_a = self._cajon_en(coco_a, "Cajon_dif_A")
        caj_b = self._cajon_en(coco_b, "Cajon_dif_B")
        self.assertNotAlmostEqual(float(caj_a.AnchoModulo), float(caj_b.AnchoModulo), places=3)
        self.assertEqual(caj_a.ParentCOCO.Name, coco_a.Name)
        self.assertEqual(caj_b.ParentCOCO.Name, coco_b.Name)

    def test_sin_coco_el_cajon_conserva_la_especificacion(self):
        from freecad.vdo.core.module_specs import get_spec
        config = get_spec("cajon_oculta")["config"]
        cajon = self._cajon_en(None, "Cajon_suelto")
        self.assertAlmostEqual(float(cajon.AnchoModulo), float(config["ancho_modulo"]), places=6)
        self.assertAlmostEqual(float(cajon.AnchoLibre), float(config["ancho_libre"]), places=6)


if __name__ == "__main__":
    unittest.main()
