"""R19-02 (D-15, ronda 19): el zócalo nuevo ocupa el fondo del mueble, no Fondo − 70.

Causa: las distancias frontal (50) y trasera (20) por defecto del objeto y de la spec no
coincidían con el defecto del formulario (0). El panel carga los valores del objeto, así que el
retranqueo de 50 y 20 se mostraba y se aceptaba sin que el usuario lo eligiera.

Los tres caminos de creación que fijan esos defectos deben dar la misma profundidad:
- el comando de la GUI (CmdZocalo.CONFIG, con crear_modulo_interactivo). datos/modulos.json
  conserva el origen (golden D-17) y no se toca aquí;
- la factoría sin configuración (make_zocalo);
- el DTO por defecto (crear_zocalo).

Se comprueba con dos medidas. Ningún número del caso está en la lógica de producción.
"""

from __future__ import annotations

import unittest

import FreeCAD as App

from freecad.vdo.cad.zocalo import make_zocalo
from freecad.vdo.commands import CmdZocalo
from freecad.vdo.core.dto import ZocaloDTO
from freecad.vdo.creacion import crear_modulo_interactivo, crear_zocalo
from freecad.vdo.datos.formularios import ZOCALO_GRUPOS
from freecad.vdo.datos.valores import MELAMINA_ESTANDAR
from tests.soporte.requisitos import requiere_freecad

MEDIDAS = (
    {"ancho": 6000.0, "fondo": 580.0, "alto": 100.0},
    {"ancho": 4200.0, "fondo": 450.0, "alto": 120.0},
)


def _defecto_del_formulario(clave):
    """valor_defecto del campo `clave` en el formulario del zócalo (fuente declarada al usuario)."""
    for _titulo, filas in ZOCALO_GRUPOS:
        for fila in filas:
            if fila.get("clave") == clave:
                return float(fila["valor_defecto"])
    raise AssertionError(f"campo {clave!r} no existe en ZOCALO_GRUPOS")


@requiere_freecad
class ProfundidadPorDefectoTests(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("TestZocaloProfundidad")
        App.setActiveDocument(self.doc.Name)

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def _caja(self, obj):
        self.doc.recompute()
        bb = obj.Shape.BoundBox
        return bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax

    def _comprobar(self, obj, medida):
        xmin, xmax, ymin, ymax, zmin, zmax = self._caja(obj)
        self.assertAlmostEqual(xmax - xmin, medida["ancho"], places=6)
        self.assertAlmostEqual(ymax - ymin, medida["fondo"], places=6,
                               msg="la profundidad debe ser el fondo, no fondo menos retranqueo")
        self.assertAlmostEqual(zmax - zmin, medida["alto"], places=6)
        self.assertAlmostEqual(ymin, 0.0, places=6)

    def test_comando_de_la_gui_da_profundidad_igual_al_fondo(self):
        for medida in MEDIDAS:
            with self.subTest(**medida):
                obj = crear_modulo_interactivo("zocalo", {
                    **CmdZocalo.CONFIG,
                    "nombre": f"Zoc_gui_{medida['ancho']:.0f}",
                    "ancho": medida["ancho"], "fondo": medida["fondo"],
                    "alto_zocalo": medida["alto"]})
                self._comprobar(obj, medida)

    def test_comando_de_la_gui_usa_el_defecto_del_formulario(self):
        self.assertAlmostEqual(float(CmdZocalo.CONFIG["distancia_frente"]),
                               _defecto_del_formulario("frente"), places=6)
        self.assertAlmostEqual(float(CmdZocalo.CONFIG["distancia_trasera"]),
                               _defecto_del_formulario("trasera"), places=6)

    def test_factoria_sin_distancias_da_profundidad_igual_al_fondo(self):
        for medida in MEDIDAS:
            with self.subTest(**medida):
                obj = make_zocalo(self.doc, {
                    "nombre": f"Zoc_fact_{medida['ancho']:.0f}",
                    "ancho": medida["ancho"], "fondo": medida["fondo"],
                    "alto_zocalo": medida["alto"]})
                self._comprobar(obj, medida)

    def test_dto_por_defecto_da_profundidad_igual_al_fondo(self):
        for medida in MEDIDAS:
            with self.subTest(**medida):
                dto = ZocaloDTO(nombre=f"Zoc_dto_{medida['ancho']:.0f}",
                                ancho=medida["ancho"], fondo=medida["fondo"],
                                alto_zocalo=medida["alto"],
                                material_ref=MELAMINA_ESTANDAR)
                obj = crear_zocalo(self.doc, dto)
                obj = self.doc.getObject(obj.nombre)
                self._comprobar(obj, medida)

    def test_defecto_del_objeto_es_el_del_formulario(self):
        # Un solo defecto por campo: el del formulario, que es el que declara al usuario.
        obj = make_zocalo(self.doc, {"nombre": "Zoc_defectos"})
        self.assertAlmostEqual(float(obj.DistanciaFrente),
                               _defecto_del_formulario("frente"), places=6)
        self.assertAlmostEqual(float(obj.DistanciaTrasera),
                               _defecto_del_formulario("trasera"), places=6)


if __name__ == "__main__":
    unittest.main()
