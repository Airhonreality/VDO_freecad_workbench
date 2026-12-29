# Plan de desarrollo de VDO (consolidado)

Estado de referencia: 2026-12-29. Rama de trabajo `qa/er01-2026-12-27` (limpia, último commit `3abc300`). Rama con los cambios nocturnos sin revisar `wip/noche-2026-12-28` (`8522fe0`), solo referencia.

## Objetivo

1. Cerrar el ciclo de la sesión nocturna: conservar lo que sirve, desechar lo que no, y dejar el repositorio limpio.
2. Fijar el proceso de desarrollo que funcionó (ciclo U/C, arnés de UI, atribución por capa, registro de decisiones).
3. Empezar el siguiente ciclo con carpintería como base: reglas ejecutables de módulo, luego listones, luego medición de UX.

## Reglas de ejecución

- El orquestador no hace trabajo técnico pesado. Lo hacen subagentes con un encargo cerrado: rol, archivos de entrada, salida esperada, límite de líneas en la respuesta.
- Ninguna acción destructiva sin revisión humana. Lo que se elimina primero se mueve a cuarentena, con manifiesto.
- Ningún `git push`, ningún `sudo`, ningún proceso ajeno se mata. Los commits van por nombre de archivo.
- Ninguna cifra sin comando o ruta que la reproduzca. Ningún "verificado" sin captura de FreeCAD real.

## Fases

### F0. Congelar (hecho)
- No hay directores activos. Rama de QA limpia. Cambios nocturnos en la rama WIP.
- Copia de seguridad previa en `~/.local/share/vdo-ui/respaldo-20261228-1515/`. Su contenido ya está en la rama WIP; puede pasar a cuarentena.

### F1. Minería objetiva (subagente M, solo lectura)
- Entrada: transcript de la sesión del director `dba7e1f7-ee3f-4a6f-98a4-fa5b5737012b.jsonl` en `~/.claude/projects/-home-javi-Proyectos-VDO-minimalismo/`.
- Salida: `~/.local/share/vdo-ui/proceso/METRICAS_PROCESO.md (fuera del repositorio)` (llamadas por herramienta y ronda, rondas sin avance, reintentos, archivos leídos más de tres veces, tokens y tiempo por fase si el transcript lo permite).

### F2. Inventario y cuarentena (subagentes I y Q)
- I (solo lectura): inventario de todo lo generado fuera del repositorio por el trabajo de QA: escritorio (versiones `ER01_referencia*.FCStd`, carpetas de referencia), `~/.local/share/vdo-ui/`, `~/.local/state/vdo-qa/`, `~/.local/state/vdo-pipeline/`, `~/.local/bin/vdo-*`, `~/.config/systemd/user/vdo-*`, `/tmp/vdo_qa*`, `/tmp/captura_prueba.*`, `~/.claude/plans/`. Cada elemento con tamaño, fecha, origen y una recomendación: conservar, cuarentena o eliminar. Salida: `INVENTARIO.md` fuera del repositorio.
- Q (aplicación): mover a `~/.local/share/vdo-ui/cuarentena/2026-12-29/` lo marcado como cuarentena, con manifiesto de origen y destino. Nada se borra en esta fase. Lo que sea del usuario (escritorio, perfil real de FreeCAD) no se toca sin lista aprobada.
- Eliminación definitiva: solo después de que el usuario apruebe la lista de cuarentena.

### F3. Entrevista de cierre (subagente E, solo lectura)
- Requisito: F1 completa. Se contrasta cada respuesta con METRICAS_PROCESO.md.
- Ocho preguntas concretas, con evidencia obligatoria: ronda más costosa, cambios revertidos y motivo, invariantes no comprobadas, información que faltó del arnés o de la app, prompts de subagente que funcionaron o fallaron.
- Salida: `~/.local/share/vdo-ui/entrevista-director.md (fuera del repositorio)`, solo con respuestas verificadas.

### F4. Limpieza documental del repositorio (subagente D: propuesta, luego aplicación)
- D propone: qué documentos se conservan, cuáles se mueven fuera, cuáles se fusionan. Criterio: cada documento responde a una pregunta concreta. Salida: `~/.local/share/vdo-ui/proceso/PROPUESTA_DOCS.md (fuera del repositorio)`.
- Aplicación solo después de la aprobación del usuario, por commits con nombres de archivo.

### F5. Proceso documentado (subagente P, tras F3 y F4)
- `docs/desarrollo/PROCESO.md`: ciclo de trabajo, roles, puertas y presupuesto de rondas.
- `docs/desarrollo/PRUEBAS_UI.md`: protocolo P0 a P5, cómo se ejecuta el arnés, qué cuenta como verificado.
- `docs/desarrollo/DECISIONES.md`: tabla con ID, estado (aprobada o pendiente) y motivo.
- Mover el arnés de `~/.local/share/vdo-ui/harness.sh` a `tools/ui/` con su README, para que el método esté versionado.
- Entradas del siguiente ciclo en `docs/desarrollo/entradas/`: el `.FCStd` final de ER-01 (r37) y su informe, si el tamaño lo permite.

### F6. Siguiente ciclo (decisiones pendientes del usuario)
1. Carpintería: definir con el usuario un conjunto de invariantes ejecutables de módulo: sin interferencias por encima de tolerancia, fabricabilidad, luz de balda frente a espesor, holguras, lista de corte coherente. Se aplican como compuerta en cada edición, no como prueba puntual.
2. Patrón de listones: generador parametrizado (ancho, cantidad o espaciado, modo de llenado), probado con las reglas del punto 1.
3. Línea base de UX: solo medir (clics, cambios de modo, diálogos modales, deshacer) en un flujo real. Sin rediseño hasta tener la línea base.
4. Decidir si el `.FCStd` debe abrirse sin el workbench VDO. Hoy 34 módulos pierden su función sin él (propiedad Proxy).

## Decisiones pendientes del usuario

1. Aprobar la lista de cuarentena de F2 antes de cualquier eliminación.
2. Aprobar la propuesta de documentos de F4.
3. S6 (fresado 4×6×8 mm), S7 (baldas en 800 y 400 mm) y D-49 (volumen de 2.6 M mm³): confirmar, corregir o descartar.
4. Resolución y ancho de dock habituales.
5. Si el `.FCStd` debe ser autocontenido.
6. Sudo: el temporizador de sistema `vdo-qa-despertar.timer` sigue programado. Hay que desactivarlo con `sudo systemctl disable --now vdo-qa-despertar.timer` si ya no se necesita.

## Riesgos conocidos

- Los cambios del director nocturno no están revisados. Solo se incorporan por partes, con causa raíz y prueba.
- Las medidas S6, S7 y D-49 son supuestos, no datos de la imagen.
- La validación de la GUI se hizo con un dock de 515 px. El ancho real es desconocido.

---

## Deuda y defectos abiertos (fusión de DEUDA_TECNICA, PLAN_CORRECCION_PUNTUACION y PENDIENTES_HUMANO)

Solo lo que sigue abierto. Lo resuelto está en `DECISIONES.md` con su ID.

### Defectos

| ID | Estado | Qué falta | Decisión |
|---|---|---|---|
| B5 / QA-D08 | Abierto | SIGSEGV intermitente al cerrar la suite de nivel 2. No reproducido en 25 ejecuciones. | PC-10: bloqueante hasta tener log real. Pendiente aceptar el motivo o pedir campaña más larga. |
| QA-D05 | Cerrado con reserva | `"abc"` no muestra aviso en el espesor de la cabecera (`spin_e`); el rango -100/0 sigue igual. | Pendiente de prueba. |
| QA-D10 | Parcial | Escrituras fuera de la sandbox: queda una duda en `tests/test_smoke_l3_desk_assembly.py` (línea 199). `user.cfg` no se toca sin ver el diff. | PC-06. |
| QA-D13 | Cerrado en código; oráculos sin aprobación explícita | Fachada de cajón en z=0. Los oráculos cambian solo z (0.0 a 2.0). | Confirmar la aprobación de los oráculos. |
| QA-D22 | Deuda aceptada | 11 excepciones de lógica de dominio en `ui/` congeladas. | Aceptada como recomendación R; no se mueve a `core/` en este ciclo. |
| Baseline | Sin resultado | La suite GUI en offscreen sale con código 0 y sin `RESUMEN`. Causa sin diagnosticar. | Diagnóstico pendiente. |
| P-06 / B7a | Abierto | `rotacion_z` duplicado en `core/helpers.py` y `cad/propiedades.py`. Se elimina en M5. | DECISIONES P-06. |
| B7b | Por verificar | Cargador de `ANCLAJES` duplicado en `core/module_props.py` y `cad/propiedades.py` (D-10). | Verificar y resolver. |
| Incidente de configuración (runner, fase 1) | Abierto | `system.cfg` sin verificar (no hay copia de referencia). El enlace del workbench `~/.local/share/FreeCAD/v26-3/Mod/VDO` apunta a `VDO_freecad_workbench`, no a este repo. La causa (runner sin HOME aislado) está cubierta por QA-D21. | Repuntar el enlace es decisión del usuario. |
| P-10 | Abierto | Golden nuevo de `nesting_presets` (el módulo carga desde D-99; falta el golden). | DECISIONES P-10. |

### Calidad y estilo

| ID | Estado | Qué falta |
|---|---|---|
| D1 | Abierto (MN-07) | Colores hex fuera de `ui/tema_*.py` en SVG, HTML y `QColor`: la medición de 2026-11-06 da 0 en `ui/`, pero la regla completa de MN-07 no se ha verificado. |
| C3 | Decisión del usuario | `tools/auditoria/verificar.py` congelado y con 9 errores de Ruff; el usuario decide si se levanta el veto. |
| A4 | Informativo | El plan cita 518 líneas de `app/`; la base medida tiene 941. La diferencia no está explicada. |

### Verificación visual y entrega

| ID | Estado | Qué falta |
|---|---|---|
| I1 | Pendiente del usuario | Revisión visual en FreeCAD de los paneles cambiados (D-40, D-70 a D-75, icono de D-76). Ver `PRUEBAS_UI.md`. |
| PH-02 | Pendiente | `dist/VDO-1.1.0.zip` no existe en `dist/`. Regenerar con `tools/build_zip.py` al preparar la instalación. |
| PH-06 | Pendiente | Merge de `minimalismo/noche-20261102`; decidir después de la revisión visual. |
| Nivel 3 | Pendiente | Revisión visual de paneles (PRUEBAS_UI §4). |

### Decisiones que espera el usuario

1. Aceptar o rechazar la reserva de QA-D05 y el motivo documentado del SIGSEGV (PC-10).
2. Confirmar los oráculos de QA-D13.
3. Decidir si se levanta el veto sobre `verificar.py` (C3).
4. Decidir si se migran los documentos de la ronda 1 con "Oculta Blum Tandem" (DG-10).
5. Fijar el supuesto sobre el CSV antiguo del optimizador (DG-18).
6. Decidir la mitigación de DG-14 (valor por defecto del alto de caja).
7. Aprobar la lista de eliminaciones y fusiones de la limpieza documental.
