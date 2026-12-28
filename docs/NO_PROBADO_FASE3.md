# NO PROBADO: matriz de automatización (F3-1)

Resultado: 19 pruebas en verde + 4 expectedFailure = 23 pruebas nuevas; los 4 expectedFailure son defectos confirmados y registrados como `expectedFailure` (no cuentan como OK).
Suite GUI completa sobre minimalismo-ui 41be8ae + F3-1 (HOME aislado, offscreen): RESUMEN ejecutados=420 fallos=3 errores=0 skip=26 no_ejecutado=0.
Los 3 fallos son de test_muebles_referencia (D1 fachada de cajón y D2 hoja de puerta fuera de la lista de corte, F3-2, abiertos en ESTADO.md). No los causa F3-1. Antes de rebasar (base 03140d2) la suite daba 411 ejecutados y 0 fallos.
Mutaciones (7/7 detectadas): ver sección final.

Rama: test/no-probado-fase3 (worktree /tmp/vdo_plan/wt/np), base minimalismo-ui 03140d2.
Pruebas nuevas: tests/test_no_probado_edicion_undo.py y tests/test_no_probado_params_vanos_nesting.py.
Estados: OK = automatizado y en verde; DEFECTO = automatizado, el comportamiento esperado falla (expectedFailure); MOTIVO ACEPTADO = no automatizable sin pantalla.

| Caso | Prueba existente | Decisión | Motivo / prueba nueva |
|---|---|---|---|
| Edición por campo, cabecera (Ancho, Alto, Fondo, Espesor) | test_d05_aceptacion (solo valores rechazados); test_inspector_dimensiones_aviso::test_valor_valido_se_escribe_sin_aviso_y_deshace (solo Ancho) | AUTOMATIZAR: OK | test_no_probado_edicion_undo.py::EdicionCampoCocoTests::test_campos_de_cabecera_aplican_el_valor_con_una_transaccion |
| Edición por campo, panel COCO (ancho, alto, fondo, espesor) | NINGUNA con valor válido | AUTOMATIZAR: OK | test_no_probado_edicion_undo.py::EdicionCampoCocoTests::test_campos_numericos_del_panel_coco_aplican_y_abren_transaccion |
| Panel COCO: anclaje, rotación, exposición por lado | NINGUNA | AUTOMATIZAR: OK | test_no_probado_edicion_undo.py::test_anclaje_rotacion_y_exposicion_del_panel_coco |
| Deshacer/rehacer por edición (cabecera) | test_inspector_dimensiones_aviso::test_valor_valido_se_escribe_sin_aviso_y_deshace (sin rehacer) | AUTOMATIZAR: OK | test_no_probado_edicion_undo.py::DeshacerEdicionTests::test_cabecera_editar_deshacer_rehacer |
| Deshacer/rehacer por edición (panel COCO) | test_coco_dimensiones_freecad::test_deshacer_tras_asignacion_por_lote_vuelve_a_la_medida_anterior (sin UI) | AUTOMATIZAR: OK | test_no_probado_edicion_undo.py::DeshacerEdicionTests::test_panel_coco_editar_deshacer_rehacer |
| Deshacer por edición en vanos (subdividir) | NINGUNA | AUTOMATIZAR: DEFECTO | test_no_probado_params_vanos_nesting.py::VanosTests::test_subdividir_deja_entrada_de_deshacer (expectedFailure). Los cambios de vano no abren transacción: UndoCount 0 tras subdividir |
| Cambio de marca: geometría según delta de la marca | test_cajon_montaje_defecto (montaje, no marca) | AUTOMATIZAR: OK | test_no_probado_edicion_undo.py::CambioMarcaYCantosTests::test_cambiar_marca_aplica_el_delta_de_la_marca_nueva (diferencia de anchura = diferencia de delta del catálogo) |
| Cambio de marca: deshacer/rehacer | NINGUNA | AUTOMATIZAR: OK | test_no_probado_edicion_undo.py::CambioMarcaYCantosTests::test_cambio_de_marca_deshace_marca_y_geometria |
| Cambio de marca: referencia de herraje (SKU) acorde a la marca | NINGUNA | AUTOMATIZAR: DEFECTO | test_no_probado_edicion_undo.py::test_cambio_de_marca_actualiza_la_referencia_de_herraje (expectedFailure). VDO_Herraje_Ref conserva la marca anterior: el SKU no sigue al selector |
| Cantos (Norte, Sur, Este, Oeste) con deshacer | test_cajon_core y test_facade_harmony (cantos de cajón y operaciones, no el panel) | AUTOMATIZAR: OK | test_no_probado_edicion_undo.py::CambioMarcaYCantosTests::test_cantos_de_pieza_se_aplican_y_se_deshacen |
| Params: valores por defecto del manifiesto | test_guardian_locale (relectura de valores, no defectos) | AUTOMATIZAR: OK | test_no_probado_params_vanos_nesting.py::ParamsTests::test_guardian_crea_params_con_los_valores_por_defecto_del_manifiesto |
| Params: enlace por objeto y recálculo al cambiar Params | NINGUNA (test_creacion_colocacion usa usar_params False) | AUTOMATIZAR: OK | ParamsTests::test_panel_vertical_toma_las_medidas_de_params, test_cambiar_params_recalcula_el_panel_enlazado |
| Params: medida explícita (sobrescritura por objeto) | NINGUNA | AUTOMATIZAR: OK | ParamsTests::test_medida_explicita_no_sigue_a_params |
| Params: guardar y cargar | NINGUNA | AUTOMATIZAR: OK | ParamsTests::test_guardar_y_cargar_conserva_params_y_el_enlace |
| Vanos: subdividir en X e Y frente al cálculo a mano | test_inspector_pagina_vano_subdivision_arbol (snapshot de widgets, no comportamiento); test_coco_colocacion_vano (cavidad) | AUTOMATIZAR: OK | VanosTests::test_subdividir_en_x_..., test_subdividir_en_y_... (564-2x18)/3=176; (684-18)/2=333 |
| Vanos: quitar (Restaurar Vacío) | NINGUNA | AUTOMATIZAR: OK | VanosTests::test_restaurar_vacio_quita_la_subdivision, test_subdividir_y_quitar_dejan_el_objeto_valido |
| Vanos: Aplicar Subdivisión con el dock en Vacío | NINGUNA | AUTOMATIZAR: DEFECTO | VanosTests::test_aplicar_subdivision_sin_elegir_subdividir_no_falla (expectedFailure). KeyError('eje') en la ranura: solo traza en consola |
| Nesting sin addon: el import falla con mensaje | test_nesting_workflow_init (stubs del addon, caso con addon) | AUTOMATIZAR: OK | NestingSinAddonTests::test_importar_el_workflow_sin_addon_... |
| Nesting sin addon: el comando no lanza y lo dice | NINGUNA | AUTOMATIZAR: OK | NestingSinAddonTests::test_comando_nesting_sin_addon_no_lanza_y_lo_dice_en_consola |
| Nesting sin addon: aviso visible al usuario | NINGUNA | AUTOMATIZAR: DEFECTO | NestingSinAddonTests::test_comando_nesting_sin_addon_muestra_aviso_al_usuario (expectedFailure). El aviso sale solo por la consola de FreeCAD (H1 del plan) |
| Refresco del spinbox de cabecera tras deshacer (Ctrl+Z) | NINGUNA | MOTIVO ACEPTADO | Requiere el observador de selección (FreeCADGui.Selection), que solo existe con la ventana principal. Sin pantalla se comprueba el documento (valor del objeto y UndoCount), no el widget |
| Revisión visual de cotas, cantos y vanos | - | MOTIVO ACEPTADO | Juicio estético y de legibilidad: revisión humana según el plan 3.11 (V1-V4) |

## Defectos abiertos (expectedFailure)

| # | Caso | Dónde | Efecto para el usuario |
|---|---|---|---|
| D1 | Cambio de marca no actualiza la referencia de herraje | ui/cajon_task.py (`_escribir_cajon`): el SKU tiene prioridad sobre el selector de marca y no se actualiza al cambiar la marca | El despiece cita el herraje de la marca anterior; la caja sí usa el delta de la marca nueva |
| D2 | Los cambios de vano no dejan entrada de deshacer | ui/inspector_acciones.py (`_on_habitante_vano_cambiado`) no abre transacción | Subdividir o restaurar vacío no se puede deshacer (UndoCount no sube) |
| D3 | "Aplicar Subdivisión" con el dock en Vacío lanza KeyError('eje') | ui/inspector_pagina_vano.py (`_aplicar_subdivision`) | No cambia nada; la excepción solo sale en la consola |
| D4 | Nesting sin addon: el aviso solo sale por consola | commands.py (`CmdNesting.Activated`) | El usuario no ve ningún diálogo ni mensaje de error |

Observación (no es defecto probado): la enumeración MarcaCorredera contiene claves de catálogo ("ducasse") y etiquetas ("DUCASSE-OCULTA"); el valor por defecto es la clave y el panel escribe la etiqueta al aceptar. obtener_marca acepta ambas.

## Mutaciones (en copia, no en el repo)

| Mutación | Qué rompe | Pruebas que fallan |
|---|---|---|
| M1 sin transacción en la cabecera | (a) y (b) | 5 |
| M2 sin commit en la cabecera | (a) y (b) | 5 |
| M3 el panel COCO no escribe dimensiones | (a) y (b) panel | 5 |
| M4 el cajón no escribe MarcaCorredera | (c) | 2 |
| M5 Espesor de Params enlazado a Largo | (d) | 1 |
| M6 subdividir ignora n_partes | (e) | 1 |
| M7 nesting sin addon sin mensaje en consola | (g) | 1 |

## Lo que no queda automatizado

- Refresco del spinbox de cabecera tras deshacer: MOTIVO ACEPTADO. Requiere el observador de selección (FreeCADGui.Selection), que solo existe con la ventana principal. Sin pantalla se comprueba el documento (valor del objeto y UndoCount), no el widget.
- Revisión visual de cotas, cantos y vanos: MOTIVO ACEPTADO. Juicio estético y de legibilidad; revisión humana según el plan 3.11.

## Notas de ejecución

- Los módulos se ejecutan juntos sin orden fijo; test_smoke_l3_desk_assembly depende del estado de los anteriores (fallos aislados, pasa en la suite).
- Los stubs del addon de test_nesting_workflow_init no deben contaminar las pruebas de nesting sin addon: estas los aíslan (commit de aislamiento de la rama test/no-probado-fase3).
