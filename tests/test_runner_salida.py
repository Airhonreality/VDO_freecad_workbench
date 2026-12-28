"""Pruebas del runner tools/run_tests.py.

- Salida no escribible: código 2 sin excepción (segfault al cerrar, medido).
- Variables obligatorias ausentes: mensaje claro y código 2, sin KeyError.
- Excepción que escapa de la suite: código distinto de 0, también bajo freecadcmd.
- Salida en UTF-8 aunque el entorno sea ASCII.
- Modo puro sobrevive a importar FreeCAD nativo durante discover (NameError de e0edcf6).
"""

from __future__ import annotations

import atexit
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RUNNER = RAIZ / "tools" / "run_tests.py"

# HOME temporal compartido por las pruebas del runner (nunca el perfil real de FreeCAD).
_HOME_TEST = tempfile.mkdtemp(prefix="vdo_runner_home_")
atexit.register(shutil.rmtree, _HOME_TEST, ignore_errors=True)


def _perfil_real():
    """Directorio home real del usuario (no el de HOME): donde FreeCAD tiene su perfil."""
    import pwd
    return pwd.getpwuid(os.getuid()).pw_dir


def _huella_perfil_real():
    """Estado de user.cfg y system.cfg del perfil real: (ruta, sha256, mtime_ns) de los existentes."""
    import hashlib
    filas = []
    for nombre in ("user.cfg", "system.cfg"):
        ruta = os.path.join(_perfil_real(), ".config", "FreeCAD", "v26-3", nombre)
        if os.path.exists(ruta):
            with open(ruta, "rb") as f:
                digest = hashlib.sha256(f.read()).hexdigest()
            filas.append((ruta, digest, os.stat(ruta).st_mtime_ns))
    return filas


def _entorno(**extra):
    """Entorno para el runner: sin VDO_TEST_* heredadas; ``None`` quita una variable.

    HOME apunta a un directorio temporal por defecto: el runner aborta si HOME es el real.
    """
    entorno = {k: v for k, v in os.environ.items() if not k.startswith("VDO_TEST_")}
    entorno["HOME"] = _HOME_TEST
    for k, v in extra.items():
        if v is None:
            entorno.pop(k, None)
        else:
            entorno[k] = v
    return entorno


def _ejecutar_runner(salida: str | None, aislado: bool = True, **extra) -> subprocess.CompletedProcess:
    base = {"VDO_TEST_DIR": "tests", "VDO_TEST_OUT": salida}
    base.update(extra)
    # Python puro, no freecadcmd: la validación ocurre antes de importar FreeCAD.
    # ``-I`` ignora PYTHON* del entorno; los tests de codificación usan aislado=False.
    cmd = ["python3", "-I", str(RUNNER)] if aislado else ["python3", str(RUNNER)]
    return subprocess.run(
        cmd, env=_entorno(**base), capture_output=True, text=True, timeout=120, cwd=str(RAIZ),
    )


class RunnerSalidaTests(unittest.TestCase):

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

    # QA-D21: HOME real no se usa para el runner (FreeCAD escribe su perfil al arrancar y salir)
    def test_home_real_aborta_con_2_antes_de_ejecutar(self):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = os.path.join(tmp, "suite")
            os.mkdir(carpeta)
            with open(os.path.join(carpeta, "test_ok.py"), "w", encoding="utf-8") as f:
                f.write("import unittest\n\n\nclass T(unittest.TestCase):\n"
                        "    def test_ok(self):\n        self.assertTrue(True)\n")
            salida = os.path.join(tmp, "out.txt")
            r = _ejecutar_runner(salida, VDO_TEST_DIR=carpeta, HOME=_perfil_real())
            ejecuto = os.path.exists(salida)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("perfil real", r.stderr)
        self.assertFalse(ejecuto, "no debe ejecutar la suite con HOME real")

    # (a) variables obligatorias
    def test_falta_vdo_test_out_sale_con_2_y_mensaje(self):
        r = _ejecutar_runner(None)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("VDO_TEST_OUT", r.stderr)
        self.assertNotIn("KeyError", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_falta_vdo_test_dir_sale_con_2_y_mensaje(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = _ejecutar_runner(os.path.join(tmp, "out.txt"), VDO_TEST_DIR=None)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("VDO_TEST_DIR", r.stderr)
        self.assertNotIn("KeyError", r.stderr)

    def test_vdo_test_dir_inexistente_sale_con_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = _ejecutar_runner(os.path.join(tmp, "out.txt"), VDO_TEST_DIR="no_existe_xyz")
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("no es un directorio", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    # (d) codificación: salida ASCII no debe romper los mensajes con tildes
    def test_salida_ascii_no_rompe_mensajes_con_tildes(self):
        r = _ejecutar_runner(None, aislado=False, PYTHONIOENCODING="ascii")
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertNotIn("UnicodeEncodeError", r.stderr)
        self.assertIn("obligatoria", r.stderr)


# Driver que fuerza una excepción fuera de main(): el import de tests.soporte.qt falla
# (None en sys.modules), así que la excepción escapa de main() igual que un fallo real.
_DRIVER_EXCEPCION = """\
import runpy, sys
sys.modules["tests.soporte.qt"] = None
runpy.run_path({runner!r}, run_name="__main__")
"""


class RunnerExcepcionTests(unittest.TestCase):

    def _driver(self, tmp: str) -> str:
        ruta = os.path.join(tmp, "driver_excepcion.py")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(_DRIVER_EXCEPCION.format(runner=str(RUNNER)))
        return ruta

    # (b) excepción que escapa: código distinto de 0 (python3)
    def test_excepcion_que_escapa_sale_con_codigo_distinto_de_0(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run(
                ["python3", "-I", self._driver(tmp)],
                env=_entorno(VDO_TEST_DIR="tests", VDO_TEST_OUT=os.path.join(tmp, "out.txt")),
                capture_output=True, text=True, timeout=120, cwd=str(RAIZ),
            )
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("Traceback", r.stderr)

    # (b) mismo caso bajo freecadcmd: freecadcmd no debe devolver 0
    def test_excepcion_bajo_freecadcmd_sale_con_codigo_distinto_de_0(self):
        if shutil.which("freecadcmd") is None:
            self.skipTest("requiere freecadcmd")
        with tempfile.TemporaryDirectory() as tmp:
            # HOME y XDG temporales: freecadcmd escribe ~/.config/FreeCAD al salir.
            aislado = {
                "HOME": os.path.join(tmp, "home"),
                "XDG_CONFIG_HOME": os.path.join(tmp, "xdg", "config"),
                "XDG_DATA_HOME": os.path.join(tmp, "xdg", "data"),
                "XDG_CACHE_HOME": os.path.join(tmp, "xdg", "cache"),
            }
            r = subprocess.run(
                ["freecadcmd", self._driver(tmp)],
                env=_entorno(VDO_TEST_DIR="tests", VDO_TEST_OUT=os.path.join(tmp, "out.txt"), **aislado),
                capture_output=True, text=True, timeout=300, cwd=str(RAIZ),
            )
        self.assertNotEqual(r.returncode, 0, r.stdout[-400:] + r.stderr[-400:])


class RunnerPerfilRealTests(unittest.TestCase):

    # QA-D21: con HOME temporal, FreeCAD usa ese HOME y no toca user.cfg/system.cfg reales.
    def test_freecadcmd_con_home_temporal_no_toca_perfil_real(self):
        if shutil.which("freecadcmd") is None:
            self.skipTest("requiere freecadcmd")
        antes = _huella_perfil_real()
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = os.path.join(tmp, "suite")
            os.mkdir(carpeta)
            with open(os.path.join(carpeta, "test_home.py"), "w", encoding="utf-8") as f:
                f.write("import os\nimport unittest\n\n\nclass T(unittest.TestCase):\n"
                        "    def test_home_fijado(self):\n"
                        "        import FreeCAD\n"
                        "        ruta = FreeCAD.ConfigGet('UserConfigPath')\n"
                        "        raiz = os.environ.get('XDG_CONFIG_HOME') or os.environ['HOME']\n"
                        "        self.assertTrue(ruta.startswith(raiz), ruta)\n")
            driver = os.path.join(tmp, "driver.py")
            with open(driver, "w", encoding="utf-8") as f:
                f.write("import runpy\nrunpy.run_path({!r}, run_name='__main__')\n".format(str(RUNNER)))
            salida = os.path.join(tmp, "out.txt")
            aislado = {
                "HOME": os.path.join(tmp, "home"),
                "XDG_CONFIG_HOME": os.path.join(tmp, "xdg", "config"),
                "XDG_DATA_HOME": os.path.join(tmp, "xdg", "data"),
                "XDG_CACHE_HOME": os.path.join(tmp, "xdg", "cache"),
            }
            r = subprocess.run(
                ["freecadcmd", driver],
                env=_entorno(VDO_TEST_DIR=carpeta, VDO_TEST_OUT=salida, **aislado),
                capture_output=True, text=True, timeout=300, cwd=str(RAIZ),
            )
            with open(salida, encoding="utf-8") as f:
                resultado = f.read()
        despues = _huella_perfil_real()
        self.assertEqual(r.returncode, 0, r.stdout[-400:] + r.stderr[-400:])
        self.assertIn("OK test_home.T.test_home_fijado", resultado)
        self.assertEqual(antes, despues, "el perfil real de FreeCAD cambio durante la prueba")


class RunnerModoPuroTests(unittest.TestCase):

    # (e) regresión de e0edcf6: importar FreeCAD nativo durante discover no debe causar NameError
    def test_modo_puro_sobrevive_a_importar_freecad_nativo(self):
        test_freecad_nativo = """\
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
        sonda = subprocess.run(["python3", "-c", "import freecad"], capture_output=True, text=True)
        if sonda.returncode != 0:
            self.skipTest("requiere FreeCAD instalado para el paquete freecad del sistema")
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = os.path.join(tmp, "suite")
            os.mkdir(carpeta)
            with open(os.path.join(carpeta, "test_freecad_nativo.py"), "w", encoding="utf-8") as f:
                f.write(test_freecad_nativo)
            salida = os.path.join(tmp, "out.txt")
            entorno = _entorno(VDO_TEST_DIR=carpeta, VDO_TEST_OUT=salida)
            r = subprocess.run(["python3", "-I", str(RUNNER)], env=entorno,
                               capture_output=True, text=True, timeout=300, cwd=str(RAIZ))
            self.assertNotIn("NameError", r.stderr)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(salida, encoding="utf-8") as f:
                resultado = f.read()
        self.assertIn("OK test_freecad_nativo.FreeCADNativoTests.test_importar_freecad_nativo_no_rompe_el_runner", resultado)


if __name__ == "__main__":
    unittest.main()
