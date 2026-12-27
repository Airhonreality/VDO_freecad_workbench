# Arquitectura VDO

**Estado:** documento vigente tras la fase M11 del plan de minimalismo (2026-11-06).
**Fuente de reglas:** `docs/PLAN_MINIMALISMO_VDO.md` §2 (MN-01 a MN-13) y §3 (plantilla de archivo).
**Cifras:** no se escriben a mano. Salen de `tools/auditoria/minimalismo.py` (fuente única), medidas el 2026-12-27 en `docs/metricas/minimalismo_2026-12-27_b4e9d4e.txt`. Las de M10 quedan en `docs/metricas/minimalismo_final.json` y `docs/PROGRESO_MINIMALISMO.md`.
**Versión anterior:** `docs/archivo/ARQUITECTURA_anterior.md` (describía `app/` y puertos que ya no existen).

---

## 1. Capas

| Capa | Ruta | Archivos (`minimalismo.py resumen`) | Líneas | Responsabilidad | Puede importar |
|---|---|---:|---:|---|---|
| `core` | `freecad/vdo/core/` | ver métricas | ver métricas | Datos y cálculo puro. Sin FreeCAD ni Qt (P4). | Nada del paquete de capas (MN-03). |
| `cad` | `freecad/vdo/cad/` | ver métricas | ver métricas | Escritura en el documento FreeCAD: `FeaturePython`, propiedades, geometría. | `core` (MN-03). |
| `ui` | `freecad/vdo/ui/` | ver métricas | ver métricas | Qt y presentación: paneles de tarea, inspector, vistas, estilos (`ui/tema_*.py`). | `core` y `cad` (MN-03; decisión D-31). No escribe en FreeCAD. |
| `datos` | `freecad/vdo/datos/` | 2 `.py` + 5 JSON | (no medido) | Tablas de datos: `formularios.py` (especificación de formularios, MN-08), `valores.py` (valores de dominio, D-16). | No importa capas. |
| Entrada | `freecad/vdo/commands.py`, `creacion.py`, `qt_compat.py`, `registro.py`; `Init.py` e `InitGui.py` en la raíz del repo | 4 `.py` en el paquete | (no medido) | Registro de comandos del workbench y arranque. | Todo (MN-03). |

Las cifras de archivos y líneas de la tabla no se mantienen aquí: salen de `minimalismo.py resumen` (ver `docs/metricas/minimalismo_2026-12-27_b4e9d4e.txt`). `app/` ya no existe (MN-01): `app` aparece en la medición con 0 archivos.

Cambio de estructura respecto a la base: `app/` (518 líneas de casos de uso y DTO) se eliminó. Su lógica pasó a `core/` (decisión) o a `cad/` (escritura). Ver `docs/adr/ADR-MN01-eliminar-app.md`.

---

## 2. Reglas de dependencia (MN-02, MN-03)

- **MN-02:** tres capas (`core`, `cad`, `ui`) más la entrada (`commands.py`, `Init.py`, `InitGui.py`).
- **MN-03:** `core` no importa `cad`, `ui` ni `app`. `cad` importa `core`. `ui` importa `core` y `cad`. La entrada importa todo.

**Verificación:**

| Comprobación | Dónde | Qué comprueba |
|---|---|---|
| Pruebas de capas | `tests/test_arquitectura.py` (clase `CapasTests`) | `ui` no calcula geometría (regla de QA-D11, plan 3.2); `ui` no importa `core`/`cad`/`app` de la API prohibida (D-31); `ui` no escribe en FreeCAD; `core` no importa `app`, `ui` ni `cad`; `app` no importa `ui`; `cad` no importa `ui` ni `app`. |
| Pruebas de capas (segundo conjunto) | `tests/test_capas_arquitectura.py` | `core` no importa interfaz ni Qt; el registro de `ui` no está en `core`. |
| Ciclos entre módulos | `python3 -I tools/auditoria/ciclos.py` | Componentes cíclicos y aristas `core->cad`. Salida medida el 2026-12-27: `CICLOS: 0 componentes` y `ARISTAS core->cad: 0` (ver §4.3). |

Nota: la lista de la primera fila es la que describe `tests/test_arquitectura.py`. No se ha revisado línea a línea el contenido de cada prueba en esta fase.

---

## 3. Plantilla de archivo (P5) y cómo se aplicó

Plantilla de `core/` y `cad/` (plan §3):

```
"""Una frase: qué concepto de dominio resuelve este archivo."""
# 1. DATOS     tablas constantes (dict, tuple, o carga de datos/*.json)
# 2. TIPOS     dataclasses inmutables de entrada y salida (plan)
# 3. CÁLCULO   funciones puras que devuelven planes; sin efectos
# 4. APLICACIÓN (solo cad/) funciones que escriben un plan en el documento
```

Plantilla de `ui/`: especificación de campos (desde `datos/`), construcción genérica (`ui/form_builder.py`) y `accept` de pocas líneas.

**Aplicación medida:**

| Regla | Resultado | Fuente |
|---|---|---|
| Archivo > 400 líneas | 0 (M10: antes 17) | `minimalismo.py tamano` (2026-12-27: 0) |
| Función > 60 líneas | 1 el 2026-12-27: `freecad/vdo/cad/coco.py:make_coco` (68 líneas). M10 registró 0 | `minimalismo.py tamano` |
| Módulo > 600 líneas | 0 (M10) | `find` + `wc -l`; no reproducido con `minimalismo.py` |
| Marca de sección DATOS/TIPOS/CÁLCULO en `core/` | 30 de 47 módulos (M11, 2026-11-06) | `grep` (M11); no reproducido el 2026-12-27 y no hay verificador automático de la estructura por secciones |
| Marca de sección en `cad/` | 11 de 19 módulos (M11) | `grep` (M11), misma salvedad |
| Formularios desde especificación (MN-08) | Migrados completos: zócalo (D-70), panel (D-71), puerta (D-72) y cajón (D-73). Coco solo en campos simples, rotación y pestañas (D-74, D-75); el resto del panel de coco sigue a mano. `ui/form_builder.py` se importa en 9 archivos de `ui/` (`grep -rln` de `import form_builder` o `from ... form_builder`, 2026-12-27; 11 mencionan la cadena `form_builder`, sin contar el propio fichero) | `docs/DECISIONES_DELEGADAS.md` |

Lo no cumplido de la plantilla está en `docs/DEUDA_TECNICA.md`.

---

## 4. Excepciones declaradas

Estas excepciones están documentadas. Ninguna se ha dado por aprobada por el humano; ver `docs/PENDIENTES_HUMANO.md`.

1. **Tres funciones de `ui/` con 4 o más ramas, sin dividir** (medido por `minimalismo.py ramas`, M10):
   - `ui/inspector_arbol.py`: `_on_tree_item_clicked` (5 ramas) y `_on_selection_changed` (4).
   - `ui/view_providers.py`: `abrir_panel_objeto` (4).
   - No están ligadas a D-21 (que trata `generar_tiras_perimetrales` en `core`, y su gate de "ramas baja en 1" no se cumplió; ver DECISIONES_DELEGADAS). D-40 trata la división de `ui/coco_*` y no incluye estas tres. Quedan como deuda; no hay decisión registrada que las excluya.
2. **Excepciones tragadas** (`minimalismo.py excepciones`, 2026-12-27: 5 casos). Entre ellos, `ui/coco_unified_task.py` en las líneas 312 y 320, que registra el error en `_fallar_accept` (definido en la línea 355) con `App.Console.PrintError`; `core/nesting_presets.py:18`; `ui/inspector_acciones.py:89`; y `cad/coco.py:190`. La versión de M11 citaba una sola excepción y la decisión D-79; no se ha verificado si D-79 cubre las cinco.
3. **Ciclos en `ui/` (resuelto).** La versión de M11 listaba U-01, U-02 y U-03 como pendientes. El 2026-12-27 `tools/auditoria/ciclos.py` da `CICLOS: 0 componentes`, y `docs/DEUDA_TECNICA.md` los marca RESUELTOS (`c9f8075`, `8909e31`, `1e488df`). Ya no son excepción.
4. **Cuatro hojas de estilo locales fuera de `ui/tema_*.py`** (D-76): `ESTILO_WIDGET` en `ui/box_hoja_estilos.py`, `_ESTILO_CHASSIS` en `ui/chassis_estilos.py`, la hoja `estilo` en `ui/hardware_manager.py` y en `ui/reengrose_ui_construccion.py`. Son hojas de ventana completa. `ui/tema.py` se partió por concepto (D-106, en `ui/tema_*.py`); estas hojas no se han movido a esos módulos. Se aplican con `aplicar_estilo` (`ui/tema_estilos.py`).
5. **Colores hex fuera de `ui/tema_*.py`** en SVG, HTML y `QColor` de `ui/`: fuera del alcance de D-76 y sin resolver (MN-07). Ver `docs/DEUDA_TECNICA.md`.

---

## 5. Mapa de archivos

No se mantiene a mano. Para regenerar la lista: `find freecad/vdo -name '*.py' -not -path '*/__pycache__/*' | sort`. Recuentos por capa: `minimalismo.py resumen` (ver `docs/metricas/minimalismo_2026-12-27_b4e9d4e.txt`).

La lista de M11 se retiró el 2026-12-27: citaba `ui/tema.py`, `ui/coco_unified_tabla.py` y `ui/coco_unified_espacios.py`, que no existen, y no incluía 13 archivos existentes (`core/simbolos.py`, `core/validacion_dimensiones.py`, cuatro en `cad/`, `registro.py` en la raíz del paquete y seis en `ui/`).

---

## 6. Cómo verificar

| Comprobación | Comando | Resultado esperado |
|---|---|---|
| Nivel 1 (sin FreeCAD) | `python3 -I tools/run_tests.py` | `RESUMEN ... fallos=0` |
| Nivel 2 (FreeCAD headless) | `freecadcmd tools/run_tests.py` | Ver `docs/PROGRESO_MINIMALISMO.md` (M10) |
| Ciclos | `python3 -I tools/auditoria/ciclos.py` | `ARISTAS core->cad: 0` |
| Métricas de la fase | `python3 -I tools/auditoria/minimalismo.py resumen` (y los demás subcomandos) | Ver `docs/metricas/minimalismo_2026-12-27_b4e9d4e.txt` |
| Instalación limpia | `tools/build_zip.py` (salida en `dist/`) | Ver `docs/PENDIENTES_HUMANO.md` (build) |

El nivel 3 (verificación visual en la GUI de FreeCAD) lo hace una persona; no está automatizado.

---

## 7. Decisiones de referencia

Las decisiones estructurales están en `docs/adr/` (un ADR por decisión MN-01 a MN-06 y MN-09; índice en `docs/adr/README.md`). El detalle de cada decisión delegada (D-xx) está en `docs/DECISIONES_DELEGADAS.md`.
