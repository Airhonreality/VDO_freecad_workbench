"""D-07 (ronda 12): el Panel División colgado de un COCO conserva su posición relativa al COCO.

Antes, PanelFeature no declaraba `LocalPlacement`. La colocación no tenía dónde guardar la pose
relativa y la propagación del COCO (`propagar_placement`) omitía la división (`hasattr`): al
mover o recalcular el COCO, la división se quedaba en el mundo. Ahora tiene `LocalPlacement`
como el cajón (6b3b11c).

El flujo se recorre igual que en la GUI: comando (selección -> COCO), factoría, panel aceptado y
colocación con destino. No se fija `LocalPlacement` a mano. Se usan dos COCO en posiciones
distintas y dos destinos por división, ninguno en el origen. Ningún número ni nombre de la
referencia aparece en la lógica.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad

_DOC = "TestDivisionPosicionRelativa"

# Medidas de la prueba (no de la referencia): se pasan explícitas para no depender de Params.
MEDIDAS = {"largo": 700.0, "ancho": 300.0, "espesor": 18.0}


def _vec(x, y, z=0.0):
    return App.Vector(x, y, z)


def _pose(x, y, z=0.0):
    return App.Placement(_vec(x, y, z), App.Rotation())


def _relativa(coco, inserto):
    """Pose de la división respecto al COCO, calculada desde los Placement del modelo."""
    return coco.Placement.inverse().multiply(inserto.Placement)


@requiere_freecad
class DivisionPosicionRelativaTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument(_DOC)
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _coco_en(self, nombre, origen):
        from freecad.vdo.creacion import crear_modulo_interactivo
        coco = crear_modulo_interactivo("coco_4c", {"nombre": nombre})
        coco.Placement = _pose(*origen)
        self.doc.recompute()
        return coco

    def _division_colocada(self, coco, destino):
        """Crea la división como en la GUI: el comando toma el COCO de la selección y la
        colocación la deja en `destino` (mundo), luego confirma."""
        from freecad.vdo.commands import CmdPanelDivision
        from freecad.vdo.creacion import crear_modulo_interactivo

        comando = CmdPanelDivision()
        cfg = {**comando._configuracion_con_contenedor([coco]), **MEDIDAS}

        def abrir_panel(spec, obj, on_accept, on_cancel):
            on_accept()

        def colocar(obj, on_done, on_cancel):
            from freecad.vdo.cad.colocacion import escribir_pose
            escribir_pose(obj, _pose(*destino))
            on_done()

        return crear_modulo_interactivo(
            comando.MODULE_KEY, cfg, abrir_panel=abrir_panel, colocar=colocar)

    def _caso(self, origen, destino, nombre):
        coco = self._coco_en(f"COCO_{nombre}", origen)
        division = self._division_colocada(coco, destino)
        self.doc.recompute()
        return coco, division

    def test_al_colocar_queda_en_el_destino_del_mundo(self):
        for destino in ((1200.0, 300.0, 0.0), (800.0, 0.0, 0.0)):
            with self.subTest(destino=destino):
                _, division = self._caso((1000.0, 0.0, 0.0), destino,
                                         f"col_{destino[0]:.0f}")
                self.assertAlmostEqual(division.Placement.Base.x, destino[0], places=6)
                self.assertAlmostEqual(division.Placement.Base.y, destino[1], places=6)

    def test_la_pose_relativa_queda_en_local_placement(self):
        origen = (1000.0, 250.0, 0.0)
        for destino in ((1200.0, 400.0, 0.0), (800.0, 250.0, 0.0)):
            with self.subTest(destino=destino):
                coco, division = self._caso(origen, destino, f"lp_{destino[0]:.0f}")
                esperada = _relativa(coco, division)
                self.assertAlmostEqual(division.LocalPlacement.Base.x, esperada.Base.x,
                                       places=6)
                self.assertAlmostEqual(division.LocalPlacement.Base.y, esperada.Base.y,
                                       places=6)
                self.assertAlmostEqual(division.LocalPlacement.Base.x,
                                       destino[0] - origen[0], places=6)

    def test_recalcular_el_coco_no_mueve_la_division(self):
        for destino in ((1200.0, 300.0, 0.0), (800.0, 0.0, 0.0)):
            with self.subTest(destino=destino):
                coco, division = self._caso((1000.0, 0.0, 0.0), destino,
                                            f"rec_{destino[0]:.0f}")
                antes = division.Placement.Base
                coco.touch()
                self.doc.recompute()
                self.assertAlmostEqual(division.Placement.Base.x, antes.x, places=6)
                self.assertAlmostEqual(division.Placement.Base.y, antes.y, places=6)

    def test_mover_el_coco_conserva_la_posicion_relativa(self):
        for nuevo_origen in ((2000.0, 0.0, 0.0), (-400.0, 900.0, 0.0)):
            with self.subTest(nuevo_origen=nuevo_origen):
                coco, division = self._caso((1000.0, 0.0, 0.0), (1200.0, 0.0, 0.0),
                                            f"mov_{nuevo_origen[0]:.0f}")
                relativa_antes = _relativa(coco, division)
                coco.Placement = _pose(*nuevo_origen)
                self.doc.recompute()
                relativa_despues = _relativa(coco, division)
                self.assertAlmostEqual(relativa_despues.Base.x, relativa_antes.Base.x, places=6)
                self.assertAlmostEqual(relativa_despues.Base.y, relativa_antes.Base.y, places=6)
                self.assertAlmostEqual(relativa_despues.Base.x, 1200.0 - 1000.0, places=6)

    def test_dos_cocos_no_se_mueven_entre_si_sus_divisiones(self):
        coco_a, div_a = self._caso((1000.0, 0.0, 0.0), (1200.0, 0.0, 0.0), "dos_a")
        coco_b, div_b = self._caso((-300.0, 2000.0, 0.0), (800.0, 2000.0, 0.0), "dos_b")
        coco_a.Placement = _pose(3000.0, 0.0, 0.0)
        self.doc.recompute()
        self.assertAlmostEqual(div_a.Placement.Base.x, 3000.0 + (1200.0 - 1000.0), places=6)
        self.assertAlmostEqual(div_b.Placement.Base.x, 800.0, places=6)
        self.assertAlmostEqual(div_b.Placement.Base.y, 2000.0, places=6)


if __name__ == "__main__":
    unittest.main()
