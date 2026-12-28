"""D-07 (ronda 12): una puerta colgada de un COCO conserva su posición relativa al COCO.

Antes, `PuertaFeature.execute` escribía `LocalPlacement` desde PosX/PosY/PosZ (con el
desplazamiento de fachada mezclado). Al recalcular el COCO, la propagación recomponía
`COCO.Placement * LocalPlacement` con ese valor y la puerta perdía la posición que le dio la
colocación. Ahora el desplazamiento va en la geometría y `execute` no escribe posición.

El flujo se recorre igual que en la GUI: comando (selección -> COCO), factoría, panel aceptado y
colocación con destino. No se fija `LocalPlacement` a mano. Se usan dos COCO en posiciones
distintas y dos destinos por puerta, ninguno en el origen. Ningún número ni nombre de la
referencia aparece en la lógica.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad

_DOC = "TestPuertaPosicionRelativa"


def _vec(x, y, z=0.0):
    return App.Vector(x, y, z)


def _pose(x, y, z=0.0):
    return App.Placement(_vec(x, y, z), App.Rotation())


def _relativa(coco, inserto):
    """Pose de la puerta respecto al COCO, calculada desde los Placement del modelo."""
    return coco.Placement.inverse().multiply(inserto.Placement)


@requiere_freecad
class PuertaPosicionRelativaTests(unittest.TestCase):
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

    def _puerta_colocada(self, coco, destino):
        """Crea la puerta como en la GUI: el comando toma el COCO de la selección y la
        colocación la deja en `destino` (mundo), luego confirma."""
        from freecad.vdo.commands import CmdPuerta
        from freecad.vdo.creacion import crear_modulo_interactivo

        comando = CmdPuerta()
        cfg = comando._configuracion_con_contenedor([coco])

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
        puerta = self._puerta_colocada(coco, destino)
        self.doc.recompute()
        return coco, puerta

    def test_al_colocar_queda_en_el_destino_del_mundo(self):
        for destino in ((1200.0, 300.0, 0.0), (800.0, 0.0, 0.0)):
            with self.subTest(destino=destino):
                _, puerta = self._caso((1000.0, 0.0, 0.0), destino, f"col_{destino[0]:.0f}")
                self.assertAlmostEqual(puerta.Placement.Base.x, destino[0], places=6)
                self.assertAlmostEqual(puerta.Placement.Base.y, destino[1], places=6)

    def test_la_pose_relativa_queda_en_local_placement(self):
        origen = (1000.0, 250.0, 0.0)
        for destino in ((1200.0, 400.0, 0.0), (800.0, 250.0, 0.0)):
            with self.subTest(destino=destino):
                coco, puerta = self._caso(origen, destino, f"lp_{destino[0]:.0f}")
                esperada = _relativa(coco, puerta)
                self.assertAlmostEqual(puerta.LocalPlacement.Base.x, esperada.Base.x, places=6)
                self.assertAlmostEqual(puerta.LocalPlacement.Base.y, esperada.Base.y, places=6)
                self.assertAlmostEqual(puerta.LocalPlacement.Base.x,
                                       destino[0] - origen[0], places=6)

    def test_recalcular_el_coco_no_mueve_la_puerta(self):
        for destino in ((1200.0, 300.0, 0.0), (800.0, 0.0, 0.0)):
            with self.subTest(destino=destino):
                coco, puerta = self._caso((1000.0, 0.0, 0.0), destino,
                                          f"rec_{destino[0]:.0f}")
                antes = puerta.Placement.Base
                coco.touch()
                self.doc.recompute()
                self.assertAlmostEqual(puerta.Placement.Base.x, antes.x, places=6)
                self.assertAlmostEqual(puerta.Placement.Base.y, antes.y, places=6)

    def test_mover_el_coco_conserva_la_posicion_relativa(self):
        for nuevo_origen in ((2000.0, 0.0, 0.0), (-400.0, 900.0, 0.0)):
            with self.subTest(nuevo_origen=nuevo_origen):
                coco, puerta = self._caso((1000.0, 0.0, 0.0), (1200.0, 0.0, 0.0),
                                          f"mov_{nuevo_origen[0]:.0f}")
                relativa_antes = _relativa(coco, puerta)
                coco.Placement = _pose(*nuevo_origen)
                self.doc.recompute()
                relativa_despues = _relativa(coco, puerta)
                self.assertAlmostEqual(relativa_despues.Base.x, relativa_antes.Base.x, places=6)
                self.assertAlmostEqual(relativa_despues.Base.y, relativa_antes.Base.y, places=6)
                self.assertAlmostEqual(relativa_despues.Base.x, 1200.0 - 1000.0, places=6)

    def test_dos_cocos_no_se_mueven_entre_si_sus_puertas(self):
        coco_a, pue_a = self._caso((1000.0, 0.0, 0.0), (1200.0, 0.0, 0.0), "dos_a")
        coco_b, pue_b = self._caso((-300.0, 2000.0, 0.0), (800.0, 2000.0, 0.0), "dos_b")
        coco_a.Placement = _pose(3000.0, 0.0, 0.0)
        self.doc.recompute()
        self.assertAlmostEqual(pue_a.Placement.Base.x, 3000.0 + (1200.0 - 1000.0), places=6)
        self.assertAlmostEqual(pue_b.Placement.Base.x, 800.0, places=6)
        self.assertAlmostEqual(pue_b.Placement.Base.y, 2000.0, places=6)


if __name__ == "__main__":
    unittest.main()
