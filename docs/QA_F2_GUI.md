# QA F2 (GUI): confirmación de H-03, H-04, H-05, H-06, H-07, H-08, H-11, H-12, H-14, H-15, H-16 y H-18

Fecha: 2026-12-28 · Rama: qa/er01-2026-12-27 · Sin commits, sin push.
Ejecución: `freecadcmd` offscreen (`QT_QPA_PLATFORM=offscreen`) con HOME y XDG temporales en `/tmp/vdo_qa/run-20261228/F2G/home.*`. Sin ventanas en la sesión Wayland real. Scripts y artefactos en `/tmp/vdo_qa/run-20261228/F2G/` (no en el repo).
Comparación con HEAD (30918f4): copia `git archive HEAD` en `/tmp/vdo_qa/run-20261228/F2G/head_src/` (solo lectura del repo).

## Resultados

| ID | Estado | Comando | Evidencia (resumen) | Límite |
|---|---|---|---|---|
| H-03 | CONFIRMADA (HEAD); corregida en árbol | `run_f2g.sh h03_limite_cajones.py <head_src>` y sin argumento | HEAD: máximo 4, `setValue(5)` deja 4. Árbol: máximo 6 (DG-08) | Página Vano offscreen. DF-11 |
| H-04 | CONFIRMADA | `run_f2g.sh h04_rutas_edicion.py` | Doble clic, F2 y "Propiedades VDO" solo enfocan el Inspector. "Propiedades del COCO" (clic derecho) abre el panel | FreeCADGui y dock simulados. DF-12 |
| H-05 | CONFIRMADA (dos defectos) | `run_f2g.sh f2g_inspector.py` | Cierre sin controles de entrada. Con corredera Telescópica (default del panel) lanza `KeyError` | Offscreen. DF-13, DF-14 |
| H-06 | CONFIRMADA (asimetría) | `run_f2g.sh f2g_inspector.py` | 2D→árbol y 2D→página coherentes. Árbol de inserto→visor: sin selección | Estado interno del visor; sin captura (L4 no medido). DF-15 |
| H-07 | NO_REPRODUCIDA | `run_f2g.sh f2g_latencia_herrajes.py` | Cambio de ancho en puerta TV: mediana 0,10 ms, p95 0,12 ms. Vista del COCO TV: mediana 0,71 ms | Offscreen, solo CPU. Umbral DP-13 [a medir] en F3 |
| H-08 | CONFIRMADA | `run_f2g.sh f2g_inspector.py` | Página Chasis a 360 px: scroll horizontal de 269 px; contenido de 488-500 px de ancho mínimo | Sin captura; detector recorte.py: 0 recortes. DF-16 |
| H-11 | REFUTADA (módulo). Parte 3D: MOTIVO_ACEPTADO | `run_f2g.sh f2g_varios.py` | Cancelar en panel o en colocación: el módulo se elimina. Quedan `Params` y `Params_Melamina` (entorno, S01) | L2 sobre documento; Esc no probado (sin pantalla) |
| H-12 | CONFIRMADA | `run_f2g.sh f2g_varios.py` | VDO_ListaCorte sin piezas: 0 cuadros de aviso; solo consola. Panel con lista vacía sí muestra el texto y Aceptar deshabilitado | Menú de modo no ejecutado (requiere GUI). DF-17 |
| H-14 | CONFIRMADA (dos defectos) | `run_f2g.sh f2g_varios.py` ; `run_f2g.sh f2g_optimizador_run.py` | Ruta por defecto del optimizador ~/Desktop frente a ~/ (precarga un CSV antiguo). `_run()` con CSV válido: `AttributeError` | Diálogo sin exec(); exportación no ejecutada. DF-18, DF-19 |
| H-15 | REFUTADA | `run_f2g.sh f2g_varios.py` | Sin addon, CmdNesting muestra un cuadro "Nesting no disponible" (QA-D18) | Verifica commands.py:267-276 |
| H-16 | CONFIRMADA | `run_f2g.sh f2g_latencia_herrajes.py` | Panel ya abierto muestra Ø35,0 mm tras guardar Ø36,0 mm en el gestor; un panel nuevo muestra Ø36,0 mm | Gestor sin exec(); guardado con catálogo temporal. DF-20 |
| H-18 | CONFIRMADA (versión DP-11). Afirmación literal REFUTADA | `run_f2g.sh f2g_inspector.py` | Los chips "Offset rápido" siguen habilitados. Con el reengrose desactivado, 7 controles de bordes quedan deshabilitados sin tooltip | Estado de controles, no aspecto. DF-21 |

Artefactos por hipótesis: `/tmp/vdo_qa/run-20261228/F2G/<ID>.json` (campos `id`, `estado`, `evidencia`, `comando`, `limite`). Salidas completas: `H03_*_salida.txt`, `H04_salida.txt`, `f2g_inspector_salida.txt`, `f2g_latencia_herrajes_salida.txt`, `f2g_varios_salida.txt`, `f2g_optimizador_run_salida.txt`. Etiquetas por superficie (H-04): `H-04_etiquetas.json`.

### Notas por hipótesis

- **H-03.** En HEAD el límite es 1-4 (`ui/inspector_pagina_vano.py:142`), así que no se puede poner una torre de 5 cajones. El árbol de trabajo tiene 1-6 (`:162`, DG-08, ronda 2; RD-24 de la revisión D). Motor (F2-motor) no fija máximo en `core/` ni `cad/`. Defecto registrado como DF-11, corregido en árbol sin commit.
- **H-04.** Medido con el camino de código real (`ui/view_provider_base.py`, `ui/view_providers.py`, `commands.py`). Con el Inspector disponible, `doubleClicked` y `setEdit` devuelven antes de abrir el panel. `abrir_panel_objeto` también sale antes (`view_providers.py:58-59`), así que el comando "Propiedades VDO" tampoco abre el panel. Lo que se puede cambiar por ruta:
  - Clic derecho "Propiedades del COCO" (panel): pestañas Medidas, Estructura, Divisiones. Medidas y Divisiones solo se editan aquí.
  - Doble clic, F2 y "Propiedades VDO" (Inspector): cabecera de medidas, árbol, página Chasis, página Vano (subdividir, cajón, puerta, vacío), página Pieza y página Cierre (solo lectura).
- **H-05.** La página Cierre no tiene controles de entrada (`PaginaCierre`, solo `QLabel`). No se encontró ninguna pista de dónde corregir. Idéntica a HEAD (`inspector_paginas.py`). Además, con un cajón de corredera Telescópica (default del panel) y marca blum_tandem, `cargar_cierre` lanza `KeyError` sin capturarlo (DF-14).
- **H-06.** La selección del Inspector es coherente en los dos sentidos para vanos y para celdas anidadas. Falla la selección de un inserto desde el árbol: la página pasa a Cierre y el visor no marca la celda (DF-15). Lo que el visor pinta (rectángulo discontinuo, hallazgo 06, L4) no se mide: sin captura.
- **H-07.** Medido con el centro de TV de §8.1 (`escena_tv_f2m.construir`, construido con API de cad/ y core/). `_actualizar_todo` de `ui/puerta_task.py:132` solo recalcula herraje, pistón y cabecera; la sospecha de que reconstruye árbol y vista no se confirma. El umbral de 100 ms es supuesto de referencia (DG-04: se fija en F3).
- **H-11.** Las dos vías de cancelación (en panel y en colocación) eliminan el módulo. `Params` y `Params_Melamina` quedan como entorno del documento (S01), no como residuo del módulo. La tecla Esc sobre la vista 3D no se mide: MOTIVO_ACEPTADO (sin pantalla).
- **H-12.** `abrir_lista_corte` (`ui/cutting_list_menu.py:107`) ignora el retorno de `cutting_list_preview.main`. Con cero piezas, `main` solo escribe en consola y retorna False (`ui/cutting_list_preview.py:274-276`). El panel con lista vacía sí es correcto (QA-D20).
- **H-14.** La ruta por defecto del optimizador es `~/Desktop/vdo_cutting_list.csv` si existe (`ui/optimizer_dialog.py:56-59`). La exportación sugiere `~/vdo_cutting_list.csv` (`ui/cutting_list_preview.py:193`). Un CSV antiguo en el Escritorio se precarga sin aviso (DF-19). Además, el diálogo no puede leer ningún CSV: llama a `core.read_cutting_csv` (`ui/optimizer_dialog.py:164`, `:186`), y `core` es `optimizer_core`, que no define esa función (DF-18). `abrir_optimizador` usa `exec()` (modal, `ui/optimizer_dialog.py:231-233`).
- **H-15.** La hipótesis venía de D4 (`docs/NO_PROBADO_FASE3.md`, solo consola). Ese defecto ya está corregido: QA-D18 muestra un cuadro en `commands.py:267-276`.
- **H-16.** El catálogo se lee del disco en cada llamada (`core/hardware_hub.py`), así que lo que falla es el panel ya abierto, que no se refresca. El gestor es modal (`commands.py:292`), por lo que en FreeCAD puede no darse el caso con el panel abierto. No verificado en GUI real. Limitación explícita (RD-22): diálogo sin exec(); evidencia con catálogo temporal. El estado CONFIRMADA no cambia por ello.
- **H-18.** La afirmación literal no se reproduce: los chips "Offset rápido" siguen habilitados con el reengrose desactivado. Sí aparece el incumplimiento de DP-11 en el mismo bloque: 7 controles de bordes (FONDO, FRENTE, IZQ, DER, 70.0 mm, 0.0 mm, Auto) quedan deshabilitados sin tooltip; el motivo solo está en el resumen "Reengrose desactivado.".

## Defectos nuevos

Numeración continuada desde DF-10 (`/tmp/vdo_qa/DEFECTOS.md`). Ningún A. Pasan al DG para registrarlos en DEFECTOS.md (no editado aquí).

### DF-11 · H-03 · límite de 4 cajones en la página Vano (HEAD)

- **Severidad:** B
- **Origen propuesto:** GUI, `freecad/vdo/ui/inspector_pagina_vano.py:142` (HEAD `30918f4`: `self.spin_cajones.setRange(1, 4)`). En el árbol de trabajo, `:162` con `setRange(1, 6)` (DG-08; cita corregida en la revisión D, RD-24).
- **Origen:** propuesto por F2-GUI; confirmación pendiente del revisor de GUI
- **Entrada exacta:** COCO con celda raíz; Inspector, página Vano, pestaña Cajón; poner la cantidad en 5.
- **Resultado observado:** en HEAD el máximo es 4 y `setValue(5)` deja 4. No se puede crear una torre de 5 cajones desde la página Vano.
- **Resultado esperado:** una torre admite de 3 a 5 cajones (§7.1 H-03).
- **Estado:** CORREGIDO EN ÁRBOL DE TRABAJO (DG-08, ronda 2), sin commit: el árbol tiene 1-6. Pendiente de commit y de revisión.
- **Evidencia:** `/tmp/vdo_qa/run-20261228/F2G/H-03_head.json`, `H-03_tree.json`, `H03_head_salida.txt`, `H03_tree_salida.txt`.

### DF-12 · H-04 · doble clic, F2 y "Propiedades VDO" no abren el panel COCO

- **Severidad:** B
- **Origen propuesto:** GUI, `freecad/vdo/ui/view_provider_base.py:111-115` (`doubleClicked` sale tras enfocar el Inspector) y `:117-127` (`setEdit`); `freecad/vdo/ui/view_providers.py:58-59` (`abrir_panel_objeto` sale tras enfocar) y `freecad/vdo/commands.py:214-215` (`CmdEditarVDO`).
- **Origen:** propuesto por F2-GUI; confirmación pendiente del revisor de GUI
- **Entrada exacta:** COCO ya creado con medidas y celdas. Con el Inspector visible: doble clic sobre el COCO en la vista 3D o en el árbol; o F2 (modo edición); o comando "Propiedades VDO" con el COCO seleccionado. Compárese con clic derecho "Propiedades del COCO".
- **Resultado observado:** las tres rutas solo enfocan el Inspector (2 llamadas a `enfocar_inspector_universal`, 0 aperturas del panel). El clic derecho sí abre el panel con Medidas, Estructura y Divisiones.
- **Resultado esperado:** la edición del COCO (incluida la pestaña Divisiones) se alcanza desde el doble clic o desde el comando "Propiedades VDO", o el Inspector ofrece esa misma edición.
- **Evidencia:** `/tmp/vdo_qa/run-20261228/F2G/H-04.json` (campo `rutas`), `H-04_etiquetas.json`, `H04_salida.txt`.

### DF-13 · H-05 · la página Cierre no permite editar ni indica dónde hacerlo

- **Severidad:** B
- **Origen propuesto:** GUI, `freecad/vdo/ui/inspector_paginas.py:221-258` (`PaginaCierre`: solo `QLabel`, sin controles de entrada ni texto de remisión).
- **Origen:** propuesto por F2-GUI; confirmación pendiente del revisor de GUI
- **Entrada exacta:** COCO con un cajón en la celda raíz (página Vano, "Insertar Cajón"; el panel lo materializa al aceptar). Inspector, árbol: seleccionar el nodo del cajón.
- **Resultado observado:** la página Cierre muestra SKU, proveedor, precio y fresado en QLabel. Ningún control de entrada (`QLineEdit`, `QSpinBox`, `QComboBox`, `QCheckBox`, `QPushButton`: 0). Ninguna etiqueta indica dónde se corrige.
- **Resultado esperado:** al seleccionar un cajón insertado, el usuario puede corregir los datos o sabe dónde hacerlo (§7.1 H-05).
- **Evidencia:** `/tmp/vdo_qa/run-20261228/F2G/H-05.json`, `f2g_inspector_salida.txt`. `ui/inspector_paginas.py` idéntico a HEAD (comparación por contenido).

### DF-14 · H-05 · la página Cierre lanza KeyError con corredera Telescópica (default del panel)

- **Severidad:** B
- **Origen propuesto:** GUI, `freecad/vdo/ui/inspector_paginas.py:290` (`HH.resolve_drawer_slide(tipo_cor, marca)` sin captura). Causa de datos: el catálogo `freecad/vdo/datos/hardware_catalog.json` no tiene entrada para telescópica con blum_tandem.
- **Origen:** propuesto por F2-GUI; confirmación pendiente del revisor de GUI y del revisor de datos
- **Entrada exacta:** COCO sin contenido; panel COCO, Divisiones: celda raíz, "Cajón" con los valores por defecto del panel (corredera "Telescópica"), Aceptar. Inspector, árbol: seleccionar el cajón hijo.
- **Resultado observado:** `KeyError: "Corredera telescopica / 'blum_tandem' no encontrada en el catálogo de herrajes VDO. SKUs disponibles: [...]"`. La página no se actualiza y el error no tiene aviso visible.
- **Resultado esperado:** la página muestra los datos del cajón, o un aviso visible si el catálogo no tiene la combinación (DP-01).
- **Evidencia:** `/tmp/vdo_qa/run-20261228/F2G/H-05.json` (campo `evidencia`, bloque B), `f2g_inspector_salida.txt`.

### DF-15 · H-06 · un inserto seleccionado en el árbol no se marca en el visor 2D

- **Severidad:** B
- **Origen propuesto:** GUI, `freecad/vdo/ui/inspector_arbol.py:120-123` (rama `inserto_cajon`/`inserto_puerta`: no llama a `preview.set_selected`, a diferencia de la rama `vano` de `:114-118`).
- **Origen:** propuesto por F2-GUI; confirmación pendiente del revisor de GUI
- **Entrada exacta:** COCO con un cajón en la celda raíz. Inspector: seleccionar en el árbol el nodo del cajón.
- **Resultado observado:** la página activa es Cierre; el visor 2D no tiene celda seleccionada (`_selected` y `_selected_entity` a None).
- **Resultado esperado:** elegir un elemento en el árbol lo marca en la vista 2D y abre su página (§7.2 H-06, "viceversa").
- **Evidencia:** `/tmp/vdo_qa/run-20261228/F2G/H-06.json`, `f2g_inspector_salida.txt`.

### DF-16 · H-08 · página Chasis con desplazamiento horizontal a 360 px

- **Severidad:** B
- **Origen propuesto:** GUI, `freecad/vdo/ui/chassis_widget.py:34` (`VDOChassisControllerWidget`, ancho mínimo 488 px; su `QGroupBox` 342 px y `QStackedWidget` 328 px). Página contenedora: `freecad/vdo/ui/inspector_paginas.py:139` (`PaginaChasis`).
- **Origen:** propuesto por F2-GUI; confirmación pendiente del revisor de GUI (el widget exacto se identificó en ejecución, no en código)
- **Entrada exacta:** COCO; Inspector a 360 px de ancho; página Chasis.
- **Resultado observado:** `QScrollArea` visible con 269 px de desplazamiento horizontal (viewport 231 px, contenido de 500 px). Detector `tests/soporte/recorte.py`: 0 recortes.
- **Resultado esperado:** sin desplazamiento horizontal a 360 px (P-01, DP-05).
- **Evidencia:** `/tmp/vdo_qa/run-20261228/F2G/H-08.json`, `f2g_inspector_salida.txt`, `f2g_chasis_origen_salida.txt`.

### DF-17 · H-12 · la lista de corte sin piezas no muestra ningún aviso visible

- **Severidad:** B
- **Origen propuesto:** GUI, `freecad/vdo/ui/cutting_list_preview.py:274-276` (`main` sin piezas: solo `PrintMessage`, retorna False, sin cuadro ni panel) y `freecad/vdo/ui/cutting_list_menu.py:107` (ignora el retorno).
- **Origen:** propuesto por F2-GUI; confirmación pendiente del revisor de GUI
- **Entrada exacta:** documento sin piezas de VDO; comando "Lista de corte" (VDO_ListaCorte) y modo elegido.
- **Resultado observado:** ningún cuadro ni panel; solo el mensaje de consola "No se encontraron piezas de melamina para exportar".
- **Resultado esperado:** estado vacío visible con texto (MJ-13, DP-01). El panel con lista vacía ya lo tiene (texto "Sin piezas: añade un mueble o un COCO...", Aceptar deshabilitado): el fallo está en el camino del comando.
- **Evidencia:** `/tmp/vdo_qa/run-20261228/F2G/H-12.json`, `f2g_varios_salida.txt`.

### DF-18 · H-14 · el diálogo del optimizador no puede leer ningún CSV

- **Severidad:** B
- **Origen propuesto:** GUI, `freecad/vdo/ui/optimizer_dialog.py:164` (`_inspect_csv`) y `:186` (`_run`): `core.read_cutting_csv` con `core` = `optimizer_core` (línea 17). La función está en `freecad/vdo/core/optimizer_lista_corte.py:22`, importada como `lista` (línea 19).
- **Origen:** propuesto por F2-GUI; confirmación pendiente del revisor de GUI
- **Entrada exacta:** Menú Optimizador; elegir un CSV válido (cabecera `Length,Width,Thickness,Quantity,Material,Name,Unit Cost,Total Cost`, dos filas); Optimizar.
- **Resultado observado:** `AttributeError: module 'freecad.vdo.core.optimizer_core' has no attribute 'read_cutting_csv'`. La etiqueta de estado muestra "✖ module ... has no attribute ...". No hay aviso visible en `_run`.
- **Resultado esperado:** el diálogo lee el CSV y optimiza con las piezas de la lista (H-14).
- **Evidencia:** `/tmp/vdo_qa/run-20261228/F2G/H-14b.json`, `f2g_optimizador_run_salida.txt`.

### DF-19 · H-14 · ruta por defecto del optimizador distinta de la de exportación

- **Severidad:** B
- **Origen propuesto:** GUI, `freecad/vdo/ui/optimizer_dialog.py:56-59` (precarga `~/Desktop/vdo_cutting_list.csv` si existe), frente a `freecad/vdo/ui/cutting_list_preview.py:193` (la exportación sugiere `~/vdo_cutting_list.csv`).
- **Origen:** propuesto por F2-GUI; confirmación pendiente del revisor de GUI
- **Entrada exacta:** existe `~/Desktop/vdo_cutting_list.csv` de una exportación anterior (2 piezas). Se exporta una lista nueva (4 piezas) a `~/vdo_cutting_list.csv`. Se abre el Optimizador.
- **Resultado observado:** el campo se precarga con el CSV antiguo del Escritorio, sin aviso. La lista exportada no se usa.
- **Resultado esperado:** el Optimizador usa el CSV exportado o pregunta cuál usar; las rutas por defecto coinciden (H-14).
- **Evidencia:** `/tmp/vdo_qa/run-20261228/F2G/H-14.json` (campo `evidencia`), `f2g_varios_salida.txt`.

### DF-20 · H-16 · el panel de herraje ya abierto no se refresca al guardar en el gestor

- **Severidad:** B (muestra un valor distinto del guardado; no se verificó que la geometría use el valor mostrado). Decidida en la revisión D (RD-16).
- **Origen propuesto:** GUI, `freecad/vdo/ui/hardware_manager.py:59-62` (`_guardar_catalogo` no notifica a los paneles abiertos) y `freecad/vdo/ui/puerta_task.py:160` (`_actualizar_herraje_info`, que solo se llama al cambiar el SKU, líneas 124 y 133).
- **Origen:** propuesto por F2-GUI; confirmación pendiente del revisor de GUI
- **Entrada exacta:** panel de puerta con la bisagra GEN-CAZ-35-EMBEBIDA abierto. Gestor de herrajes: cambiar `diametro_cazoleta` de 35 a 36, guardar, cerrar. Mirar la etiqueta del panel abierto.
- **Resultado observado:** la etiqueta sigue con "Cazoleta: Ø35.0 mm". Un panel nuevo muestra "Ø36.0 mm".
- **Resultado esperado:** el panel abierto refleja el catálogo guardado (H-16).
- **Evidencia:** `/tmp/vdo_qa/run-20261228/F2G/H-16.json`, `f2g_latencia_herrajes_salida.txt` (líneas FULL_ANTES, FULL_TRAS, FULL_NUEVO).

### DF-21 · H-18 · controles de bordes deshabilitados sin motivo (DP-11)

- **Severidad:** C
- **Origen propuesto:** GUI, `freecad/vdo/ui/box_estado.py:33-38` (`_actualizar_estado_habilitacion`: deshabilita el canvas, el panel de medidas y los botones de borde sin tooltip) y `:44-46` (el motivo solo aparece en el resumen).
- **Origen:** propuesto por F2-GUI; confirmación pendiente del revisor de GUI
- **Entrada exacta:** Inspector, página Chasis, COCO con reengrose; desmarcar "Activar reengrose".
- **Resultado observado:** quedan deshabilitados sin tooltip FONDO, FRENTE, IZQ, DER (botones), 70.0 mm, 0.0 mm y Auto. El motivo está solo en "Reengrose desactivado.". Los chips "Offset rápido" siguen habilitados (la afirmación literal de H-18 no se reproduce).
- **Resultado esperado:** todo control deshabilitado tiene texto o tooltip con el motivo (DP-11).
- **Evidencia:** `/tmp/vdo_qa/run-20261228/F2G/H-18.json`, `f2g_inspector_salida.txt`.

## Observaciones sin DF

- **[Superado en la revisión D, RD-23]** la búsqueda del hijo ya no usa el nombre: se hace por enlace estable (DF-23, DG-17; `ui/coco_unified_task.py:64`). Texto original:
  **Recreación de insertos en cada aceptación (hallazgo de la tarea A).** `ui/coco_unified_task.py` (`_construir_cajones`) busca el hijo existente por `nombre_base_NN`, con paréntesis (p. ej. `Cajon_(0, 0)_01`), pero FreeCAD guarda el nombre saneado (`Cajon__0__0__01`). Por eso el hijo nunca coincide y se recrea en cada aceptación (el anterior se elimina como huérfano). El efecto visible es que la geometría se regenera igual, pero cualquier propiedad que el usuario cambie sobre el hijo se pierde al aceptar de nuevo. No se ha medido el alcance. Se registra aquí para decidir si pasa a DF en la revisión.
- **[Superado en la revisión D, RD-23]** la dirección inversa del aviso de duplicado sí está cubierta: `tests/test_qa_r5_aviso_duplicado.py:140` (`test_crear_cajon_objeto_propio_con_inserto_del_mismo_tipo_avisa`). Texto original:
  **Aviso de cajón duplicado (tarea A, DF-09 / DG-14).** Implementado solo en la dirección "insertar un cajón de celda con un cajón objeto propio ya existente". La dirección inversa (crear un cajón objeto propio con un inserto existente) no está cubierta: su ruta de creación (`freecad/vdo/creacion.py`) queda fuera de `ui/`.
- **H-10 · MOTOR REFUTADA (docs/QA_F2_MOTOR.md). Observación de GUI sin DF: la altura del chasis no llega al motor (registrada, ciclo siguiente).**

## Límites generales

- Sin pantalla: `freecadcmd` offscreen. No se ha usado Xvfb ni la sesión Wayland real.
- H-04 y H-16: el módulo `FreeCADGui` y el dock del Inspector están simulados (`sys.modules` y `obtener_o_crear_dock_inspector`). La decisión de abrir o no el panel sale del código real.
- H-06 y H-08: estado interno del visor y medidas de widgets. Sin capturas: los hallazgos de aspecto (rectángulo discontinuo, L4) no se miden.
- H-07: solo CPU, offscreen. Umbral de 100 ms como referencia (DP-13 [a medir], DG-04).
- H-11: L2 sobre el documento. La tecla Esc en 3D es MOTIVO_ACEPTADO.
- H-14 y H-16: diálogos instanciados sin `exec()`. El gestor de herrajes y el optimizador son modales; no se reproduce el orden real de apertura entre paneles.
- Ningún cambio de código de producto en esta fase (solo lectura de `ui/`, `core/`, `cad/` y `datos/`).
