"""D-07 (ronda 11): un inserto colgado de un COCO conserva su posición relativa al COCO.

Antes, `LocalPlacement` quedaba en identidad: la colocación escribía solo `Placement` (mundo) y
la propagación del COCO (`propagar_placement`) devolvía el inserto al origen del COCO al
recalcularlo. Ahora la pose relativa se guarda al terminar la colocación.

El flujo se recorre igual que en la GUI: comando (selección -> COCO), factoría, panel aceptado y
colocación con destino. No se fija `LocalPlacement` a mano. Se usan dos COCO en posiciones
distintas y dos destinos por inserto, ninguno en el origen. Ningún número ni nombre de la
referencia aparece en la lógica.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad

_DOC = "TestInsertoPosicionRelativa"

# La puerta tiene su propia prueba (tests/test_puerta_posicion_relativa.py). Ver DIAGNOSTICO.md,
# Ronda 11 y Ronda 12, D-07.
TIPOS = ("cajon",)


def _vec(x, y, z=0.0):
    return App.Vector(x, y, z)


def _pose(x, y, z=0.0):
    return App.Placement(_vec(x, y, z), App.Rotation())


def _relativa(coco, inserto):
    """Pose del inserto respecto al COCO, calculada desde los Placement del modelo."""
    return coco.Placement.inverse().multiply(inserto.Placement)


@requiere_freecad
class InsertoPosicionRelativaTests(unittest.TestCase):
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

    def _insertar_colocado(self, tipo, coco, destino):
        """Crea el inserto como en la GUI: el comando toma el COCO de la selección y la
        colocación lo deja en `destino` (mundo), luego confirma."""
        from freecad.vdo.commands import CmdCajonOculta, CmdPuerta
        from freecad.vdo.creacion import crear_modulo_interactivo

        comando = CmdCajonOculta() if tipo == "cajon" else CmdPuerta()
        cfg = comando._configuracion_con_contenedor([coco])
        clave = comando.MODULE_KEY

        def abrir_panel(spec, obj, on_accept, on_cancel):
            on_accept()

        def colocar(obj, on_done, on_cancel):
            from freecad.vdo.cad.colocacion import escribir_pose
            escribir_pose(obj, _pose(*destino))
            on_done()

        return crear_modulo_interactivo(
            clave, cfg, abrir_panel=abrir_panel, colocar=colocar)

    def _caso(self, tipo, origen, destino, nombre):
        coco = self._coco_en(f"COCO_{nombre}", origen)
        inserto = self._insertar_colocado(tipo, coco, destino)
        self.doc.recompute()
        return coco, inserto

    def test_al_colocar_queda_en_el_destino_del_mundo(self):
        for tipo in TIPOS:
            for destino in ((5000.0, 0.0, 0.0), (1200.0, 300.0, 0.0)):
                with self.subTest(tipo=tipo, destino=destino):
                    coco, inserto = self._caso(tipo, (1000.0, 0.0, 0.0), destino,
                                               f"{tipo}_{destino[0]:.0f}")
                    self.assertAlmostEqual(inserto.Placement.Base.x, destino[0], places=6)
                    self.assertAlmostEqual(inserto.Placement.Base.y, destino[1], places=6)

    def test_la_pose_relativa_queda_guardada_en_local_placement(self):
        origen = (1000.0, 250.0, 0.0)
        for tipo in TIPOS:
            for destino in ((5000.0, 250.0, 0.0), (1200.0, 400.0, 0.0)):
                with self.subTest(tipo=tipo, destino=destino):
                    coco, inserto = self._caso(tipo, origen, destino,
                                               f"lp_{tipo}_{destino[0]:.0f}")
                    esperada = _relativa(coco, inserto)
                    self.assertAlmostEqual(inserto.LocalPlacement.Base.x, esperada.Base.x,
                                           places=6)
                    self.assertAlmostEqual(inserto.LocalPlacement.Base.y, esperada.Base.y,
                                           places=6)
                    self.assertAlmostEqual(inserto.LocalPlacement.Base.x,
                                           destino[0] - origen[0], places=6)

    def test_recalcular_el_coco_no_mueve_el_inserto(self):
        for tipo in TIPOS:
            for destino in ((5000.0, 0.0, 0.0), (1200.0, 300.0, 0.0)):
                with self.subTest(tipo=tipo, destino=destino):
                    coco, inserto = self._caso(tipo, (1000.0, 0.0, 0.0), destino,
                                               f"rec_{tipo}_{destino[0]:.0f}")
                    antes = inserto.Placement.Base
                    coco.touch()
                    self.doc.recompute()
                    self.assertAlmostEqual(inserto.Placement.Base.x, antes.x, places=6)
                    self.assertAlmostEqual(inserto.Placement.Base.y, antes.y, places=6)

    def test_mover_el_coco_conserva_la_posicion_relativa(self):
        for tipo in TIPOS:
            for nuevo_origen in ((2000.0, 0.0, 0.0), (-400.0, 900.0, 0.0)):
                with self.subTest(tipo=tipo, nuevo_origen=nuevo_origen):
                    coco, inserto = self._caso(tipo, (1000.0, 0.0, 0.0), (5000.0, 0.0, 0.0),
                                               f"mov_{tipo}_{nuevo_origen[0]:.0f}")
                    relativa_antes = _relativa(coco, inserto)
                    coco.Placement = _pose(*nuevo_origen)
                    self.doc.recompute()
                    relativa_despues = _relativa(coco, inserto)
                    self.assertAlmostEqual(relativa_despues.Base.x, relativa_antes.Base.x,
                                           places=6)
                    self.assertAlmostEqual(relativa_despues.Base.y, relativa_antes.Base.y,
                                           places=6)
                    self.assertAlmostEqual(relativa_despues.Base.x, 5000.0 - 1000.0, places=6)

    def test_dos_cocos_no_se_mueven_entre_si_sus_insertos(self):
        coco_a, caj_a = self._caso("cajon", (1000.0, 0.0, 0.0), (5000.0, 0.0, 0.0), "dos_a")
        coco_b, caj_b = self._caso("cajon", (-300.0, 2000.0, 0.0), (1200.0, 2000.0, 0.0),
                                   "dos_b")
        coco_a.Placement = _pose(3000.0, 0.0, 0.0)
        self.doc.recompute()
        self.assertAlmostEqual(caj_a.Placement.Base.x, 3000.0 + (5000.0 - 1000.0), places=6)
        self.assertAlmostEqual(caj_b.Placement.Base.x, 1200.0, places=6)
        self.assertAlmostEqual(caj_b.Placement.Base.y, 2000.0, places=6)


if __name__ == "__main__":
    unittest.main()
