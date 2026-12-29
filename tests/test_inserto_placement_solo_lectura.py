"""Ronda 15 (R12-C, decisión del director D-10): Placement de un inserto es solo de lectura.

`Placement` de un cajón, una puerta o una división se deriva siempre de
`COCO.Placement x LocalPlacement` (derivar_placement, en el execute). Si el editor de propiedades
lo ofrece como editable, un valor escrito a mano se revierte en silencio al recalcular. La
posición se edita por `LocalPlacement`, que es lo que muestra el formulario.

Este archivo fija:
- `Placement` de cada inserto queda marcado como solo lectura al crearlo;
- `LocalPlacement` sigue editable;
- escribir `LocalPlacement` se refleja en `Placement` tras recalcular (dos insertos, dos COCO);
- un archivo anterior a la corrección vuelve a marcarse al restaurarse (onDocumentRestored).

Se usan un cajón, una puerta y una división, en dos COCO con dos posiciones distintas. Ningún
nombre ni medida de la referencia aparece en la lógica.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad

_DOC = "DocInsertoPlacementSoloLectura"
ORIGEN_COCO = (1000.0, 0.0, 0.0)
DESPLAZAMIENTOS = (300.0, 800.0)


def _pose(x, y=0.0, z=0.0):
    return App.Placement(App.Vector(x, y, z), App.Rotation())


@requiere_freecad
class InsertoPlacementSoloLecturaTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument(_DOC)
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    # -----------------------------------------------------------------
    # Ayudas: caminos reales de creación (mismas configuraciones que el comando)
    # -----------------------------------------------------------------
    def _coco(self, nombre):
        from freecad.vdo.creacion import crear_modulo_interactivo
        coco = crear_modulo_interactivo("coco_4c", {"nombre": nombre})
        coco.Placement = _pose(*ORIGEN_COCO)
        self.doc.recompute()
        return coco

    def _inserto(self, clave_modulo, comando, coco):
        from freecad.vdo.creacion import crear_modulo_interactivo
        cfg = comando()._configuracion_con_contenedor([coco])
        return crear_modulo_interactivo(clave_modulo, cfg)

    def _insertos_de(self, coco):
        """Un cajón, una puerta y una división colgados de ``coco``."""
        from freecad.vdo.commands import CmdCajonOculta, CmdPanelDivision, CmdPuerta
        return [
            self._inserto("cajon_oculta", CmdCajonOculta, coco),
            self._inserto("puerta", CmdPuerta, coco),
            self._inserto("panel_division", CmdPanelDivision, coco),
        ]

    # -----------------------------------------------------------------
    # Pruebas
    # -----------------------------------------------------------------
    def test_placement_de_cada_inserto_es_solo_lectura(self):
        coco = self._coco("COCO_A")
        for obj in self._insertos_de(coco):
            with self.subTest(inserto=obj.Name):
                self.assertIn("ReadOnly", obj.getEditorMode("Placement"))

    def test_localplacement_sigue_editable(self):
        coco = self._coco("COCO_A")
        for obj in self._insertos_de(coco):
            with self.subTest(inserto=obj.Name):
                self.assertNotIn("ReadOnly", obj.getEditorMode("LocalPlacement"))

    def test_escribir_localplacement_se_refleja_en_placement_tras_recalcular(self):
        coco_a = self._coco("COCO_A")
        coco_b = self._coco("COCO_B")
        insertos_a = self._insertos_de(coco_a)
        insertos_b = self._insertos_de(coco_b)
        # Dos COCO con insertos distintos: se mueve uno de cada COCO, a posiciones distintas.
        for obj, dx in ((insertos_a[0], DESPLAZAMIENTOS[0]), (insertos_b[1], DESPLAZAMIENTOS[1])):
            obj.LocalPlacement = _pose(dx)
        self.doc.recompute()
        for obj, coco, dx in ((insertos_a[0], coco_a, DESPLAZAMIENTOS[0]),
                              (insertos_b[1], coco_b, DESPLAZAMIENTOS[1])):
            with self.subTest(inserto=obj.Name):
                esperado = coco.Placement.Base.x + dx
                self.assertAlmostEqual(obj.Placement.Base.x, esperado, places=6)

    def test_archivo_anterior_recupera_la_marca_al_restaurarse(self):
        coco = self._coco("COCO_A")
        for obj in self._insertos_de(coco):
            with self.subTest(inserto=obj.Name):
                # Un archivo guardado antes de la corrección no trae la marca.
                obj.setEditorMode("Placement", 0)
                obj.Proxy.onDocumentRestored(obj)
                self.assertIn("ReadOnly", obj.getEditorMode("Placement"))


if __name__ == "__main__":
    unittest.main()
