# Informe QA GUI: mueble de prueba COCO 4C

Rama de corrección: `fix/optimizador-piezas-giradas` (integrada en `minimalismo/ui-diseno`).
Mueble de prueba: COCO 4C 600 x 720 x 580 mm, espesor 18 mm, una división vertical, un cajón oculto, una puerta y un zócalo.
Los valores esperados se calcularon a mano con la documentación del proyecto. No se usan los valores del programa como referencia.

Estados: **OK** (verificado), **FALLO** (incumple lo esperado), **NO PROBADO** (no ejecutado, motivo indicado).

## Cálculo de referencia (a mano)

Supuestos: tapa externa, base interna (valores por defecto), espesor 18, fondo 580, calibre del fondo 6, ranura 3 mm.

| Pieza | Medidas (mm) | Cálculo |
|---|---|---|
| Laterales (x2) | 580 x 702 x 18 | alto 720 - tapa 18; fondo completo |
| Base | 564 x 580 x 18 | ancho 600 - 2 x 18 |
| Techo | 600 x 580 x 18 | ancho completo |
| Fondo | 570 x 690 x 6 | 564 + 2 x 3 y 684 + 2 x 3 (entra 3 mm en ranura) |
| División | 571 x 684 x 18 | fondo 580 - 6 - 3 = 571 (`CONTEXTO_TECNICO_VDO.md` l. 413); alto 720 - 2 x 18 = 684 |
| Vanos libres | 273 x 684 | (600 - 36 - 18) / 2 = 273 |

## Resultados

| # | Prueba | Esperado | Obtenido | Estado | Evidencia |
|---|---|---|---|---|---|
| 1 | Arranque: VDO en el selector de workbenches | VDOWorkbench presente | presente | OK | `mueble_prueba_final/01_arranque.png` |
| 2 | Arranque: activación del workbench | VDOWorkbench activo | activo | OK | `resultado_qa.txt` |
| 3 | Arranque: barras "VDO · Creación" y "VDO · Herramientas" | visibles | visibles | OK | `01_arranque.png` |
| 4 | Creación COCO 4C: W x H x D y espesor | 600 x 720 x 580, e 18 | 600 x 720 x 580, e 18 | OK | `02_coco_creado.png` |
| 5 | Creación cajón, puerta y zócalo: aceptar y colocar | visibles, con ViewProvider | visibles, proxy correcto | OK | `04_todos_los_modulos.png` |
| 6 | Creación de 6 módulos, aceptar y cancelar | 12 casos OK | 12/12 OK | OK | `~/VDO_pruebas/qa/creacion/resultado.txt` (sesión anterior) |
| 7 | Excepciones de consola durante la creación | ninguna | ninguna; avisos "Draft Snapper no disponible" (dependencia, ver defectos) | OK | log de la sesión |
| 8 | Vanos: añadir división vertical | 2 vanos, luz 273 / 273 | división X 290,6-308,6; luz 273 / 273 | OK | `03_division_vertical.png`; inspector muestra "(x1,y1) [273x684]" y "(x2,y1) [273x684]" |
| 9 | Vanos: quitar y subdividir | sin error, luces recalculadas | no ejecutado | NO PROBADO | falta automatizar la operación |
| 10 | Lista de corte: piezas del COCO (medidas) | 6 piezas (ver tabla de referencia) | 6 piezas, medidas idénticas | OK | `lista_corte.csv` |
| 11 | Lista de corte: cantos | cantos según especificación | no verificado | NO PROBADO | no hay tabla de cantos por pieza en la documentación revisada |
| 12 | Lista de corte: piezas del cajón y zócalo | medidas a mano | no calculadas a mano | NO PROBADO | falta cálculo de referencia |
| 13 | Herrajes: BLUM-TANDEM en el catálogo | respuesta con datos | "Corredera Oculta Blum Tandem", Blum, 12,5 USD, delta 49 mm | OK | `get_hardware("BLUM-TANDEM")`; inspector muestra SKU y Pin 6 mm |
| 14 | Herrajes: SKU inexistente | error controlado | `KeyError` descriptivo | OK | prueba directa |
| 15 | Herrajes: cambio de marca desde la interfaz | catálogo actualiza el herraje | no ejecutado desde la interfaz | NO PROBADO | falta operar el selector |
| 16 | Inspector: selección de cada tipo sin aviso `classify_object` | sin aviso | sin aviso en el log de la sesión | OK (parcial) | `qa_mueble.log`; no se seleccionó cada tipo |
| 17 | Inspector: edición de W/H/D/espesor con una entrada de deshacer por edición | una entrada por edición | no ejecutado | NO PROBADO | requiere interacción con los campos |
| 18 | Deshacer del documento tras editar ancho 600 -> 610 | vuelve a 600 | 600 | OK | `resultado_qa.txt` |
| 19 | Rehacer (redo) tras deshacer | vuelve a 610 | no ejecutado | NO PROBADO | |
| 20 | Propiedades: Params y Params_Melamina respetados | valores de la hoja | no ejecutado | NO PROBADO | |
| 21 | Propiedades: cambio global de parámetro actualiza el mueble | geometría actualizada | no ejecutado | NO PROBADO | |
| 22 | Optimizador: el CLI se ejecuta como script | plan generado, código 0 | plan generado, código 0 | OK | tras el arreglo (commit `2744082`) |
| 23 | Optimizador: ninguna pieza fuera del tablero | 0 piezas fuera | antes 1 fuera; después 0 | OK (tras arreglo) | `optimizador/plan_completo.svg` y `plan_completo_corregido.svg` |
| 24 | Nesting: addon ausente | función deshabilitada sin romper | no probado | NO PROBADO | probarlo exige quitar el addon de la configuración del usuario, que no se toca |
| 25 | Guardar, cerrar y reabrir: valores y geometría | volúmenes y anchos idénticos | idénticos en COCO, cajón, puerta y zócalo | OK | `MueblePrueba.FCStd`; proxies y visibilidad restaurados |
| 26 | Error controlado: ancho negativo (-100) | aviso y sin corrupción | el valor queda en 0,0; objeto `Invalid`; sin aviso visible | FALLO (parcial) | ver defecto D-05 |
| 27 | Error controlado: ancho cero | aviso y sin corrupción | objeto `Invalid`; `ValueError: length of box too small` en consola | FALLO (parcial) | ver defecto D-05 |
| 28 | Error controlado: ancho con texto "abc" | rechazo sin caída | `Base.ParserError` en la asignación, FreeCAD no cae | OK (aviso del inspector no probado) | `resultado_qa.txt` |

Resumen: 28 pruebas. 17 OK (uno de ellos parcial), 2 FALLO parciales (mismo defecto, D-05) y 9 NO PROBADO. Los NO PROBADO se deben a interacción manual con el inspector o a falta de cálculo de referencia; ninguno oculta un fallo conocido.

## Defectos

| ID | Descripción | Tipo | Estado |
|---|---|---|---|
| D-01 | Los módulos creados no mostraban geometría: no se adjuntaba el ViewProvider al crear | código | corregido en `31c0def` |
| D-02 | La puerta fallaba con `ValueError` por usar la etiqueta en lugar de la clave de apertura | código | corregido en `ae5e4f0` |
| D-03 | Al colocar por clic en el modo de reserva, el módulo quedaba oculto | código | corregido en `104c6b6` |
| D-04 | El optimizador dibujaba las piezas giradas fuera del tablero (sin girar); el CLI fallaba con `NameError` en Python plano | código | corregido en `2744082`, con tests |
| D-05 | El COCO con ancho, alto o fondo no positivos deja el objeto `Invalid` con `ValueError` crudo en consola; el ancho -100 se queda en 0,0 sin aviso. `panel.py` (l. 145) devuelve forma vacía en silencio, así que el comportamiento entre módulos es inconsistente | código | **pendiente**: requiere validación con aviso en el inspector |
| D-06 | `Gui.Snapper.getPoint` falla en la segunda llamada (`QLineEdit already deleted`) | dependencia de terceros (Draft 26.3) | no corregido; VDO usa el modo de reserva (Coin3D), que funciona |
| D-07 | Al importar FreeCAD, `~/.local/share/FreeCAD/Macro/tools/__init__.py` sombrea el paquete `tools/` del repo | entorno | documentado; los tests del CLI cargan el módulo por ruta |
| D-08 | Suite GUI: 2 FALLO previos (`test_huella_pixeles_coincide_con_golden` y `test_colocacion_real_sin_gui_cancela_y_devuelve_falso`) y abort al salir (código 134) | código previo | no corregido en esta rama |
| D-09 | Capturas de Spectacle en pantalla completa devuelven fotogramas obsoletos o negros en esta sesión | entorno (compositor) | se usa `mainWindow().grab()` |
| D-10 | Escrituras fuera de la carpeta de pruebas (ver abajo) | entorno / registro | reportado, nada borrado |

### Escrituras fuera de `~/VDO_pruebas/` (D-10)

Por aviso del supervisor, se reportan con rutas exactas. La atribución no está confirmada: los scripts QA no referencian esas rutas, pero las marcas de tiempo coinciden con mis ejecuciones.

- `~/.local/share/FreeCAD/Macro/tests/output/escritorio_l3_test.20261227-030903.FCBak` (03:09:03)
- `~/.local/share/FreeCAD/Macro/tests/output/escritorio_l3_test.20261227-030949.FCBak` (03:09:49)
- `~/.local/share/FreeCAD/Macro/tests/output/escritorio_l3_test.FCStd` (03:12:42)
- `~/.config/FreeCAD/v26-3/user.cfg` y `system.cfg` (modificados a las 03:10:45)

No se ha borrado nada. Las ejecuciones posteriores usan `FREECAD_USER_HOME=/home/javi/VDO_pruebas/baseline/fc_home`.

## Pruebas automáticas

- Headless (`freecadcmd tools/run_tests.py`, home aislado): **337 ejecutados, 0 fallos, 29 SKIP**. Incluye 4 tests nuevos del optimizador y del CLI.
- Tests del optimizador: `tests/test_optimizer_core_contencion.py` (2 de ellos fallaban antes del arreglo) y `tests/test_cli_optimizador.py` (4 pasan, incluido el de proceso).
- GUI: no se repitió la suite completa tras el cambio del optimizador (solo afecta al núcleo headless). La suite GUI de la sesión anterior tiene los mismos fallos previos D-08.

## Sin probar y por qué

- Vanos: quitar y subdividir (no automatizado).
- Lista de corte: cantos, y piezas del cajón y zócalo (sin cálculo de referencia).
- Herrajes: cambio de marca desde la interfaz.
- Inspector: edición por campo, deshacer y rehacer por edición, selección de cada tipo.
- Parámetros `Params` y `Params_Melamina`: respeto y cambio global.
- Nesting con addon ausente: exige alterar la configuración del usuario.
- Panel estándar y división creados por comando en esta pasada: cubiertos solo por la sesión anterior de creación.

## Artefactos

- Mueble: `~/VDO_pruebas/mueble_prueba_final/MueblePrueba.FCStd`
- Capturas: `~/VDO_pruebas/mueble_prueba_final/01_arranque.png`, `02_coco_creado.png`, `03_division_vertical.png`, `04_todos_los_modulos.png`
- Resultados: `~/VDO_pruebas/mueble_prueba_final/resultado_qa.txt` y `resultados.json`
- Lista de corte: `~/VDO_pruebas/mueble_prueba_final/lista_corte.csv`
- Optimizador: `~/VDO_pruebas/mueble_prueba_final/optimizador/` (salidas antes y después)
- Log de sesión: `~/VDO_pruebas/qa/qa_mueble.log`
- Suite headless: `~/VDO_pruebas/qa/headless/suite.txt`
