"""Ronda 33 (D-37, D-24, D-34): puerta de vidrio con marco y balda dentro de un COCO.

La puerta se crea con CmdPuerta.Activated() sin COCO seleccionado y se coloca con ΔX 0. La
pertenencia la decide la colocación (D-34): ParentCOCO debe ser el COCO que la contiene.
Dos configuraciones: 450 x 590 en COCO 955 x 780, y 600 x 800 en COCO 955 x 900.
"""

from __future__ import annotations

import unittest
from unittest import mock

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad

TOL = 1e-4


def _activar_puerta_sin_seleccion():
    """Ejecuta CmdPuerta.Activated() sin selección y devuelve la puerta creada."""
    from freecad.vdo import commands, creacion
    from freecad.vdo.commands import CmdPuerta

    real = creacion.crear_modulo_interactivo
    creados = []

    def envoltorio(clave, config=None, **kwargs):
        obj = real(clave, config, **kwargs)
        creados.append(obj)
        return obj

    with mock.patch.object(commands, "_gui_activa", return_value=False), \
            mock.patch.object(commands, "_seleccion_gui", return_value=[]), \
            mock.patch("freecad.vdo.creacion.crear_modulo_interactivo", envoltorio):
        CmdPuerta().Activated()
    assert len(creados) == 1, creados
    return creados[0]


def _dentro(interno, externo, tol=TOL):
    return (interno.XMin >= externo.XMin - tol and interno.XMax <= externo.XMax + tol
            and interno.YMin >= externo.YMin - tol and interno.YMax <= externo.YMax + tol
            and interno.ZMin >= externo.ZMin - tol and interno.ZMax <= externo.ZMax + tol)


@requiere_freecad
class PuertaVidrioEnCocoTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestPuertaVidrioEnCoco")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _coco(self, nombre, ancho, alto):
        from freecad.vdo.creacion import crear_modulo_interactivo
        coco = crear_modulo_interactivo("coco_4c", {"nombre": nombre, "ancho": ancho,
                                                    "alto": alto, "fondo_modulo": 580.0})
        self.doc.recompute()
        return coco

    def _vidrio_con_marco_y_balda(self, W, H):
        """Puerta sin COCO seleccionado, colocada con ΔX 0 en el origen del COCO."""
        from freecad.vdo.cad.colocacion import aplicar_colocacion, preparar_colocacion
        puerta = _activar_puerta_sin_seleccion()
        puerta.TipoMontaje = "Embebida"
        puerta.Ancho = W
        puerta.Alto = H
        puerta.AnchoMarco = 40.0
        puerta.PosicionesBaldas = "300"
        puerta.EspesorBalda = 18.0
        puerta.Relleno = "Vidrio"
        self.doc.recompute()
        aplicar_colocacion(puerta, App.Vector(0.0, 0.0, 0.0), preparar_colocacion(puerta))
        self.doc.recompute()
        return puerta

    def _comprobar(self, W, H, alto_coco):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        coco = self._coco("COCO_Vidrio", 955.0, alto_coco)
        puerta = self._vidrio_con_marco_y_balda(W, H)

        self.assertIsNotNone(puerta.ParentCOCO, "la colocación asocia la puerta al COCO")
        self.assertEqual(puerta.ParentCOCO.Name, coco.Name)
        self.assertEqual([h.Name for h in insertos_propios(coco)], [puerta.Name])

        self.assertTrue(_dentro(puerta.Shape.BoundBox, coco.Shape.BoundBox),
                        "la puerta debe quedar dentro del volumen del COCO")

        # Balda en 300 medida desde la cara inferior de la puerta (Embebida: sin fachada).
        baldas = [s for s in puerta.Shape.Solids
                  if abs(s.BoundBox.ZLength - 18.0) < TOL
                  and abs(s.BoundBox.XLength - (W - 80.0)) < TOL]
        self.assertEqual(len(baldas), 1, "una balda de ancho W - 2M")
        self.assertAlmostEqual(baldas[0].BoundBox.ZMin - puerta.Shape.BoundBox.ZMin, 300.0,
                               delta=TOL)
        self.assertAlmostEqual(baldas[0].BoundBox.ZMin - coco.Shape.BoundBox.ZMin, 300.0,
                               delta=TOL)

    def test_puerta_de_vidrio_450_x_590_en_coco_955_x_780(self):
        self._comprobar(450.0, 590.0, alto_coco=780.0)

    def test_puerta_de_vidrio_600_x_800_en_coco_955_x_900(self):
        self._comprobar(600.0, 800.0, alto_coco=900.0)


if __name__ == "__main__":
    unittest.main()
