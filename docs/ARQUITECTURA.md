# Arquitectura VDO

**Estado:** vigente tras la fase M11 del plan de minimalismo (2026-11-06). Fusiona el plan de minimalismo anterior (reglas MN) y los ADR de la misma fase, que se han retirado; el historial está en el tag `docs-antes-limpieza-2026-12-29`.
**Cifras:** no se escriben a mano. Salen de `tools/auditoria/minimalismo.py` (fuente única). Medición vigente: `python3 -I tools/auditoria/minimalismo.py resumen`.

---

## 1. Capas

| Capa | Ruta | Responsabilidad | Puede importar |
|---|---|---|---|
| `core` | `freecad/vdo/core/` | Datos y cálculo puro. Sin FreeCAD ni Qt. | Nada del paquete de capas (MN-03). |
| `cad` | `freecad/vdo/cad/` | Escritura en el documento FreeCAD: `FeaturePython`, propiedades, geometría. | `core` (MN-03). |
| `ui` | `freecad/vdo/ui/` | Qt y presentación: paneles de tarea, inspector, vistas, estilos (`ui/tema_*.py`). | `core` y `cad` (MN-03; D-31). No escribe en FreeCAD. |
| `datos` | `freecad/vdo/datos/` | Tablas de datos: `formularios.py` (especificación de formularios, MN-08), `valores.py` (valores de dominio, D-16) y JSON (`anclajes.json`, `modulos.json`, `vigilados.json`). | No importa capas. |
| Entrada | `freecad/vdo/commands.py`, `creacion.py`, `qt_compat.py`, `registro.py`; `Init.py` e `InitGui.py` en la raíz del repo | Registro de comandos del workbench y arranque. | Todo (MN-03). |

`app/` ya no existe (MN-01). Su lógica pasó a `core/` (decisión), a `cad/` (escritura) o a `commands.py` (coordinación). Los DTO están en `core/dto.py`.

---

## 2. Reglas de dependencia (MN-02, MN-03)

- **MN-02:** tres capas (`core`, `cad`, `ui`) más la entrada.
- **MN-03:** `core` no importa `cad`, `ui` ni `app`. `cad` importa `core`. `ui` importa `core` y `cad`, y no escribe en FreeCAD. La entrada importa todo.

**Verificación:**

| Comprobación | Dónde | Qué comprueba |
|---|---|---|
| Pruebas de capas | `tests/test_arquitectura.py` (clase `CapasTests`) | Imports permitidos entre capas; `ui` no escribe en FreeCAD ni calcula geometría. |
| Pruebas de capas (segundo conjunto) | `tests/test_capas_arquitectura.py` | `core` no importa interfaz ni Qt; el registro de `ui` no está en `core`. |
| Ciclos entre módulos | `python3 -I tools/auditoria/ciclos.py` | Componentes cíclicos y aristas `core->cad`. Esperado: `CICLOS: 0 componentes` y `ARISTAS core->cad: 0`. |

---

## 3. Reglas MN (plan de minimalismo)

| Regla | Contenido | Estado |
|---|---|---|
| MN-01 | Se elimina `app/`. Cada función pasa a `core/`, `cad/` o `commands.py`. | Cumplida. |
| MN-02 | Tres capas y entrada. | Cumplida. |
| MN-03 | Reglas de dependencia (§2). | Cumplida; ver salvedad de `ui/` en §5. |
| MN-04 | Datos en `freecad/vdo/datos/`: JSON para catálogos y tablas; `.py` solo si el dato necesita referencias a código. | Parcial: `hardware_catalog.json` y `manifest.json` se movieron a `datos/` en D-98 (antes con prefijo `vdo_`). |
| MN-05 | Catálogo de herrajes solo JSON. Sin `_FALLBACK_*`. Si el archivo falta, error claro. Una sola constante de ruta: `CATALOGO_PATH` en `core/hardware_hub.py`. | Cumplida. Pendiente de confirmar el texto exacto del error si falta el JSON. |
| MN-06 | Tabla única de sistemas de apertura en `core/aperturas.py`. Cajón y puerta la consultan; sus motores de cálculo siguen separados. | Cumplida para la tabla. |
| MN-07 | Tabla única de estilos y colores en `ui/tema_*.py`. Ningún literal de color fuera. | Sin resolver: hay colores hex fuera de `ui/tema_*.py` (§5, excepción 5). |
| MN-08 | Formularios desde especificación. Cada panel = tabla de campos + `accept` de pocas líneas. | Migrados: zócalo (D-70), panel (D-71), puerta (D-72), cajón (D-73). Coco solo en campos simples, rotación y pestañas (D-74, D-75). |
| MN-09 | Renombrado `vdo_*` a nombre sin prefijo. | Cumplida para los `.py` (65 archivos, `git mv`, D-77). Mapeo completo en el historial de git (tag `docs-antes-limpieza-2026-12-29`). |
| MN-10 | Reglas de estilo medidas, no impuestas: `ruff` en el alcance del plan; `mypy --strict` solo en `core/` y `cad/`. Límite de 400 líneas por archivo y 60 por función, de P5. | Vigente. |
| MN-11 | Documentación mínima: `ARQUITECTURA.md`, `GLOSARIO.md`, deuda con responsable en `desarrollo/PLAN.md`. ADR solo para MN-01 a MN-06 y MN-09 (absorbidos en §6). | Vigente. |
| MN-12 | Un solo registro de progreso. | Vigente. |
| MN-13 | Los planes anteriores no se ejecutan a la vez. | Vigente. |

---

## 4. Plantilla de archivo (P5)

Plantilla de `core/` y `cad/`:

```
"""Una frase: qué concepto de dominio resuelve este archivo."""
# 1. DATOS     tablas constantes (dict, tuple, o carga de datos/*.json)
# 2. TIPOS     dataclasses inmutables de entrada y salida
# 3. CÁLCULO   funciones puras que devuelven planes; sin efectos
# 4. APLICACIÓN (solo cad/) funciones que escriben un plan en el documento
```

Plantilla de `ui/`: especificación de campos (desde `datos/`), construcción genérica (`ui/form_builder.py`) y `accept` de pocas líneas.

**Aplicación medida (M11):**

| Regla | Resultado | Fuente |
|---|---|---|
| Archivo > 400 líneas | 0 (M10: antes 17) | `minimalismo.py tamano` |
| Función > 60 líneas | 1: `freecad/vdo/cad/coco.py:make_coco` (68 líneas) | `minimalismo.py tamano` |
| Marca de sección DATOS/TIPOS/CÁLCULO en `core/` | 30 de 47 módulos (M11) | `grep` (no hay verificador automático) |
| Marca de sección en `cad/` | 11 de 19 módulos (M11) | `grep` |

Lo no cumplido de la plantilla está en `docs/desarrollo/PLAN.md`.

---

## 5. Excepciones declaradas

Ninguna excepción ha sido aprobada por el humano; las decisiones pendientes están en `docs/desarrollo/DECISIONES.md`.

1. **Tres funciones de `ui/` con 4 o más ramas, sin dividir** (`minimalismo.py ramas`): `ui/inspector_arbol.py` (`_on_tree_item_clicked`, 5 ramas; `_on_selection_changed`, 4) y `ui/view_providers.py` (`abrir_panel_objeto`, 4). Quedan como deuda.
2. **Excepciones tragadas** (`minimalismo.py excepciones`, 5 casos): `ui/coco_unified_task.py` (líneas 312 y 320, registradas en `_fallar_accept`), `core/nesting_presets.py:18`, `ui/inspector_acciones.py:89` y `cad/coco.py:190`.
3. **Ciclos en `ui/`: resueltos.** `tools/auditoria/ciclos.py` da `CICLOS: 0 componentes`.
4. **Cuatro hojas de estilo locales fuera de `ui/tema_*.py`** (D-76): `ESTILO_WIDGET` en `ui/box_hoja_estilos.py`, `_ESTILO_CHASSIS` en `ui/chassis_estilos.py`, la hoja `estilo` en `ui/hardware_manager.py` y en `ui/reengrose_ui_construccion.py`. Se aplican con `aplicar_estilo` (`ui/tema_estilos.py`).
5. **Colores hex fuera de `ui/tema_*.py`** en SVG, HTML y `QColor` de `ui/`: sin resolver (MN-07).

---

## 6. Decisiones estructurales (ADR absorbidos)

Los ADR individuales se han retirado de `docs/`. Su decisión vigente queda aquí.

- **Eliminar `app/` (MN-01, D-22, D-23, D-25).** `app/` era una capa de casos de uso esqueleto y DTO que solo coordinaba llamadas. Los stubs sin lógica se borraron (D-22); los DTO pasaron a `core/dto.py` (D-23). La medición final mide `app` con 0 archivos. Consecuencia: `ui/` llama directamente a `core/` y `cad/`.
- **Tres capas y entrada (MN-02, D-31, D-39, D-40).** `core/` (dominio puro, solo stdlib), `cad/` (adaptador FreeCAD, único con App/Part/FreeCADGui), `ui/` (Qt), entrada (`commands.py`, `creacion.py`, `Init.py`, `InitGui.py`). `core/` puede probarse con `python3 -I` sin FreeCAD. Medidas finales: `core` 47 archivos, `cad` 19, `ui` 79. La meta de reducir `ui/` en líneas no se cumple (13.507 a 14.374 líneas).
- **Reglas de dependencia (MN-03, D-31, D-12, P-08).** Ver §2. Los ciclos `core`-`cad` (P-08) y los de `cad` (D-12) están resueltos.
- **Datos en `datos/` (MN-04, D-16, D-17).** Lo que es información y no comportamiento vive en `datos/`. Cada valor de dominio tiene una constante en `datos/valores.py`. `core/module_specs.py` carga `MODULE_SPECS` desde JSON.
- **Catálogo solo JSON (MN-05, H-21).** Único origen: el JSON del catálogo. Se corrigió que el gestor de herrajes leía una ruta inexistente.
- **Tabla única de aperturas (MN-06).** `core/aperturas.py`. Los motores de cajón y puerta siguen separados por decisión.
- **Renombrado sin prefijo (MN-09, D-77).** Los `.py` de `freecad/vdo/**/vdo_<x>.py` pasaron a `<x>.py`.
- **Aislamiento de la QApplication en pruebas.** `tests/soporte/qt.py::qapplication()` es el único punto que crea la `QApplication`. Los widgets de nivel superior se liberan con `liberar_widgets()` antes de salir (sustituye al `atexit`, que bajo `freecadcmd` no se ejecuta). Todo test nuevo con widgets usa `qapplication()`. Si un archivo sigue fallando al salir, se aislará en subproceso; no se excluirá el test.
- **Ámbito de Ruff y mypy (D-04).** `ruff` sobre el proyecto completo; `mypy` sobre el paquete de `pyproject.toml` (`core`, `app`, `cad`). Mantener la configuración con `app/` evita ocultar errores (decisión humana si se quiere quitarlo).

---

## 7. Mapa de archivos

No se mantiene a mano. Para regenerar la lista: `find freecad/vdo -name '*.py' -not -path '*/__pycache__/*' | sort`. Recuentos por capa: `minimalismo.py resumen`.

---

## 8. Cómo verificar

| Comprobación | Comando | Resultado esperado |
|---|---|---|
| Nivel 1 (sin FreeCAD) | `python3 -I tools/run_tests.py` | `RESUMEN ... fallos=0` |
| Nivel 2 (FreeCAD headless) | `freecadcmd tools/run_tests.py` | Sin SIGSEGV; código 0 solo si no hay fallos (ver `docs/desarrollo/PLAN.md`) |
| Ciclos | `python3 -I tools/auditoria/ciclos.py` | `ARISTAS core->cad: 0` |
| Métricas de la fase | `python3 -I tools/auditoria/minimalismo.py resumen` | Cifras por capa |
| Instalación limpia | `tools/build_zip.py` (salida en `dist/`) | ZIP sin `tools/erp_sync/` |

El nivel 3 (verificación visual en la GUI de FreeCAD) lo hace una persona; no está automatizado. Ver `docs/desarrollo/PRUEBAS_UI.md`.

---

## 9. Decisiones de referencia

El detalle de cada decisión delegada (D-xx, P-xx, H-xx) está en `docs/desarrollo/DECISIONES.md`.
