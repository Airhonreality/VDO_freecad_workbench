"""D-23 (ronda 31): posiciones explícitas de las baldas en una subdivisión de eje Y.

Convención única: cada posición es la distancia, en mm, desde la cara interior inferior del vano
hasta la cara inferior de la balda. La balda ocupa [p, p + espesor].

Dos vanos distintos (2250 y 1500) y dos conjuntos de posiciones distintos: un divisor a 590 mm
desde arriba (se escribe como p = H - 590 - espesor) y baldas a 300 y 1200 mm desde abajo.
Sin posiciones, el reparto es el de hoy (equiespaciado).
"""

from __future__ import annotations

import unittest

from freecad.vdo.core.layout_matriz import Layout
from freecad.vdo.core.layout_modelo import AXIS_Y, LayoutError
from freecad.vdo.core.layout_resolucion import resolve_layout

ESPESOR = 18.0


def _vano_con_posiciones(alto, posiciones):
    """Matriz 1x1 cuyo vano se subdivide en repisas en las posiciones dadas."""
    layout = Layout()
    layout.set_split_posiciones(layout.get_cell(0, 0), posiciones, alto, ESPESOR)
    return layout


def _vano_equiespaciado(alto, n):
    layout = Layout()
    layout.set_split(layout.get_cell(0, 0), AXIS_Y, n)
    return layout


def _resolver(layout, alto):
    return resolve_layout(layout, 564.0, alto, ESPESOR)


def _baldas_z(resuelto):
    """Cara inferior de cada balda (piezas 'nested' de eje Y), ordenadas."""
    return sorted(p.z for p in resuelto.pieces if p.role == "nested" and p.axis == AXIS_Y)


def _tramos(resuelto):
    """Altura de cada tramo entre baldas, de abajo arriba."""
    celdas = resuelto.cells
    if isinstance(celdas, dict):
        celdas = list(celdas.values())
    return [hijo.h for hijo in celdas[0].children]


class ReparteEquiespaciadoTests(unittest.TestCase):
    """Control: sin posiciones, el reparto de hoy no cambia (dos vanos distintos)."""

    def test_tres_partes_iguales_en_vanos_de_1500_y_2250(self):
        for alto in (1500.0, 2250.0):
            with self.subTest(alto=alto):
                resuelto = _resolver(_vano_equiespaciado(alto, 3), alto)
                esperado = (alto - 2 * ESPESOR) / 3
                self.assertEqual(len(_tramos(resuelto)), 3)
                for altura in _tramos(resuelto):
                    self.assertAlmostEqual(altura, esperado, places=6)
                self.assertAlmostEqual(_baldas_z(resuelto)[0], esperado, places=6)

    def test_el_reparto_de_un_vano_no_cambia_el_de_otro(self):
        _vano_con_posiciones(2250.0, [2250.0 - 590.0 - ESPESOR])
        resuelto = _resolver(_vano_equiespaciado(1500.0, 2), 1500.0)
        self.assertAlmostEqual(_baldas_z(resuelto)[0], (1500.0 - ESPESOR) / 2, places=6)


class PosicionesDeBaldasTests(unittest.TestCase):
    def test_divisor_a_590_desde_arriba_en_vano_de_2250(self):
        alto = 2250.0
        p = alto - 590.0 - ESPESOR  # cara inferior de la balda, medida desde abajo
        resuelto = _resolver(_vano_con_posiciones(alto, [p]), alto)
        self.assertEqual(len(_baldas_z(resuelto)), 1)
        self.assertAlmostEqual(_baldas_z(resuelto)[0], p, places=6)
        # El tramo superior mide 590 mm, como se pidió desde arriba.
        self.assertAlmostEqual(_tramos(resuelto)[-1], 590.0, places=6)
        self.assertAlmostEqual(sum(_tramos(resuelto)) + ESPESOR, alto, places=6)

    def test_baldas_a_300_y_1200_desde_abajo_en_vano_de_1500(self):
        alto = 1500.0
        resuelto = _resolver(_vano_con_posiciones(alto, [300.0, 1200.0]), alto)
        baldas = _baldas_z(resuelto)
        self.assertEqual(len(baldas), 2)
        self.assertAlmostEqual(baldas[0], 300.0, places=6)
        self.assertAlmostEqual(baldas[1], 1200.0, places=6)
        self.assertEqual(len(_tramos(resuelto)), 3)
        self.assertAlmostEqual(sum(_tramos(resuelto)) + 2 * ESPESOR, alto, places=6)

    def test_el_orden_de_entrada_no_cambia_el_resultado(self):
        alto = 1500.0
        desordenado = _resolver(_vano_con_posiciones(alto, [1200.0, 300.0]), alto)
        self.assertAlmostEqual(_baldas_z(desordenado)[0], 300.0, places=6)
        self.assertAlmostEqual(_baldas_z(desordenado)[1], 1200.0, places=6)

    def test_set_split_equiespaciado_quita_las_posiciones(self):
        layout = _vano_con_posiciones(1500.0, [300.0, 1200.0])
        layout.set_split(layout.get_cell(0, 0), AXIS_Y, 2)
        self.assertIsNone(layout.get_cell(0, 0).posiciones)
        resuelto = _resolver(layout, 1500.0)
        self.assertAlmostEqual(_baldas_z(resuelto)[0], (1500.0 - ESPESOR) / 2, places=6)


class ValidacionTests(unittest.TestCase):
    def _rechaza(self, alto, posiciones):
        layout = Layout()
        with self.assertRaises(LayoutError):
            layout.set_split_posiciones(layout.get_cell(0, 0), posiciones, alto, ESPESOR)

    def test_rechaza_fuera_del_vano_y_en_los_bordes(self):
        for alto, posiciones in (
            (1500.0, [0.0]),                        # coincide con el borde inferior
            (1500.0, [-5.0]),                       # debajo del vano
            (1500.0, [1500.0 - ESPESOR]),           # la balda toca el borde superior
            (1500.0, [1500.0 - ESPESOR + 10.0]),    # la balda supera el borde superior
            (2250.0, [2250.0]),                     # fuera por arriba
        ):
            with self.subTest(alto=alto, posiciones=posiciones):
                self._rechaza(alto, posiciones)

    def test_rechaza_solapes_duplicados_y_entradas_no_validas(self):
        for alto, posiciones in (
            (1500.0, [300.0, 310.0]),   # se solapan (distancia menor que el espesor)
            (1500.0, [300.0, 300.0]),   # repetida
            (2250.0, [400.0, 400.0 + ESPESOR]),  # juntas: no cabe tramo entre ellas
            (1500.0, []),               # sin baldas
            (1500.0, ["x"]),            # no numérico
            (1500.0, [float("nan")]),   # no finito
        ):
            with self.subTest(alto=alto, posiciones=posiciones):
                self._rechaza(alto, posiciones)

    def test_acepta_conjuntos_validos_en_dos_vanos(self):
        _vano_con_posiciones(1500.0, [300.0, 1200.0])
        _vano_con_posiciones(2250.0, [2250.0 - 590.0 - ESPESOR])


class SerializacionYAvisoTests(unittest.TestCase):
    def test_ida_y_vuelta_conserva_las_posiciones(self):
        layout = _vano_con_posiciones(1500.0, [300.0, 1200.0])
        leido = Layout.loads(layout.dumps())
        self.assertEqual(leido.get_cell(0, 0).posiciones, [300.0, 1200.0])
        resuelto = _resolver(leido, 1500.0)
        self.assertAlmostEqual(_baldas_z(resuelto)[1], 1200.0, places=6)

    def test_archivo_antiguo_sin_clave_lee_equiespaciado(self):
        layout = Layout.loads(_vano_equiespaciado(1500.0, 2).dumps())
        self.assertIsNone(layout.get_cell(0, 0).posiciones)
        self.assertNotIn("posiciones", layout.get_cell(0, 0).to_dict())

    def test_si_cambia_la_altura_avisa_y_reparte_equiespaciado(self):
        # Las posiciones eran válidas para 2250; con 1500 la balda ya no cabe en el vano.
        layout = _vano_con_posiciones(2250.0, [2250.0 - 590.0 - ESPESOR])
        resuelto = _resolver(layout, 1500.0)
        self.assertTrue(any("equiespaciada" in aviso for aviso in resuelto.warnings))
        self.assertAlmostEqual(_baldas_z(resuelto)[0], (1500.0 - ESPESOR) / 2, places=6)


if __name__ == "__main__":
    unittest.main()
