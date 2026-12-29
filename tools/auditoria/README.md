# Herramientas de auditoría

Métricas reproducibles para comparar el estado del código antes y después de cada cambio. La fuente única de cifras del plan de minimalismo es `minimalismo.py`.

## Herramientas

- `minimalismo.py <subcomando>`: cifras por capa (`resumen`), tamaño de archivos y funciones (`tamano`), ramas (`ramas`), excepciones (`excepciones`), literales (`literales`), tablas duplicadas (`duplicados`), fachadas (`fachadas`). Ejemplo: `python3 -I tools/auditoria/minimalismo.py resumen`.
- `ciclos.py`: componentes cíclicos y aristas `core->cad`. Esperado: `CICLOS: 0 componentes` y `ARISTAS core->cad: 0`.
- `verificar.py`: reglas R1 a R10 (congelado en reglas; ver DECISIONES D-82). No recibe reglas nuevas.
- `ast_scan.py <carpeta>`: archivos más grandes y funciones de más de 120 líneas.
- `clones.py <carpeta>`: grupos de funciones con cuerpo AST idéntico.
- `golden.py` y `golden_creacion.py`: generan y verifican los goldens (ver abajo).

Ejemplos desde la raíz del repositorio:

    python3 -I tools/auditoria/ast_scan.py freecad
    python3 -I tools/auditoria/clones.py freecad
    python3 -I tools/auditoria/ciclos.py

## Goldens

Un golden es la salida de referencia de `core/` o de un flujo de creación. Vive en `tests/golden/`. Esta sección recoge su procedencia: de qué commit salió cada uno y qué cambió al regenerarlo.

### Comandos

Verificación contra el código actual, sin escribir:

    PYTHONPATH=$PWD python3 tools/auditoria/golden.py --verificar <modulo>
    freecadcmd tools/auditoria/golden_creacion.py

Regeneración (solo con aprobación de la diferencia):

    # golden.py: función regenerar(modulo), llamada desde un script
    HOME=<temporal> GOLDEN_MODO=regenerar freecadcmd tools/auditoria/golden_creacion.py

Regenerar desde el código actual no prueba nada por sí mismo: antes hay que comparar el diff campo a campo.

### Estado de los goldens

| Golden | Entradas | Procedencia |
|---|---|---|
| `facade_contract.json` | 23 | Sin cambio respecto a lo commiteado. |
| `frames.json` | 18 | Corregido: la entrada en error `interpretar_lados` pasa a ser válida. |
| `finish.json` | 6 | Sin cambio. |
| `reengrose.json` | 24 | 18 de origen; +6 por las funciones con dos casos. |
| `cajon_despiece.json` | 3 | Sin cambio. |
| `hardware_hub.json` | 12 | 9 de origen; +3 por las funciones con dos casos. |
| `guardian.json` | 9 | Nuevo, desde `b78de04`. Regenerado tras D-13/D-14: solo cambia `canto_fino` (B5), de `"0.4"` a `"=2 / 5"`. |
| `puerta_despiece.json` | 9 | Cambiado: el anterior tenía 8 de 8 entradas en error. Aprobado (P-05). |
| `coco_spaces.json` | 3 | Cambiado: el anterior tenía 3 de 3 entradas en error (firma incorrecta). Aprobado (P-05). |
| `creacion_modulos.json` | 15 | Sustituido: 5 flujos × 3; el anterior tenía otro esquema y no tenía generador. Aprobado (P-05). |
| `zocalo_core.json` | 3 | Nuevo. |
| `module_props.json` | 3 | Nuevo (`rotacion_z`, serializado como eje y ángulo). |
| `layout.json` | 3 | Nuevo. |
| `spaces.json` | 3 | Nuevo. |
| `optimizer_core.json` | 6 | Nuevo. |
| `module_specs.json` | 7 módulos | Desde `b78de04`, con `ast.literal_eval`. Regenerado tras D-17/D-28. |
| `nesting_presets` | — | Golden nuevo, no de origen (D-99): en `b78de04` el módulo no cargaba. |

Verificación de los goldens de origen contra el código actual: los 12 de dominio sin FreeCAD dan 0 diferencias, `module_props` da 0 con la reubicación de `rotacion_z`, y la creación da 0 diferencias en 15 entradas.

Módulos sin golden propio: `panel_core`, `cajon_core`, `puerta_core` y `coco_core` son flujos de creación, cubiertos por `creacion_modulos.json`.

### Reubicación de `rotacion_z`

En `b78de04` estaba en `core/module_props.py`. Hoy hay dos copias, en `core/helpers.py` y en `cad/propiedades.py`. El golden se verifica contra `helpers`. La decisión de dónde queda la única definición está abierta (DECISIONES P-06).

### Defecto de locale (resuelto)

El guardián escribía los números con `str()`, y con `LC_NUMERIC=es_CO.UTF-8` FreeCAD leía `"0.4"` como `0`. Se corrigió con la escritura `=N/D` (D-11, D-13). El golden `guardian.json` se regeneró tras comprobar que solo cambia la celda de `canto_fino`.

## Limitaciones

- Las cifras de la línea base de métricas de la fase de minimalismo están en `docs/archivo/` del historial de git (tag `docs-antes-limpieza-2026-12-29`), no en la rama de trabajo.
- Los scripts que generaron las primeras mediciones estaban fuera del repositorio y no se conservan aquí. Las cifras vigentes se reproducen con los comandos de arriba.
