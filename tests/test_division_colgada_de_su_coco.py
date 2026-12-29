"""Ronda 10 (tarea 2): el Panel División cuelga del COCO seleccionado, con la regla del cajón.

Antes, CmdPanelDivision no declaraba inserto y crear_pieza ignoraba la clave parent_coco, así
que la división quedaba suelta aunque hubiera un COCO seleccionado. La regla de pertenencia es
la de cad/cascada_borrado (asociar_inserto como único escritor). Sin COCO seleccionado la
división queda en la raíz: no se fuerza padre.

El comando se ejecuta con Activated() real y la selección simulada. Ningún nombre ni medida
está fijado en el código.
"""

from __future__ import annotations

import unittest
from unittest import mock

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad


class _VistaFalsa:
    """Sustituto mínimo del ViewObject: el proxy solo necesita Object y Proxy."""

    def __init__(self, obj):
        self.Object = obj
        self.Proxy = None


def _activar_division(seleccion, ancho=None):
    """Ejecuta CmdPanelDivision.Activated() sin GUI y devuelve la división creada."""
    from freecad.vdo import commands, creacion
    from freecad.vdo.commands import CmdPanelDivision

    real = creacion.crear_modulo_interactivo
    creados = []

    def envoltorio(clave, config=None, **kwargs):
        obj = real(clave, config, **kwargs)
        creados.append(obj)
        return obj

    clase = CmdPanelDivision
    if ancho is not None:
        clase = type("CmdPanelDivisionMedida", (CmdPanelDivision,), {
            "CONFIG": {**CmdPanelDivision.CONFIG, "ancho": ancho}})

    with mock.patch.object(commands, "_gui_activa", return_value=False), \
            mock.patch.object(commands, "_seleccion_gui", return_value=seleccion), \
            mock.patch("freecad.vdo.creacion.crear_modulo_interactivo", envoltorio):
        clase().Activated()
    assert len(creados) == 1, creados
    return creados[0]


@requiere_freecad
class DivisionColgadaDelCocoTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestDivisionColgadaDelCoco")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _coco(self, nombre):
        from freecad.vdo.creacion import crear_modulo_interactivo
        return crear_modulo_interactivo("coco_4c", {"nombre": nombre})

    def _reclamados(self, obj):
        from freecad.vdo.ui.view_providers import ViewProviderCoco
        proxy = ViewProviderCoco(_VistaFalsa(obj))
        return sorted(hijo.Name for hijo in proxy.claimChildren())

    def test_cada_division_cuelga_del_coco_que_estaba_seleccionado(self):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        coco_a = self._coco("COCO_Division_Primero")
        coco_b = self._coco("COCO_Division_Segundo")
        div_a = _activar_division([coco_a], ancho=300.0)
        div_b = _activar_division([coco_b], ancho=450.0)

        self.assertEqual([h.Name for h in insertos_propios(coco_a)], [div_a.Name])
        self.assertEqual([h.Name for h in insertos_propios(coco_b)], [div_b.Name])
        self.assertEqual(self._reclamados(coco_a), [div_a.Name])
        self.assertEqual(self._reclamados(coco_b), [div_b.Name])

    def test_la_relacion_queda_escrita_en_los_dos_lados(self):
        coco = self._coco("COCO_Division_Lados")
        div = _activar_division([coco])
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        self.assertIn(div.Name, {h.Name for h in insertos_propios(coco)})
        self.assertEqual(div.ParentCOCO.Name, coco.Name)

    def test_sin_coco_seleccionado_la_division_queda_en_la_raiz(self):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        coco = self._coco("COCO_Division_Ajeno")
        suelta = _activar_division([])
        self.assertIsNone(suelta.ParentCOCO)
        self.assertEqual(insertos_propios(coco), [])
        self.assertEqual(self._reclamados(coco), [])
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        self.assertNotIn(suelta.Name, {h.Name for h in insertos_propios(coco)})

    def test_seleccion_sin_coco_no_asocia_la_division(self):
        coco = self._coco("COCO_Division_Sin_Seleccion")
        div_previa = _activar_division([coco])
        suelta = _activar_division([div_previa])  # un panel no es contenedor
        self.assertIsNone(suelta.ParentCOCO)

    def test_colgar_la_division_no_cambia_la_geometria_del_coco(self):
        coco = self._coco("COCO_Division_Geometria")
        self.doc.recompute()
        volumen_antes = coco.Shape.Volume
        caja_antes = coco.Shape.BoundBox
        _activar_division([coco])
        self.doc.recompute()
        self.assertAlmostEqual(coco.Shape.Volume, volumen_antes, places=3)
        self.assertAlmostEqual(coco.Shape.BoundBox.XLength, caja_antes.XLength, places=3)
        self.assertAlmostEqual(coco.Shape.BoundBox.YLength, caja_antes.YLength, places=3)
        self.assertAlmostEqual(coco.Shape.BoundBox.ZLength, caja_antes.ZLength, places=3)


if __name__ == "__main__":
    unittest.main()
