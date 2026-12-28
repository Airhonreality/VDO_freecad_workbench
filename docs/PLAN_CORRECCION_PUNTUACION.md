# Plan de corrección y subida de nota

**Estado:** plan vivo. Las decisiones de la sección 5 están aprobadas por el usuario el 2026-12-27. Las hipótesis de la sección 3 no están verificadas.
**Rama de trabajo:** `minimalismo-ui` (`f6b064b`).
**Alcance:** este documento no cambia código. Registra diagnóstico, hipótesis, caminos de solución, decisiones y criterios de salida.

---

## 1. Punto de partida (corregido)

Notas actuales, según el análisis del 2026-12-27. Son juicio, no medición.

| Dimensión | Nota | Razón principal |
|---|---|---|
| Teleología | 7 | Propósito claro; alcance amplio (ERP, nesting) frente a un núcleo no verificado de punta a punta. |
| Código | 5 | 113 SKIP de 291 en nivel 1; defectos básicos (medida negativa que queda en 0 sin aviso); cifras contradictorias entre documentos. |
| Arquitectura | 6 | Reglas de capas verificadas y sin ciclos `core`↔`cad`; pero `ui` calcula geometría (D-11) y la documentación se solapa. |
| Usuario | 3 | Ninguna persona ha revisado la UI en FreeCAD; fallos silenciosos; deshacer por edición sin probar. |
| **Media** | **5** | |

**Corrección importante:** antes se citó un 7 como resultado. Es el 7 *proyectado* si se completan las fases 0 a 3. No se ha alcanzado.

**Correcciones de hechos del informe pasado:**
- La rama de UI es `minimalismo/ui-diseno` en `origin` y está en `f6b064b`. El commit `94d22d2` pertenece a `feat/porte-arnes-verify`.
- El arnés `vdo_verify.py` está en `wt-porte-verify/tools/`, en rama sin fusionar. No está en `minimalismo-ui`, así que los "2 FALLO" no son reproducibles desde esta rama.
- `ui/`: `wc -l` da 13.461 líneas (2026-11-06 y hoy), mientras `DEUDA_TECNICA.md` A2 y `PROGRESO_MINIMALISMO.md` citan 14.374. Sin explicar.

**Corrección del director (2026-12-27).** Hechos verificados con `git` local, sin red:
- Repo de trabajo `/home/javi/Proyectos/VDO-minimalismo` (worktree de `VDO-CarpinteriaParametrica`): la rama local de UI es `minimalismo-ui`, en `f6b064b`. Esta rama no tiene rama local `minimalismo/ui-diseno`.
- En este repo, la referencia de seguimiento `origin/minimalismo/ui-diseno` apunta a `f6b064b`. En el repo `/home/javi/Proyectos/VDO_freecad_workbench`, la rama local y `origin/minimalismo/ui-diseno` apuntan a `94d22d2` (`feat(tools): documenta el arnes de verificacion de carga`), que pertenece a `feat/porte-arnes-verify` (worktree `/home/javi/Proyectos/wt-porte-verify`). Las dos referencias de seguimiento no coinciden; no se ha comprobado contra el remoto real.
- Referencia a usar para la UI: `minimalismo-ui`. No usar `minimalismo/ui-diseno` como referencia sin comprobar antes en qué repo y en qué hash.
- El arnés `vdo_verify.py` existe solo en `/home/javi/Proyectos/wt-porte-verify/tools/`. `git ls-files | grep vdo_verify` en `minimalismo-ui` no devuelve nada.

---

## 2. Defectos y estado

| ID | Descripción | Dónde | Estado |
|---|---|---|---|
| QA-D05 | COCO con ancho/alto/fondo ≤ 0: `Invalid`, `ValueError` crudo, o 0,0 sin aviso. `panel.py:145` devuelve forma vacía en silencio. | `cad/`, `core/`, `ui/` | Abierto. WIP sin integrar en `wt-d05`. |
| QA-D11 | Cajón y puerta fuera del vano. | `ui/coco_unified_task.py` | Corregido en `c3dcd6f` (`wt-cajon`), no integrado. Puerta sin verificar. |
| QA-D12 | Insertos `Bj_*` huérfanos al borrar el COCO. | `Init.py`, `cad/cascada_borrado.py` (`e2f8321`, `wt-huerfanos`) | Corregido, no integrado. Undo sin verificar. |
| QA-D08 | 2 FALLO previos en suite GUI y abort 134. | Suite GUI | Abierto. Relacionado con B5 (SIGSEGV). |
| QA-D10 | Escrituras fuera de `~/VDO_pruebas`. | `~/.local/share/FreeCAD/Macro/tests/output/`, `~/.config/FreeCAD/v26-3/*.cfg` | Abierto. Sin revisar. |
| B5 | SIGSEGV intermitente al cerrar. | Suite de nivel 2 | Abierto. "No reproducido" en deuda, reproducido en QA. |
| NO PROBADO | Vanos (quitar/subdividir), cantos, Params, deshacer/rehacer por edición, cambio de marca, nesting sin addon. | UI | Abierto. |
| Nivel 3 | Revisión visual de paneles. | UI | Pendiente del usuario. |
| Baseline | Suite GUI en offscreen. | `tools/run_tests.py` | **Sin resultado.** La ejecución sale con código 0 y deja 6 líneas de log, sin `RESUMEN`. Causa no diagnosticada. |

**Nota de IDs:** `D-05`, `D-11`, `D-12` de `docs/DEUDA_TECNICA.md` son otros ítems (ya cerrados). Los del QA se renombran `QA-*` (decisión 11).

**Referencias en otros documentos** (verificado 2026-12-27 con `grep -rn` sobre `docs/`, excepto `docs/archivo/`; este plan es el único registro de `QA-*`):
- `QA-D05`, `QA-D08`, `QA-D10`, `QA-D11`, `QA-D12`: sin menciones fuera de este plan.
- `B5` como SIGSEGV es un registro paralelo en otros documentos: `docs/DEUDA_TECNICA.md:36` (fila B5, "No reproducido"; este plan dice "reproducido en QA"), `docs/DECISIONES_DELEGADAS.md:725`, `:772`, `:777` y `docs/PENDIENTES_HUMANO.md:39`. No se han modificado; la discrepancia de estado queda pendiente de la fase 2 (3.4).
- Falsos positivos de `B5`: `docs/metricas/goldens_origen.md:175,177`, `docs/PROGRESO_MINIMALISMO.md:83,282` y `docs/DECISIONES_DELEGADAS.md:187,218,292` citan la celda `Params_Melamina!B5` del golden `guardian.json`, no un defecto.

### Registro consolidado (2026-12-27, fase 0-3)

Registro vigente de `QA-*`. La tabla superior se conserva como histórico: sus columnas "Estado" y hashes (`c3dcd6f`, `e2f8321`, `wt-*`) están superadas. Hashes verificados con `git merge-base --is-ancestor` contra `minimalismo-ui` (HEAD `49ab9f4`).

| ID | Defecto | Estado | Evidencia (commit o fichero) | Decisión pendiente del usuario |
|---|---|---|---|---|
| QA-D05 | Medidas no positivas (COCO) | CERRADO (con reserva) | Commits `2842c82`, `4e60916`, `ffa41ec`, `6b5a656`, `4bb9c69` (en HEAD). Abierto: "abc" no muestra aviso (`tests/test_d05_aceptacion.py:132`, `:185`); espesor del panel "-100" -> "-10" (dato del encargo, no verificado en docs). **Actualización (decisiones del usuario):** validador opt-in para 'abc' en cabecera y panel: `d769d10` (prueba), `c312f1f` (fix); espesor del panel (QSpinBox nuevo `VDO_SpinBox`): `84ab3ce` (prueba), `bd8ac7a` (fix). Revisor: APROBADO. **Reserva:** no hay prueba de 'abc' en el espesor de la cabecera (`spin_e`); el rango -100/0 sigue igual. | Sí: decisión 8 (`minimo`) figura en §5 como "Aprobada"; confirmar si falta implementarla o aprobarla. **Actualización:** no pendiente; reserva anotada en Evidencia. |
| QA-D11 | Cajón y puerta fuera del vano | CERRADO | Pruebas y corrección en HEAD: `9a30190`, `40aac73`, `03140d2`, `6235c34`. Nota: `puerta_task` sin prueba propia; hallazgo abierto en QA-D19. | No |
| QA-D12 | Insertos `Bj_*` huérfanos | CERRADO | Cascada en HEAD: `4a20d3b` (rojo), `c93f899` (fix), `65ae2cd` (docs). Medición de undo en `docs/QA_D12_HUERFANOS.md`. Límite headless: sin `InitGui` no cascadea (`65ae2cd`). El hash `e2f8321` de §2 no está en HEAD. | Sí: límite headless (aviso en log o punto de registro en `Init.py`). |
| QA-D08 / B5 | SIGSEGV al cerrar nivel 2 | ABIERTO | No reproducido: rc 0 en 11/11 ejecuciones sobre `c870391` (`ESTADO.md`, F2-3; `/tmp/vdo_plan/fase2/sigsegv/causa.md`, fuera del repo) y 20/20 en `docs/DECISIONES_DELEGADAS.md:695` (D-90, `815f89e`). El motivo está documentado, pero no hay log real del fallo. **Actualización (decisión 10 del usuario: pedir reproducción con presupuesto):** campaña de 25 procesos de suite (17 principales y 8 concurrentes con carga), ~5 min: sin rc 134/139 ni traceback de faulthandler; las 23 completas dan rc 1 por 3 fallos deterministas (eran QA-D13/QA-D14, hoy corregidos), no por crash. Revisor: APROBADO CON RESERVAS. Causa: `/tmp/vdo_plan/decisiones/SEGV/causa.md`. | Sí: decisión 10 (bloqueante hasta tener log). §5 la marca "Aprobada"; confirmar si se pide log real. **Actualización:** pendiente aceptar el motivo documentado o pedir una campaña más larga. |
| QA-D10 | Escrituras fuera de sandbox | PARCIAL | Auditoría F0-2 (fuera del repo: `/tmp/vdo_plan/fase0/F0-2/`). Borrados 2 `.FCBak` confirmados. Dudoso: `tests/test_smoke_l3_desk_assembly.py:199` (`escritorio_l3_test.FCStd`). Incidente `~/.config/FreeCAD/v26-3/`: `user.cfg` verificado contra copia F0-2; `system.cfg` sin verificar; causa no identificada (`docs/QA_RUNNER_FASE1.md`: mtime 11:36:43). El mtime 12:10:51 aparece solo en `ESTADO.md` (F4-prep); el 11:50:28 del encargo no aparece en ningún documento. | Sí: incidente de configuración (decisión 6: no tocar sin ver el diff). |
| QA-D13 | Fachada de cajón en z=0 (mueble A) | CERRADO | Corrección `f6147a2`, solo en rama `fix/muebles-d1-d2` (no en HEAD). `docs/MUEBLES_REFERENCIA.md` (discrepancia D1, "D1" de `NO_PROBADO_FASE3.md`). Cambia 8 snapshots y 1 golden, pendientes de aprobación. **Actualización:** integrado en HEAD: `f04444f` (código), `8aac921` (oráculos: solo z de 0.0 a 2.0, 11 campos). Revisor: APROBADO. | Sí: aprobar oráculos e integrar. **Actualización:** oráculos verificados por revisor; no consta aprobación explícita del usuario en §5. |
| QA-D14 | Hoja de puerta fuera de la lista de corte (A y B) | CERRADO | Hoja con el material del cuerpo (`melamina_standar`) y cantos en los cuatro lados (`cantos_por_sistema_apertura`): `a7b388b` (pruebas), `e4c8e9e` (corrección). Pendiente de confirmación del usuario: que el canto sea el de `cantos_por_sistema_apertura`, porque el catálogo no define cantos para ese material. Efecto colateral (nesting modo todo) probado. | Sí: ¿melamina del mueble o comprada/despiezada aparte? **Actualización (PENDIENTE_USUARIO):** material y cantos de la hoja (sin material, la hoja no sale en el CSV de OpenCutList). |
| QA-D15 | Cambio de marca no actualiza `VDO_Herraje_Ref` | CERRADO | Corrección `755456f` (SKU de la corredera sigue a la marca) y prueba sin `expectedFailure` `27bdc51`, en HEAD. | No |
| QA-D16 | Vanos sin entrada de deshacer | CERRADO | Corrección `4de7998` (cada cambio de vano en una transacción) y prueba sin `expectedFailure` `0b3594d`, en HEAD. La aserción exige que deshacer restaure `VDO_Divisiones`. | No |
| QA-D17 | "Aplicar Subdivisión" con dock en Vacío: KeyError | CERRADO | Corrección y prueba sin `expectedFailure` en `561363c` (`inspector_pagina_vano.py`). Suite GUI en HEAD sin fallos. | No |
| QA-D18 | Nesting sin addon: aviso solo por consola | CERRADO | `CmdNesting` muestra `QMessageBox.warning` además de la consola (`561363c`, `commands.py`). Prueba sin `expectedFailure`. | No |
| QA-D19 | `BLUM_TANDEM` fijo en `coco_unified_task.py` | CERRADO | Cajón usa la marca configurada: `20c33b0` (prueba roja), `71842c7` (corrección). Puerta independiente con prueba propia: `a27931c`. | No |
| QA-D20 | Lista de corte sin piezas: `NoneType ShapeColor` | CERRADO | Lista de corte sin piezas muestra estado vacío: `22faf5e`. Captura V1 de 08f generada en `/tmp/vdo_plan/d20d18/08f_vacio.png`. | No |
| QA-D21 | Runner no aísla HOME (límite de QA-D10) | CERRADO | Causa: `freecadcmd` reescribe `user.cfg`/`system.cfg` al salir aunque no cambien. El runner aborta si HOME es el real o si el perfil cambia durante la ejecución: `4338c3d`. Límite documentado en `docs/QA_RUNNER_FASE1.md`. | No |
| QA-D22 | 11 excepciones de lógica de dominio en `ui/` congeladas (deuda) | CERRADO (deuda aceptada) | Deuda aceptada por el usuario como recomendación R (no se mueve a `core/` en este ciclo). Lista congelada en `tests/test_arquitectura.py`; cualquier cambio en la lista rompe la prueba. | Sí: traslado a `core` o aceptación como deuda. |
| QA-D23 | ReferenceError "Cannot access attribute 'Ancho' of deleted object" en `freecad/vdo/ui/inspector_acciones.py:70` (`_aplicar_dimensiones_header`, llamada desde `:60`): uso tras borrado | CERRADO | Corrección `f84ba3a` y prueba roja/verde `6924c1c`. No demostrado como causa del SIGSEGV: 16 ReferenceError en suites completas, todas con RESUMEN normal. | No. |
| QA-D24 | Nesting sin ningún tablero: división por cero y capas vacías | CERRADO | Corrección en `freecad/vdo/ui/nesting_workflow.py` (aviso y salida antes de dibujar); prueba roja/verde `tests/test_nesting_sin_tableros.py`. Hallazgo del ejecutor de D-14. | No |
| NO PROBADO (refresco spinbox tras Ctrl+Z; revisión visual de cotas, cantos y vanos) | Casos sin automatizar | MOTIVO ACEPTADO | `docs/NO_PROBADO_FASE3.md`, filas "MOTIVO ACEPTADO". No hay registro de aceptación del usuario en §5. | No |

**Recuento:** CERRADO 5 · PARCIAL 1 · ABIERTO 10 · MOTIVO ACEPTADO 1 (17 filas). Decisiones pendientes del usuario: 5 filas (QA-D08, D10, D12, D14, D22). Actualización 2026-12-27 tras decisiones del usuario: hashes de QA-D05, D13 y D14 verificados como ancestros de HEAD `902b8f8`.

---

## 3. Diagnóstico e hipótesis por problema

Cada hipótesis tiene: qué predice, cómo se comprueba, y el camino recomendado. Estado: *por verificar* salvo que se indique.

### 3.1 QA-D05: medidas no positivas

**H1 (más probable): problema de contrato.** Cada módulo decide por su cuenta qué hacer con medidas inválidas. La validación no existe en la frontera del dominio.
- *Predicción:* `core` acepta cualquier valor; los paneles lo transforman en silencio.
- *Comprobación:* leer `panel.py:145` y los caminos de accept de COCO, cajón y puerta; ver si alguno valida.
- *Camino recomendado:* validación en `core` que lance un error de dominio con mensaje; `_fallar_accept` (D-79) lo captura y muestra aviso en el inspector; el accept ya es atómico (`cad/transaccion.py`, D-88), así que no queda nada a medias.

**H2: el spinbox acepta negativos** porque la especificación de FormBuilder no define `minimo`.
- *Camino:* definir `minimo` en la especificación. Complementa H1; no sustituye, porque no cubre el camino programático.

**H3: el WIP de `wt-d05` no es integrable tal cual.** 9 ficheros, +232/−56, sin commitear ni probar; mezcla D-05 con un cambio de snapshot del inspector.
- *Camino (decisión 5):* separar en commits. Conservar la parte de D-05, revertir el cambio de snapshot salvo que se justifique. Ejecutar tests antes de integrar.

**Prueba de aceptación:** entradas −100, 0 y `"abc"` muestran aviso en el inspector; el objeto no queda `Invalid`; el documento queda como estaba antes.

### 3.2 QA-D11: cajón y puerta fuera del vano

**H1: la regla de colocación vive en `ui/`.** El commit `c3dcd6f` suma el origen de la cavidad y centra con `delta/2` dentro de `ui/coco_unified_task.py`. Funciona, pero la UI calcula geometría, contra MN-03.
- *Camino (decisión 9):* función pura en `cad/` (o `core/` si no toca FreeCAD); la UI solo la llama. Prueba sin GUI.

**H2: la puerta sigue mal.** El mensaje del commit dice "cajón y puerta", pero el diff solo toca código de cajón.
- *Comprobación:* prueba de puerta en un COCO 600 con holgura izquierda esperada, calculada a mano.

**H3: `DELTA_TELESCOPICA = 25.4` está en código** mientras los demás deltas vienen de `datos/`.
- *Camino:* mover a `datos/`. Menor, pero es de lo que alguien se olvida.

**Prueba de aceptación:** cajón y puerta centrados en el vano, con holgura calculada a mano, en un COCO de 600.

### 3.3 QA-D12: insertos huérfanos

**H1: el gancho está en `Init.py`.** `Init.py` corre antes de que existan GUI y documento.
- *Camino (decisión 7):* registrar el observador desde `commands.py` o `cad/`, con un test que compruebe el registro.

**H2 (riesgo de pérdida de datos): undo no restaura los hijos.** Si el deshacer no restaura, borrar en cascada se convierte en pérdida.
- *Comprobación:* borrar COCO, deshacer, contar insertos.
- *Camino:* cascada solo si el deshacer restaura. Si no, reparentar con aviso.

**H3: decisión de producto** entre cascada, reparentar y marcar como huérfanos. Ver decisión 7.

**Prueba de aceptación:** borrar y deshacer deja el mismo número de insertos y la misma geometría.

### 3.4 QA-D08 y B5: SIGSEGV y fallos GUI previos

**H1: es el mismo fallo que B5,** que aparece con la suite GUI completa, no con la de nivel 1.
- *Comprobación:* log completo de la suite GUI en offscreen con home aislado. Hoy no existe.
- *Camino (decisión 10):* bloqueante hasta tener log. Sin log no se cierra.

**H2: el abort viene de un widget no liberado** (B5 ya registra una excepción que sale de `main()` sin `liberar_widgets()`). Comprobar con el log.

### 3.5 Baseline: la suite no termina con resumen

**H1: el runner necesita variables de entorno que no se pasaron.** Se probó con `VDO_TEST_DIR=tests` y sigue sin `RESUMEN`.
**H2: `freecadcmd` sale al detectar un error de importación** y el runner nunca llega a ejecutar.
- *Comprobación:* leer el log completo y el código de `tools/run_tests.py`, sin ejecutar nada más hasta entender la salida.

### 3.6 QA-D10: escrituras fuera de la sandbox

**H1: la suite de pruebas escribe en el directorio de macros de FreeCAD** (`~/.local/share/FreeCAD/Macro/tests/output`) y en la configuración (`user.cfg`). Las marcas de tiempo coinciden con las ejecuciones del QA.
- *Camino (decisión 6):* borrar los artefactos de `~/.local/share/FreeCAD/Macro/tests/output` tras confirmar que son de las pruebas. Para `user.cfg`: no tocar sin ver el diff; si cambió, restaurar desde copia.
- *Prevención:* prueba que compruebe que las pruebas solo escriben en su directorio temporal.
- Conservado por decisión del usuario; no hay evidencia de que lo genere una prueba (`escritorio_l3_test.FCStd`). Nota de verificación (2026-12-27): `tests/test_smoke_l3_desk_assembly.py:199` guarda un fichero con ese nombre en un directorio temporal (`/tmp/vdo_l3_smoke_*`), no en `~/.local/share/FreeCAD/Macro/tests/output`, que no existe en HEAD.

### 3.7 Código: 113 SKIP en nivel 1

**H1: la mayoría son SKIP por falta de FreeCAD real**, que es esperable.
- *Comprobación:* clasificar cada SKIP por causa (sin FreeCAD, sin GUI, sin addon, por diseño).
- *Camino:* aceptar los que son de entorno y documentarlos; corregir los que son de código.

### 3.8 Arquitectura: documentación solapada

**H1: el solapamiento viene de planes sucesivos sin archivar** (MN-13 lo pide).
- *Camino (decisión 3):* `git mv` de los `PLAN_*`/`PROGRESO_*` superados a `docs/archivo/`; un único `ARQUITECTURA.md` vigente.

### 3.9 Métricas contradictorias

**H1: métodos de conteo distintos** (`wc -l` frente a `minimalismo.py`, distintos alcances de carpeta).
- *Camino:* `tools/auditoria/minimalismo.py` como única fuente; salida versionada; eliminar cifras escritas a mano.

### 3.10 Usuario: fallos silenciosos y NO PROBADO

**H1: la UI no tiene canal de error para el usuario** más allá de la consola.
- *Camino:* aviso en el inspector para toda entrada inválida (ver 3.1).

**H2: los casos NO PROBADO no se pueden cerrar sin pantalla**, excepto los automatizables con `QTest` y offscreen.
- *Camino:* automatizar edición por campo, deshacer por edición, cambio de marca y `Params`; la revisión visual sigue siendo humana.

### 3.11 Comprobaciones visuales de UI: niveles disponibles

Hay cuatro niveles. Cada uno cubre lo que el anterior no puede. Ninguno sustituye al ojo humano para juzgar estética.

**Nivel V1: captura de widgets offscreen (sin pantalla).**
- *Qué hace:* `QT_QPA_PLATFORM=offscreen`, construir el panel con el FormBuilder, `widget.grab().save(ruta.png)`. Yo puedo leer el PNG con la herramienta de imágenes y describir lo que veo.
- *Qué detecta:* campos vacíos, texto cortado, solapamientos, etiquetas desalineadas (por geometría de widgets), sufijos ausentes.
- *Límites:* sin estilo de la ventana principal de FreeCAD; las fuentes y el DPI pueden diferir del escritorio real.
- *Comprobación automática complementaria:* huella de píxeles frente a un golden aprobado (ya existe el patrón en `test_huella_pixeles_coincide_con_golden`, D-08 falla hoy; hay que arreglar antes).

**Nivel V2: FreeCAD completo en pantalla virtual (Xvfb).**
- *Qué hace:* arrancar FreeCAD con GUI en un servidor X virtual (`Xvfb`), abrir el workbench, invocar el comando y capturar la ventana completa (`import -window root` o `xwd` + conversión). Permite ver el estilo real de la ventana principal y los paneles acoplados.
- *Qué requiere:* instalar `xvfb` y una herramienta de captura. Es un cambio de entorno; se pide permiso antes de instalar.
- *Límites:* renderizado de Coin3D en software; algunas animaciones y el compositor no se reproducen igual.

**Nivel V3: escritorio real con control de pantalla (habilidad `computer-use`).**
- *Qué hace:* ver y controlar la pantalla del usuario: abrir FreeCAD de verdad, hacer clic, escribir valores y capturar. Es lo más parecido a una revisión manual.
- *Qué requiere:* cargar la habilidad `computer-use` antes del primer paso y confirmar que el entorno lo permite. No está comprobado en esta sesión. Cada sesión de control de pantalla debe autorizarse.
- *Riesgo:* actúa sobre la sesión gráfica del usuario. Las acciones que modifiquen documentos reales se hacen solo sobre el documento de prueba `~/VDO_pruebas/`.

**Nivel V4: revisión humana (tú).**
- *Qué hace:* la lista de `docs/REVISION_VISUAL.md`, panel por panel.
- *Qué aporta:* juicio de estilo, legibilidad y utilidad real. Es el único nivel que cuenta para la nota de usuario por sí solo.

**Protocolo recomendado:**
1. Cada panel cambiado pasa V1 antes de pedir revisión.
2. Las capturas V1 aprobadas por el usuario se guardan como golden de referencia (`tests/golden/ui/`), con su fecha y commit.
3. V2 o V3 se usan para cambios que tocan la ventana principal o el acoplamiento de paneles.
4. V4 cierra cada panel. Ningún panel se considera aprobado solo con V1 o V2.

**Decisión necesaria:** autorizar V2 (instalar `xvfb`) y V3 (uso de `computer-use` sobre la sesión gráfica, con el documento de prueba como único objetivo). Sin esa autorización solo se hace V1 y V4.

---

## 4. Plan por fases

Cada fase tiene criterio de salida. No se pasa a la siguiente sin cumplirlo.

**Fase 0 — Higiene y decisiones** (aprobadas en la sección 5)
- Corregir la referencia de rama en el informe.
- Renombrar IDs a `QA-*`.
- Resolver el WIP de `wt-d05` (decisión 5).
- Auditar QA-D10 (decisión 6).
- *Salida:* `git status` limpio en ramas de trabajo; un solo registro de defectos.

**Fase 1 — Base verificable y defectos de pérdida de datos**
- Diagnosticar el baseline (3.5) hasta obtener `RESUMEN`.
- Clasificar SKIP (3.7).
- D-12 con prueba de undo (3.3).
- D-05 con prueba de aviso (3.1).
- *Salida:* nivel 1 y nivel 2 con `fallos=0`; D-12 y D-05 con prueba que falla antes y pasa después.

**Fase 2 — Arquitectura y diagnóstico**
- D-11 a `cad/` con prueba de puerta (3.2).
- Hook de borrado fuera de `Init.py` (3.3).
- Regla "ui no calcula geometría" en `test_arquitectura` (3.2).
- SIGSEGV con log (3.4).
- *Salida:* `test_arquitectura` y `ciclos.py` en verde; log del SIGSEGV con causa, o motivo documentado si no se reproduce.

**Fase 3 — Automatización GUI y muebles de referencia**
- Pruebas offscreen de deshacer, Params, cambio de marca y edición por campo (3.10).
- Tres muebles de referencia con cálculo manual previo.
- *Salida:* casos NO PROBADO en OK o con motivo aceptado; tres muebles de extremo a extremo.

**Fase 4 — Revisión humana** (tú)
- Revisión visual de cada panel con `REVISION_VISUAL.md`, con capturas.
- *Salida:* aprobación por panel registrada; fusión a `main` solo después.

**Fase 5 — Consolidación**
- Documentación única, archivo de lo superado (3.8).
- Métricas con una sola fuente (3.9).
- *Salida:* ningún documento contradice al código; cada cifra es reproducible.

---

## 5. Decisiones registradas

Todas aprobadas por el usuario el 2026-12-27, salvo que se indique.

| # | Decisión | Estado |
|---|---|---|
| 1 | ERP y nesting se **congelan**: sin funciones nuevas hasta cerrar el núcleo. El código se conserva y se documenta como opcional. | Aprobada |
| 2 | Se **acepta** el +6,6 % de líneas. La reducción solo se hace eliminando duplicación real, con su prueba. | Aprobada |
| 3 | Documentos antiguos: **archivar** con `git mv` a `docs/archivo/`. Un único `ARQUITECTURA.md` vigente. | Aprobada |
| 4 | Revisión visual **después** de corregir D-12, D-05 y D-11. Fusión a `main` solo tras aprobación por panel. | Aprobada |
| 5 | WIP de `wt-d05`: separar en commits. Conservar D-05; revertir el cambio de snapshot salvo justificación. | Aprobada |
| 6 | QA-D10: borrar artefactos de `~/.local/share/FreeCAD/Macro/tests/output` tras confirmar que son de las pruebas. `user.cfg`: no tocar sin ver el diff; si cambió, restaurar desde copia. | Aprobada |
| 7 | D-12: cascada **solo** si el undo restaura los hijos; si no, reparentar con aviso. | Aprobada |
| 8 | D-05: validar en `core`, aviso en el inspector, y `minimo` en el spinbox. | Aprobada |
| 9 | D-11: colocación a `cad/` como función pura, con prueba de puerta. | Aprobada |
| 10 | SIGSEGV (B5 / QA-D08): **bloqueante** hasta tener log. | Aprobada |
| 11 | IDs del QA renombrados a `QA-*`. | Aprobada |
| 12 | Suite GUI en offscreen con home aislado (`/tmp`) para el baseline. | Aprobada |

**Decisión 10 (SIGSEGV). Estado de cierre:** no reproducido en 25 ejecuciones de suite (17 principales y 8 concurrentes con carga); el ReferenceError de QA-D23 se trata como causa candidata y se corrige en la ola 1. Referencia: `/tmp/vdo_plan/decisiones/SEGV/causa.md` (fuera del repo).

**Estado de la decisión 8 (`minimo`): Enmendada.** El rango de FormBuilder se amplió (mínimo −5000 en cabecera y −3000 en panel) porque un mínimo > 0 impide que −100 llegue a core. El usuario aprueba la enmienda el día de cierre (ver ESTADO).

**Pendiente de decisión del usuario:** ninguna en este momento.

---

## 6. Criterios de salida del plan

- Nivel 1 y nivel 2 con `fallos=0`, SKIP clasificados.
- Cero defectos abiertos en el registro `QA-*`, o con motivo aceptado por el usuario.
- `test_arquitectura` y `ciclos.py` en verde, con la regla de geometría en `ui/`.
- Tres muebles de referencia de extremo a extremo.
- Revisión visual aprobada por panel, registrada.
- Nota de referencia recalculada con las mismas dimensiones de este documento.

Estado del criterio de salida del plan (2026-12-27): ningún criterio marcado como cumplido. Registro `QA-*` (§2, tras decisiones del usuario): 10 ABIERTO, 1 PARCIAL, 5 CERRADO, 1 MOTIVO ACEPTADO (17 filas); 5 filas con decisión pendiente del usuario. Decisiones del usuario: A cerrada, B pendiente, C cerrada, D cerrada con material pendiente. Nivel 2: suite GUI en `902b8f8` con RESUMEN ejecutados=421 fallos=0 errores=0 skip=26 (`docs/NO_PROBADO_FASE3.md`; QA-D13 y QA-D14 cerrados). Muebles de referencia: `test_muebles_referencia` 8/8 OK; D-13 y D-14 cerrados (`docs/MUEBLES_REFERENCIA.md`). Revisión visual: ningún panel aprobado (`docs/REVISION_VISUAL_PREPARADA.md`). `test_arquitectura` con 16 excepciones congeladas (QA-D22). Baseline: no verificado en esta tarea.

---

## 7. Lo que no está resuelto

- Causa del baseline sin `RESUMEN` (3.5).
- Log del SIGSEGV (3.4).
- Si la puerta está bien tras D-11 (3.2, H2).
- Si el deshacer restaura los hijos tras D-12 (3.3, H2).
- Por qué `ui/` tiene 13.461 o 14.374 líneas según la fuente.
- Medición actual (2026-12-27, sin decidir cuál cifra es la correcta): `wc -l freecad/vdo/ui/*.py` (desde la raíz del repo `minimalismo-ui`) = **13469** líneas en total. Sin subcarpetas con `.py`.
