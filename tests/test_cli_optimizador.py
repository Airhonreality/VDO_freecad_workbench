"""Test de humo para tools/vdo_optimizador_cli.py (nivel 1)."""

try:
    from tests.soporte import entorno as _entorno
except ImportError:
    from soporte import entorno as _entorno

import os
import sys
import tempfile
import unittest

# Carga por ruta: el paquete `tools` del repo queda sombreado por ~/.local/share/FreeCAD/Macro/tools
# (FreeCAD añade Macro/ al sys.path al importarse). Importar por nombre fallaba según el orden.
import importlib.util as _ilu
_ruta_cli = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "tools", "vdo_optimizador_cli.py")
_spec = _ilu.spec_from_file_location("vdo_optimizador_cli", _ruta_cli)
_cli = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_cli)
_parse_board = _cli._parse_board

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class TestOptimizadorCLI(unittest.TestCase):
    """Pruebas de humo del CLI del optimizador."""

    def test_parse_board_valido(self):
        """Formato ANCHOxALTO se parsea correctamente."""
        w, h = _parse_board("2440x1830")
        self.assertEqual(w, 2440.0)
        self.assertEqual(h, 1830.0)

    def test_parse_board_con_decimales(self):
        """Soporta decimales."""
        w, h = _parse_board("1200.5x900.25")
        self.assertEqual(w, 1200.5)
        self.assertEqual(h, 900.25)

    def test_parse_board_invalido(self):
        """Formato invalido lanza ArgumentTypeError."""
        from argparse import ArgumentTypeError
        with self.assertRaises(ArgumentTypeError):
            _parse_board("invalido")

if __name__ == "__main__":
    unittest.main()


class TestOptimizadorCLIProceso(unittest.TestCase):
    """El CLI debe funcionar como script de Python plano (defecto QA GUI).

    Antes, al importar freecad.* en Python plano se quitaba `argparse` del espacio de
    nombres de __main__ y main() fallaba con NameError. Este test lo ejecuta en otro proceso.
    """

    def test_cli_genera_plan_desde_lista_de_corte(self):
        import shutil
        import subprocess

        python = shutil.which("python3")
        if python is None:
            self.skipTest("no hay python3 en el PATH")
        csv_ruta = os.path.join(RAIZ, "tests", "fixtures", "lista_corte_coco_4c.csv")
        with tempfile.TemporaryDirectory() as tmp:
            salida = os.path.join(tmp, "plan.svg")
            r = subprocess.run(
                [python, os.path.join(RAIZ, "tools", "vdo_optimizador_cli.py"),
                 "--csv", csv_ruta, "--board", "2440x1830", "--out", salida],
                capture_output=True, text=True, timeout=120, cwd=tmp)
            self.assertEqual(r.returncode, 0, msg=r.stderr[-800:])
            self.assertNotIn("NameError", r.stderr)
            self.assertTrue(os.path.exists(salida), "el CLI debe escribir el SVG del plan")

