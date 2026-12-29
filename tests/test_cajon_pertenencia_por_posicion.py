"""R23-03 (ronda 24): la pertenencia de un inserto a su COCO se decide por la posición donde queda.

Antes, ParentCOCO solo se escribía al crear el cajón, desde la selección. Un cajón colocado dentro
de un COCO sin tenerlo seleccionado quedaba en la raíz del documento, sin COCO. Ahora la colocación
asigna ParentCOCO al COCO cuyo volumen contiene el inserto en su nueva pose, o None si ninguno lo
contiene.

La prueba no fija ninguna medida de la referencia: los COCO se crean con anchos distintos y la
pertenencia se lee de su volumen real.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad


def _largo_frente(caj):
    """Largo en X del frente: la pieza más ancha del cajón (la caja siempre es más estrecha)."""
    return max(s.BoundBox.XLength for s in caj.Shape.Solids)


def _dentro(bb_interno, bb_externo, tol=1e-6):
    return (bb_interno.XMin >= bb_externo.XMin - tol and bb_interno.XMax <= bb_externo.XMax + tol
            and bb_interno.YMin >= bb_externo.YMin - tol and bb_interno.YMax <= bb_externo.YMax + tol
            and bb_interno.ZMin >= bb_externo.ZMin - tol and bb_interno.ZMax <= bb_externo.ZMax + tol)


@requiere_freecad
class PertenenciaPorPosicionTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestPertenenciaPorPosicion")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _coco(self, nombre, ancho, x=0.0):
        from freecad.vdo.creacion import crear_modulo_interactivo
        coco = crear_modulo_interactivo("coco_4c", {"nombre": nombre, "ancho": ancho,
                                                    "alto": 780.0, "fondo_modulo": 580.0})
        coco.Placement = App.Placement(App.Vector(x, 0, 0), App.Rotation())
        self.doc.recompute()
        return coco

    def _cajon_sin_seleccion(self, nombre):
        """Cajón creado como lo crea el comando sin COCO seleccionado (no queda asociado)."""
        from freecad.vdo.commands import CmdCajonOculta
        from freecad.vdo.creacion import crear_modulo_interactivo
        cfg = CmdCajonOculta()._configuracion_con_contenedor([])
        cfg["nombre"] = nombre
        caj = crear_modulo_interactivo("cajon_oculta", cfg)
        self.doc.recompute()
        return caj

    def _colocar(self, obj, punto):
        """Coloca `obj` con su anclaje en `punto` (mundo), como un ΔX o un clic."""
        from freecad.vdo.cad.colocacion import aplicar_colocacion, preparar_colocacion
        aplicar_colocacion(obj, App.Vector(punto), preparar_colocacion(obj))
        self.doc.recompute()

    def test_dos_cajones_con_dx_0_quedan_en_su_coco(self):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        coco = self._coco("COCO_Dx0", 955.0)
        c1 = self._cajon_sin_seleccion("Cajon_Dx0_1")
        c2 = self._cajon_sin_seleccion("Cajon_Dx0_2")
        self._colocar(c1, (0.0, 0.0, 0.0))
        self._colocar(c2, (0.0, 0.0, 0.0))

        for caj in (c1, c2):
            with self.subTest(cajon=caj.Name):
                self.assertIsNotNone(caj.ParentCOCO, "la colocación debe asociar el cajón al COCO")
                self.assertEqual(caj.ParentCOCO.Name, coco.Name)
                self.assertTrue(_dentro(caj.Shape.BoundBox, coco.Shape.BoundBox),
                                "el cajón debe quedar dentro del volumen del COCO")
        self.assertEqual(sorted(h.Name for h in insertos_propios(coco)),
                         sorted([c1.Name, c2.Name]))

    def test_segundo_coco_distinto_tambien_asocia(self):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        coco_a = self._coco("COCO_A", 955.0)
        coco_b = self._coco("COCO_B", 800.0, x=1500.0)
        caj = self._cajon_sin_seleccion("Cajon_B")
        self._colocar(caj, (1500.0, 0.0, 0.0))

        self.assertEqual(caj.ParentCOCO.Name, coco_b.Name)
        self.assertTrue(_dentro(caj.Shape.BoundBox, coco_b.Shape.BoundBox))
        self.assertEqual(insertos_propios(coco_a), [])
        self.assertEqual([h.Name for h in insertos_propios(coco_b)], [caj.Name])

    def test_colocar_fuera_de_todo_coco_no_asocia_el_cajon(self):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        coco = self._coco("COCO_Fuera", 955.0)
        caj = self._cajon_sin_seleccion("Cajon_Fuera")
        self._colocar(caj, (5000.0, 0.0, 0.0))
        self.assertIsNone(caj.ParentCOCO)
        self.assertEqual(insertos_propios(coco), [])

    def test_salir_de_un_coco_no_desasocia_el_cajon(self):
        # Decisión de ronda 24: un cajón asociado conserva su COCO al colocarse fuera de él.
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        coco = self._coco("COCO_Salida", 955.0)
        caj = self._cajon_sin_seleccion("Cajon_Salida")
        self._colocar(caj, (0.0, 0.0, 0.0))
        self._colocar(caj, (5000.0, 0.0, 0.0))
        self.assertEqual(caj.ParentCOCO.Name, coco.Name)
        self.assertEqual([h.Name for h in insertos_propios(coco)], [caj.Name])

    def test_cajon_que_entra_en_un_coco_toma_su_ancho_de_modulo(self):
        # R23-02: el cajón sin COCO seleccionado toma del COCO que lo contiene el ancho de módulo y el
        # interior (R15-04). El frente ocupa el módulo menos 2 mm por costado (D-20).
        for i, ancho in enumerate((955.0, 975.0, 800.0)):
            with self.subTest(ancho_coco=ancho):
                coco = self._coco(f"COCO_Ancho_{i}", ancho, x=i * 2000.0)
                caj = self._cajon_sin_seleccion(f"Cajon_Ancho_{i}")
                self._colocar(caj, (i * 2000.0, 0.0, 0.0))
                self.assertEqual(caj.ParentCOCO.Name, coco.Name)
                self.assertAlmostEqual(float(caj.AnchoModulo), float(coco.Ancho), places=6)
                self.assertAlmostEqual(float(caj.AnchoLibre),
                                       float(coco.Ancho) - 2.0 * float(coco.Espesor), places=6)
                self.assertAlmostEqual(_largo_frente(caj), float(coco.Ancho) - 4.0, places=6)

    def test_frente_con_dx_0_queda_a_la_holgura_del_coco(self):
        # R23-01: el frente va a 2 mm por costado del borde del COCO. El ancla es el borde del módulo,
        # no el de la forma (que es el frente, la pieza más ancha).
        from freecad.vdo.core.defaults import CAJON_HOLGURA_LAT_FACHADA
        for i, (ancho, x) in enumerate(((955.0, 0.0), (975.0, 2025.0), (800.0, 4000.0))):
            with self.subTest(ancho_coco=ancho, x=x):
                coco = self._coco(f"COCO_Holgura_{i}", ancho, x=x)
                caj = self._cajon_sin_seleccion(f"Cajon_Holgura_{i}")
                self._colocar(caj, (x, 0.0, 0.0))
                frente = max(caj.Shape.Solids, key=lambda s: s.BoundBox.XLength).BoundBox
                self.assertAlmostEqual(frente.XMin, coco.Shape.BoundBox.XMin + CAJON_HOLGURA_LAT_FACHADA,
                                       places=6)
                self.assertAlmostEqual(frente.XMax, coco.Shape.BoundBox.XMin + ancho
                                       - CAJON_HOLGURA_LAT_FACHADA, places=6)

    def test_la_pose_relativa_se_escribe_con_el_coco_ya_asociado(self):
        # Al asociarse, LocalPlacement es la pose respecto al COCO; el mundo se recupera con su Placement.
        coco = self._coco("COCO_Pose", 955.0, x=2025.0)
        caj = self._cajon_sin_seleccion("Cajon_Pose")
        self._colocar(caj, (2025.0, 0.0, 0.0))
        mundo = coco.Placement.multiply(caj.LocalPlacement)
        self.assertAlmostEqual(mundo.Base.x, caj.Placement.Base.x, places=6)
        self.assertAlmostEqual(caj.LocalPlacement.Base.x, caj.Placement.Base.x - coco.Placement.Base.x,
                               places=6)


if __name__ == "__main__":
    unittest.main()
