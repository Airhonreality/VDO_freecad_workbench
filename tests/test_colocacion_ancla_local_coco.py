"""R15-01 (ronda 16): el ancla de colocación se mide en el marco local del objeto.

Antes, `ancla_local` medía el `BoundBox` del objeto ya colocado, que está en mundo. El punto de
mundo pedido se restaba a esa medida y el cajón quedaba fuera de su COCO (X 15 en vez de 2130).
La pose escrita sí era correcta: `LocalPlacement` = mundo − COCO.Placement.

El flujo es el de la GUI: `preparar_colocacion` al empezar y `aplicar_colocacion` con el punto
del clic. No se usa `escribir_pose` directamente, porque eso salta el ancla. Se usan dos COCO en
posiciones distintas. Ningún número de la referencia aparece en la lógica.

R23-01 (ronda 24): el ancla de un cajón es el borde de su caja de módulo, no el de su forma. El
frente, que es la pieza más ancha, queda a la holgura lateral de ese borde. Las comprobaciones de X
miden el frente y no el BoundBox del cajón. El resto de la relación de pose no cambia.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from freecad.vdo.core.defaults import CAJON_HOLGURA_LAT_FACHADA
from tests.soporte.requisitos import requiere_freecad

_DOC = "TestColocacionAnclaLocal"


def _pose(x, y, z=0.0):
    return App.Placement(App.Vector(x, y, z), App.Rotation())


def _relativa(coco, inserto):
    """Pose del inserto respecto al COCO, calculada desde los Placement del modelo."""
    return coco.Placement.inverse().multiply(inserto.Placement)


def _xmin_frente(cajon):
    """Borde izquierdo del frente: la pieza más ancha del cajón (la caja es siempre más estrecha)."""
    return max(cajon.Shape.Solids, key=lambda s: s.BoundBox.XLength).BoundBox.XMin


@requiere_freecad
class ColocacionAnclaLocalTests(unittest.TestCase):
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

    def _cajon_colocado_en_punto(self, coco, punto, nombre):
        """Crea el cajón con su COCO seleccionado y lo coloca con el camino de la GUI.

        El punto es el de la esquina de anclaje del cajón en mundo (su BoundBox XMin, YMin, ZMin).
        """
        from freecad.vdo.cad.colocacion import aplicar_colocacion, preparar_colocacion
        from freecad.vdo.commands import CmdCajonOculta
        from freecad.vdo.creacion import crear_modulo_interactivo

        cfg = CmdCajonOculta()._configuracion_con_contenedor([coco])
        cfg["nombre"] = nombre

        def abrir_panel(spec, obj, on_accept, on_cancel):
            on_accept()

        def colocar(obj, on_done, on_cancel):
            plan = preparar_colocacion(obj)
            aplicar_colocacion(obj, App.Vector(*punto), plan)
            on_done()

        cajon = crear_modulo_interactivo(
            "cajon_oculta", cfg, abrir_panel=abrir_panel, colocar=colocar)
        self.doc.recompute()
        return cajon

    def _comprobar_punto_de_anclaje(self, cajon, punto):
        # El ancla es el borde del módulo: el frente queda a la holgura lateral de ese punto (R23-01).
        mundo = cajon.Shape.BoundBox
        self.assertAlmostEqual(_xmin_frente(cajon), punto[0] + CAJON_HOLGURA_LAT_FACHADA, places=6)
        self.assertAlmostEqual(mundo.YMin, punto[1], places=6)
        self.assertAlmostEqual(mundo.ZMin, punto[2], places=6)

    def test_el_punto_de_mundo_queda_en_el_anclaje_del_cajon(self):
        casos = (
            ((2115.0, 0.0, 100.0), (2130.0, 40.0, 150.0)),
            ((0.0, 0.0, 0.0), (800.0, 40.0, 150.0)),
        )
        for i, (origen, punto) in enumerate(casos):
            with self.subTest(origen=origen, punto=punto):
                coco = self._coco_en(f"COCO_anclaje_{i}", origen)
                cajon = self._cajon_colocado_en_punto(coco, punto, f"Cajon_anclaje_{i}")
                self._comprobar_punto_de_anclaje(cajon, punto)

    def test_local_placement_es_la_pose_relativa_al_coco(self):
        casos = (
            ((2115.0, 0.0, 100.0), (2130.0, 40.0, 150.0)),
            ((0.0, 0.0, 0.0), (800.0, 40.0, 150.0)),
        )
        for i, (origen, punto) in enumerate(casos):
            with self.subTest(origen=origen, punto=punto):
                coco = self._coco_en(f"COCO_rel_{i}", origen)
                cajon = self._cajon_colocado_en_punto(coco, punto, f"Cajon_rel_{i}")
                esperada = _relativa(coco, cajon)
                self.assertAlmostEqual(cajon.LocalPlacement.Base.x, esperada.Base.x, places=6)
                self.assertAlmostEqual(cajon.LocalPlacement.Base.y, esperada.Base.y, places=6)
                self.assertAlmostEqual(cajon.LocalPlacement.Base.z, esperada.Base.z, places=6)
                # Placement se deriva: COCO.Placement x LocalPlacement (D-10).
                compuesta = coco.Placement.multiply(cajon.LocalPlacement)
                self.assertAlmostEqual(cajon.Placement.Base.x, compuesta.Base.x, places=6)
                self.assertAlmostEqual(cajon.Placement.Base.z, compuesta.Base.z, places=6)

    def test_mover_el_coco_conserva_la_posicion_relativa_del_cajon(self):
        casos = (
            ((2115.0, 0.0, 100.0), (2130.0, 40.0, 150.0), (2600.0, 0.0, 100.0)),
            ((0.0, 0.0, 0.0), (800.0, 40.0, 150.0), (-300.0, 900.0, 0.0)),
        )
        for i, (origen, punto, nuevo_origen) in enumerate(casos):
            with self.subTest(origen=origen, nuevo_origen=nuevo_origen):
                coco = self._coco_en(f"COCO_mov_{i}", origen)
                cajon = self._cajon_colocado_en_punto(coco, punto, f"Cajon_mov_{i}")
                relativa_antes = _relativa(coco, cajon)
                coco.Placement = _pose(*nuevo_origen)
                self.doc.recompute()
                relativa_despues = _relativa(coco, cajon)
                self.assertAlmostEqual(relativa_despues.Base.x, relativa_antes.Base.x, places=6)
                self.assertAlmostEqual(relativa_despues.Base.y, relativa_antes.Base.y, places=6)
                self.assertAlmostEqual(relativa_despues.Base.z, relativa_antes.Base.z, places=6)
                # El anclaje sigue al COCO: el mismo desplazamiento que el del COCO.
                desplazamiento = App.Vector(nuevo_origen) - App.Vector(origen)
                self.assertAlmostEqual(
                    _xmin_frente(cajon) - punto[0], desplazamiento.x + CAJON_HOLGURA_LAT_FACHADA,
                    places=6)
                self.assertAlmostEqual(
                    cajon.Shape.BoundBox.ZMin - punto[2], desplazamiento.z, places=6)

    def test_dos_cocos_con_posiciones_distintas_no_se_mezclan(self):
        coco_a = self._coco_en("COCO_dos_A", (2115.0, 0.0, 100.0))
        coco_b = self._coco_en("COCO_dos_B", (0.0, 0.0, 0.0))
        caj_a = self._cajon_colocado_en_punto(coco_a, (2130.0, 40.0, 150.0), "Cajon_dos_A")
        caj_b = self._cajon_colocado_en_punto(coco_b, (800.0, 40.0, 150.0), "Cajon_dos_B")
        self._comprobar_punto_de_anclaje(caj_a, (2130.0, 40.0, 150.0))
        self._comprobar_punto_de_anclaje(caj_b, (800.0, 40.0, 150.0))
        self.assertEqual(caj_a.ParentCOCO.Name, coco_a.Name)
        self.assertEqual(caj_b.ParentCOCO.Name, coco_b.Name)


if __name__ == "__main__":
    unittest.main()
