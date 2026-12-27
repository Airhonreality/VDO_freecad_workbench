"""El runner rechaza una salida no escribible con código 2 y sin excepción (segfault al cerrar).

Causa medida: con VDO_TEST_OUT apuntando a un directorio, la escritura del resumen fallaba
al final con una excepción que salía de main() sin liberar los widgets Qt. freecadcmd
terminaba con abort (134) o SIGSEGV (139). Ahora se valida antes de ejecutar la suite.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RUNNER = RAIZ / "tools" / "run_tests.py"


def _ejecutar_runner(salida: str) -> subprocess.CompletedProcess:
    entorno = dict(os.environ, VDO_TEST_DIR="tests", VDO_TEST_OUT=salida)
    # Python puro, no freecadcmd: la validación ocurre antes de importar FreeCAD.
    return subprocess.run(
        ["python3", "-I", str(RUNNER)],
        env=entorno, capture_output=True, text=True, timeout=120, cwd=str(RAIZ),
    )


_TEST_FREECAD_NATIVO = """\
import unittest

# Al importar el módulo (durante discover) se carga FreeCAD.so del sistema: es el disparador.
try:
    import freecad  # noqa: F401
except ImportError:
    pass


class FreeCADNativoTests(unittest.TestCase):

    def test_importar_freecad_nativo_no_rompe_el_runner(self):
        self.assertTrue(True)
"""


class RunnerSalidaTests(unittest.TestCase):

    def test_modo_puro_sobrevive_a_importar_freecad_nativo(self):
        """Regresión: importar FreeCAD.so desde Python puro vacía el espacio de nombres de
        ``__main__``. El runner usaba globales (``unittest``) después de descubrir los tests
        y fallaba con NameError."""
        sonda = subprocess.run(["python3", "-c", "import freecad"], capture_output=True, text=True)
        if sonda.returncode != 0:
            self.skipTest("requiere FreeCAD instalado para el paquete freecad del sistema")
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = os.path.join(tmp, "suite")
            os.mkdir(carpeta)
            with open(os.path.join(carpeta, "test_freecad_nativo.py"), "w", encoding="utf-8") as f:
                f.write(_TEST_FREECAD_NATIVO)
            salida = os.path.join(tmp, "out.txt")
            entorno = dict(os.environ, VDO_TEST_DIR=carpeta, VDO_TEST_OUT=salida)
            r = subprocess.run(["python3", "-I", str(RUNNER)], env=entorno,
                               capture_output=True, text=True, timeout=300, cwd=str(RAIZ))
            self.assertNotIn("NameError", r.stderr)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(salida, encoding="utf-8") as f:
                resultado = f.read()
        self.assertIn("OK test_freecad_nativo.FreeCADNativoTests.test_importar_freecad_nativo_no_rompe_el_runner",
                      resultado)

    def test_directorio_como_salida_sale_con_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = _ejecutar_runner(tmp)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("es un directorio", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_padre_inexistente_sale_con_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            salida = os.path.join(tmp, "no_existe", "out.txt")
            r = _ejecutar_runner(salida)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("el directorio padre no existe", r.stderr)
        self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
