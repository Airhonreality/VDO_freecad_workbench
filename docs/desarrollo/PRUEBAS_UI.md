# Pruebas de interfaz VDO

Fusiona `NO_PROBADO_FASE3.md`, `REVISION_VISUAL.md`, `REVISION_VISUAL_PREPARADA.md` y `QA_UMBRALES.md`. Solo contiene lo vigente: el historial de rondas está en git (tag `docs-antes-limpieza-2026-12-29`).

---

## 1. Niveles de verificación

| Nivel | Qué es | Comando |
|---|---|---|
| 1 | Pruebas sin FreeCAD | `python3 -I tools/run_tests.py` |
| 2 | Pruebas con FreeCAD headless | `freecadcmd tools/run_tests.py` |
| 3 | Verificación visual en la GUI, hecha por una persona | Ver §4 |

"Verificado" en pruebas automáticas significa nivel 1 o 2 en verde. Un caso con `expectedFailure` no cuenta como OK: es un defecto conocido.

---

## 2. Matriz de casos sin prueba automática (estado vigente)

Automatizado = hay prueba. Motivo aceptado = no automatizable sin pantalla.

| Caso | Estado | Prueba o motivo |
|---|---|---|
| Edición por campo, cabecera (Ancho, Alto, Fondo, Espesor) | Automatizado | `tests/test_no_probado_edicion_undo.py::EdicionCampoCocoTests` |
| Edición por campo, panel COCO (ancho, alto, fondo, espesor) | Automatizado | `EdicionCampoCocoTests::test_campos_numericos_del_panel_coco_aplican_y_abren_transaccion` |
| Panel COCO: anclaje, rotación, exposición por lado | Automatizado | `test_anclaje_rotacion_y_exposicion_del_panel_coco` |
| Deshacer/rehacer por edición (cabecera y panel COCO) | Automatizado | `DeshacerEdicionTests` |
| Cambio de marca: geometría según delta; deshacer/rehacer | Automatizado | `CambioMarcaYCantosTests` |
| Cantos (Norte, Sur, Este, Oeste) con deshacer | Automatizado | `CambioMarcaYCantosTests::test_cantos_de_pieza_se_aplican_y_se_deshacen` |
| Params: valores por defecto, enlace, medida explícita, guardar y cargar | Automatizado | `tests/test_no_probado_params_vanos_nesting.py::ParamsTests` |
| Vanos: subdividir en X e Y, quitar (Restaurar Vacío) | Automatizado | `test_no_probado_params_vanos_nesting.py::VanosTests` |
| Nesting sin addon: el import falla con mensaje; el comando no lanza | Automatizado | `NestingSinAddonTests` |
| Refresco del spinbox de cabecera tras Ctrl+Z | Motivo aceptado | Requiere `FreeCADGui.Selection`, que solo existe con la ventana principal. Sin pantalla se comprueba el documento (valor y `UndoCount`), no el widget. |
| Revisión visual de cotas, cantos y vanos | Motivo aceptado | Juicio estético y de legibilidad: revisión humana (§4). |

### 2.1 Defectos abiertos (expectedFailure)

| # | Caso | Dónde | Efecto para el usuario |
|---|---|---|---|
| D1 | Cambio de marca no actualiza la referencia de herraje (SKU) | `ui/cajon_task.py` (`_escribir_cajon`): el SKU tiene prioridad sobre el selector de marca | El despiece cita el herraje de la marca anterior; la caja usa el delta de la marca nueva. |
| D2 | Los cambios de vano no abren transacción | `ui/inspector_acciones.py` (`_on_habitante_vano_cambiado`) | Subdividir o restaurar vacío no se puede deshacer (`UndoCount` no sube). Prueba: `test_no_probado_params_vanos_nesting.py::VanosTests::test_subdividir_deja_entrada_de_deshacer`. |
| D3 | "Aplicar Subdivisión" con el dock en Vacío lanza `KeyError('eje')` | `ui/inspector_pagina_vano.py` (`_aplicar_subdivision`) | No cambia nada; la excepción solo sale en la consola. |
| D4 | Nesting sin addon: el aviso solo sale por consola | `commands.py` (`CmdNesting.Activated`) | El usuario no ve ningún diálogo ni mensaje de error. |

Observación (no es defecto probado): la enumeración `MarcaCorredera` contiene claves de catálogo (`ducasse`) y etiquetas (`DUCASSE-OCULTA`); el valor por defecto es la clave y el panel escribe la etiqueta al aceptar. `obtener_marca` acepta ambas.

### 2.2 Mutaciones de referencia

Las mutaciones se hacen en una copia, nunca en el repositorio. Las siete que detectó la suite:

| Mutación | Qué rompe | Pruebas que fallan |
|---|---|---|
| Sin transacción en la cabecera | Deshacer de edición de cabecera | 5 |
| Sin commit en la cabecera | Deshacer de edición de cabecera | 5 |
| El panel COCO no escribe dimensiones | Edición de panel COCO | 5 |
| El cajón no escribe `MarcaCorredera` | Cambio de marca | 2 |
| Espesor de Params enlazado a Largo | Params | 1 |
| Subdividir ignora `n_partes` | Vanos | 1 |
| Nesting sin addon sin mensaje en consola | Nesting sin addon | 1 |

### 2.3 Notas de ejecución

- Los módulos de la suite se ejecutan sin orden fijo. `test_smoke_l3_desk_assembly` depende del estado de las pruebas anteriores; sus fallos aislados pueden no reproducirse en la suite.
- Los stubs del addon de nesting no deben contaminar las pruebas sin addon: estas se aíslan.

---

## 3. Umbrales de QA

Los umbrales marcados `[a medir]` se fijan con la línea base de medición y se registran aquí con fecha antes de cualquier rediseño. Una vez fijados no se cambian sin decisión registrada en `docs/desarrollo/DECISIONES.md`.

| ID | Umbral | Valor | Origen | Estado |
|---|---|---|---|---|
| DP-01 | Fallos de usuario con mensaje visible | 100 % | heurística | Fijado |
| DP-02 | Acciones de la ruta alcanzables por teclado con atajo visible | 100 % | heurística | Fijado (medido con pytest-qt; AT-SPI no disponible) |
| DP-03 | Campos con unidad repetida | 0 | heurística | Fijado |
| DP-04 | Formatos numéricos por magnitud | 1 por magnitud | heurística | Fijado |
| DP-05 | Recortes de texto a 320, 360 y 560 px | 0 | manifiesto, pilar 6 | Fijado |
| DP-06 | Contraste texto ≥ 4,5:1; componentes y bordes ≥ 3:1 | 4,5 / 3,0 | WCAG 1.4.3 y 1.4.11 | Fijado |
| DP-07 | Términos prohibidos visibles | 0 | manifiesto, pilar 5 | Fijado |
| DP-08 | Decisiones por bloque de formulario | ≤ 5 con título | heurística | Fijado |
| DP-09 | Ediciones con deshacer | 100 % | manifiesto, pilar 4 | Fijado |
| DP-10 | Conmutadores con estado `:checked` | 100 % | manifiesto, pilares 2 y 4 | Fijado |
| DP-11 | Controles deshabilitados con motivo | 100 % | heurística | Fijado |
| DP-12 | Separación etiqueta-campo | ≤ [a medir] px | [a medir] | Pendiente de medir |
| DP-13 | Respuesta de la vista previa | ≤ [a medir] ms | Nielsen, 0,1 s, sin verificar | Pendiente de medir |
| P-03 | Separación etiqueta-campo constante | ≤ [a medir] px | DP-12 | Pendiente de medir |
| P-04 | Separaciones múltiplos de 2 px; ≤ 3 valores distintos por panel | fijado | heurística; MJ-08 | Fijado |
| P-05 | Objetivo interactivo | ≥ 24 × 24 px | WCAG 2.5.8 (versión a verificar) | Fijado |
| P-06 | Área vacía de un grupo | ≤ [a medir] % | DP-12 | Pendiente de medir |
| P-07 | Ancho de campos numéricos del grupo | ± [a medir] px | heurística | Pendiente de medir |
| P-08 | Nada de la vista 2D fuera del marco; etiquetas legibles a tamaño mínimo | fuera del marco: 0 px | MJ-11 | Tamaño mínimo pendiente de medir |
| H-03 | Cajones por celda admitidos | 3 a 5 | H-03 | Fijado |
| G-01 | Diagonales iguales de cajón o caja ("cuadrado") | < 1 mm por cara | propuesta | Propuesto; pendiente de medir |
| ER-01a | Ancho total del conjunto | 6000 mm | confirmado por el usuario | Fijado |
| ER-01b | Profundidad | 580 mm | supuesto registrado | Fijado como supuesto |
| ER-01c | Zócalo / espesor de tablero | ≈ 100 mm / 18 mm | supuesto registrado | Fijado como supuesto |

**Anchos de prueba:** 320 px (mínimo del Inspector, DP-05), 360 px (dock estrecho) y 560 px (dock ancho). El detector `tests/test_ui_recorte_texto.py` cubre los tres.

**Sustitutos:** AT-SPI no está disponible (requiere `sudo`). DP-02 se mide con pytest-qt (foco y `QShortcut` por código). Las herramientas de QA se instalan en un entorno aparte, no en el repositorio.

---

## 4. Revisión visual humana (nivel 3)

Lista de comprobación para que una persona revise la UI en la GUI de FreeCAD. Las pruebas automáticas no cubren pintado real, hojas de estilo QSS, tamaño real en pantalla ni foco de teclado.

**Regla vinculante:** el visor 2D de COCO (`CocoPreview2D`) y el editor de divisiones interactivo no se eliminan ni se sustituyen por formularios estáticos. Su interacción se conserva. Los paneles reactivos de COCO no cambian de código.

**Criterio de cierre:** el usuario aprueba explícitamente cada panel. Sin aprobación de un panel no hay fusión a `main`.

### 4.1 Tabla de aprobación

| # | Panel | Acción a hacer | Qué verificar | Código | Aprobado por | Fecha |
|---|---|---|---|---|---|---|
| 1 | Nesting, pestaña "Tablero" | Cambiar preset, ancho, alto y espaciado | Etiquetas, valores, alineación, sin solapamientos | Migrado (formulario desde especificación) | | |
| 2 | Nesting, "Algoritmo de Optimización" | Cambiar algoritmo y generaciones | Combo y spin con valor; etiquetas alineadas | Migrado | | |
| 3 | Box, panel de medidas | Editar ancho tira, offset canto y espesor | Sufijos mm, rangos, alineación | Migrado | | |
| 4 | Inspector, micro-header de dimensiones | Editar W, H, D y espesor | "×" intercalada, sufijos W/H/D | Migrado | | |
| 5 | Inspector de vano, panel de subdivisión | Cambiar eje, partes, modo y pulsar "Aplicar Subdivisión" | Botón visible, filas etiqueta+campo | Migrado | | |
| 6 | COCO, visor 2D | Seleccionar celda, panel y reengrose | Matriz de vanos, selección, colores, tooltips | Sin cambios (protegido) | | |
| 7 | COCO, editor de divisiones | Elegir vacía, subdivisión, puerta o cajón | Árbol de vanos, paneles reactivos, reengrose | Sin cambios (protegido) | | |
| 8 | Task panels restantes (cajón, puerta, zócalo, chassis, optimizador, lista de corte, inspector universal) | Cambiar un valor representativo en cada uno | Se ven igual que antes; sin solapamientos | Sin cambios | | |

### 4.2 Estado de las capturas V1

Capturas offscreen generadas sin pantalla real. No son golden y no aprueban ningún panel.

- Paneles 1 a 8: capturadas, salvo la lista de corte (8f): falla sin piezas reales (`'NoneType' object has no attribute 'ShapeColor'`). Pendiente.
- Observaciones descriptivas que el revisor debe mirar en V4:
  - Nesting: títulos de grupo cortados a la derecha; formato de decimales distinto entre campos.
  - Box: botones laterales con texto cortado y sufijo duplicado ("70mm mm").
  - Micro-header: el primer dígito de W queda en el borde.
  - Vano: etiquetas en gris oscuro sobre fondo oscuro; hueco grande entre etiqueta y campo.
  - Visor 2D: el rectángulo interior discontinuo sobrepasa el marco por abajo.
  - Editor de divisiones: columna "Y libre" cortada; vista previa muy pequeña.
  - COCO completo: espesor con formato distinto ("18 mm" frente a "720.0 mm").
  - Cajón: unidad duplicada en etiqueta y valor.
  - Zócalo: "Tiene trasera" aparece dos veces.
  - Chassis y optimizador: formato de decimales inconsistente.
  - Inspector universal: página de chasis cortada a la derecha.

### 4.3 Pendiente

- V2 (Xvfb): disponible, pero no se ha usado para aprobar nada.
- V3 (control de pantalla): no ejecutado.
- V4 (revisión humana, panel por panel): pendiente del usuario. Ningún panel aprobado.
- Golden de capturas: no creado. Requiere aprobación previa por panel.
- Captura 8f (lista de corte): pendiente de piezas reales.
