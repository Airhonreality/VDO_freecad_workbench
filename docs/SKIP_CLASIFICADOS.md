# Clasificación de SKIP por causa

Estado: F1-2 del plan de corrección (`docs/PLAN_CORRECCION_PUNTUACION.md` §3.7). Medido sobre `ffa41ec`. No se ha cambiado ningún test.

## Totales

| Suite | Ejecutados | Fallos | Errores | SKIP |
|---|---|---|---|---|
| Nivel 1 (pura, sin FreeCAD) | 363 | 0 | 0 | 154 |
| GUI (freecadcmd, baseline F1-1) | 361 | 5 | 0 | 26 |

## SKIP por categoría

| Categoría | Significado | Nivel 1 | GUI |
|---|---|---|---|
| SIN_FREECAD | Requiere FreeCAD real (`requiere_freecad`, `freecadcmd` o módulo que importa FreeCAD) | 128 | 0 |
| SIN_GUI | Requiere FreeCAD con GUI (`requiere_gui`) | 26 | 26 |
| SIN_ADDON | Requiere addon o módulo externo | 0 | 0 |
| POR_DISENO | Marcado skip a propósito | 0 | 0 |
| CODIGO | El skip oculta código que debería probarse o un fallo de entorno del proyecto | 0 | 0 |

Todos los skips se generan por condición de entorno (`tests/soporte/requisitos.py`) o por `SkipTest` explícito en `test_goldens.py`, `test_headless_core.py` y `test_comandos_workbench.py`. No hay skips incondicionales.

## CODIGO

Ninguno. Vigilancia: 18 SKIP de nivel 1 (SIN_FREECAD) prueban la parte de UI y `cad/` de QA-D05 (`test_coco_dimensiones_freecad`: 11; `test_inspector_dimensiones_aviso`: 7). El requisito de FreeCAD es real. La validación pura de QA-D05 sí corre en nivel 1 (`test_validacion_dimensiones.py`). Se cubre en nivel 2.

## Nota de ejecución de nivel 1

El comando documentado `python3 -I tools/run_tests.py` no llega a ejecutar la suite en este equipo. Al descubrir tests, `import freecad` del paquete del sistema carga el FreeCAD real y `tools/run_tests.py` falla con `NameError: unittest`. La medición se hizo con `python3 -S` y un `PYTHONPATH` que expone solo PySide6 y shiboken6. Con `-S` sin ese `PYTHONPATH` aparecen 13 errores de PySide. Esto no cambia el código del runner; queda como hallazgo para el plan.
