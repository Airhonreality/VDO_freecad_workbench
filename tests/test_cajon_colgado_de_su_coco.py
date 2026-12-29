"""D-02 (ronda 9): el cajón del comando cuelga del COCO seleccionado al crearlo.

Antes, el comando no recibía la selección y la factoría de cajón solo escribía ParentCOCO.
La pertenencia es ParentCOCO (cad/cascada_borrado.insertos_propios), y en
el camino del comando nadie lo escribía. La prueba de la ronda 8 fijaba Hijos a mano, por eso
pasaba sin reproducir la GUI. Aquí no se fija nada a mano: el COCO entra solo por la selección.

Se usan dos COCO y un cajón por cada uno. Ningún nombre ni medida está fijado en el código.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from tests.soporte.requisitos import requiere_freecad


class _VistaFalsa:
    """Sustituto mínimo del ViewObject: el proxy solo necesita Object y Proxy."""

    def __init__(self, obj):
        self.Object = obj
        self.Proxy = None


@requiere_freecad
class CajonColgadoDelCocoTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestCajonColgadoDelCoco")
        App.setActiveDocument(self.doc.Name)
        self.nombre_doc = self.doc.Name

    def tearDown(self):
        App.closeDocument(self.nombre_doc)

    def _coco(self, nombre):
        from freecad.vdo.creacion import crear_modulo_interactivo
        return crear_modulo_interactivo("coco_4c", {"nombre": nombre})

    def _cajon_con_seleccion(self, seleccion):
        """Crea el cajón como lo hace el comando, con la selección que tenía el usuario."""
        from freecad.vdo.commands import CmdCajonOculta
        from freecad.vdo.creacion import crear_modulo_interactivo
        cfg = CmdCajonOculta()._configuracion_con_contenedor(seleccion)
        return crear_modulo_interactivo("cajon_oculta", cfg)

    def _reclamados(self, obj):
        from freecad.vdo.ui.view_providers import ViewProviderCoco
        proxy = ViewProviderCoco(_VistaFalsa(obj))
        return sorted(hijo.Name for hijo in proxy.claimChildren())

    def test_cada_cajon_cuelga_del_coco_que_estaba_seleccionado(self):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        coco_a = self._coco("COCO_Primero")
        coco_b = self._coco("COCO_Segundo")
        caj_a = self._cajon_con_seleccion([coco_a])
        caj_b = self._cajon_con_seleccion([coco_b])

        self.assertEqual([h.Name for h in insertos_propios(coco_a)], [caj_a.Name])
        self.assertEqual([h.Name for h in insertos_propios(coco_b)], [caj_b.Name])
        self.assertEqual(self._reclamados(coco_a), [caj_a.Name])
        self.assertEqual(self._reclamados(coco_b), [caj_b.Name])

    def test_la_relacion_queda_escrita_en_los_dos_lados(self):
        coco_a = self._coco("COCO_Lados")
        caj = self._cajon_con_seleccion([coco_a])
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        self.assertIn(caj.Name, {h.Name for h in insertos_propios(coco_a)})
        self.assertEqual(caj.ParentCOCO.Name, coco_a.Name)

    def test_sin_coco_seleccionado_el_cajon_queda_suelto(self):
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        coco = self._coco("COCO_Ajeno")
        suelto = self._cajon_con_seleccion([])
        self.assertIsNone(suelto.ParentCOCO)
        self.assertEqual(insertos_propios(coco), [])
        self.assertEqual(self._reclamados(coco), [])

    def test_seleccion_sin_coco_no_asocia_el_cajon(self):
        coco = self._coco("COCO_Sin_Seleccion")
        caj_previo = self._cajon_con_seleccion([coco])
        suelto = self._cajon_con_seleccion([caj_previo])  # un cajón no es contenedor
        self.assertIsNone(suelto.ParentCOCO)

    def test_asociar_dos_veces_no_duplica_el_inserto(self):
        from freecad.vdo.cad.cascada_borrado import asociar_inserto
        from freecad.vdo.cad.cajon import make_cajon
        coco = self._coco("COCO_Dos_Veces")
        caj = make_cajon(self.doc, {"nombre": "Cajon_Repetido"})
        asociar_inserto(coco, caj)
        asociar_inserto(coco, caj)
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        self.assertEqual([h.Name for h in insertos_propios(coco)], [caj.Name])
        self.assertEqual(caj.ParentCOCO.Name, coco.Name)

    def test_la_factoria_asocia_el_cajon_con_parent_coco(self):
        # Camino del modelo (sin comando): la factoría debe escribir la relación completa.
        from freecad.vdo.cad.cajon import make_cajon
        from freecad.vdo.cad.cascada_borrado import insertos_propios
        coco = self._coco("COCO_Factoria")
        caj = make_cajon(self.doc, {"nombre": "Cajon_Factoria", "parent_coco": coco})
        self.assertEqual([h.Name for h in insertos_propios(coco)], [caj.Name])

    def test_coco_de_seleccion_toma_el_primer_coco(self):
        from freecad.vdo.commands import coco_de_seleccion
        coco_a = self._coco("COCO_Sel_A")
        coco_b = self._coco("COCO_Sel_B")
        caj = self._cajon_con_seleccion([coco_a])
        self.assertIs(coco_de_seleccion([caj, coco_b, coco_a]), coco_b)
        self.assertIsNone(coco_de_seleccion([caj]))
        self.assertIsNone(coco_de_seleccion([]))
        self.assertIsNone(coco_de_seleccion(None))


if __name__ == "__main__":
    unittest.main()
