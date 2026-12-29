# Registro de decisiones de VDO

Tabla única de decisiones. Fusiona los registros de decisiones de la fase de minimalismo, de la ronda de QA del director, los pendientes del usuario y las decisiones del plan de corrección. Esos documentos se retiraron en la limpieza documental; su texto íntegro está en el tag `docs-antes-limpieza-2026-12-29`.

**Estado:**
- **Aprobada:** decidida por el usuario o por delegación explícita.
- **Aplicada:** aprobada y ya reflejada en el código.
- **Pendiente:** espera decisión o acción del usuario.
- **Abierta:** aprobada, pero con trabajo técnico sin hacer.
- **Retirada:** ya no aplica.

Las decisiones delegadas son revertibles. Si el usuario no las acepta, se cambian antes del commit que las aplica.

---

## 1. Decisiones de la fase de minimalismo (P-xx)

| ID | Tema | Decisión | Estado | Motivo |
|---|---|---|---|---|
| P-04 | Cambios de tests de otra sesión (`os._exit` a `sys.exit` en dos tests) | No se tocan ni se commitean. | Pendiente (confirmar si se descartan o se conservan) | No son del plan; revertirlos destruiría trabajo ajeno y commitearlos mezclaría cambios sin verificar. |
| P-05 | Goldens sustituidos (`creacion_modulos`, `coco_spaces`, `puerta_despiece`) | Aprobados por delegación. | Aprobada | Reproducidos con 0 diferencias. Los volúmenes antiguos son iguales; `make_cajon` cambia solo por redondeo. |
| P-06 | Ubicación de `rotacion_z` | Única definición en `cad/propiedades.py`. | Abierta: la copia de `core/helpers.py` se elimina en M5 | Devuelve `App.Rotation`, es escritura de plataforma. Quitar la copia antes dejaría `core` sin función. |
| P-07 | `ESQUINAS` y `TIPOS_ENCUENTRO` | Se unifican solo los duplicados exactos. El `TIPOS_ENCUENTRO` del chasis no se toca. | Aprobada (parcial) | El del chasis tiene valores distintos; renombrarlo cambia lo que se muestra y se guarda. Pendiente: comprobar si se persiste en propiedades. |
| P-08 | Ciclo `core` a `cad` | Paso 1 (M2): quitar el re-export de `core/vdo_module_props.py`. Paso 2 (M5): sustituir los `forma_ref` de `core` y las llamadas a `add_common_props` dentro de `execute` por planes de datos. | Paso 1 aplicado; paso 2 abierto | Sin shim ni excepción en el test: la excepción esconde la violación. |
| P-09 | Sin definir | Retirada del alcance. | Retirada | No hay definición en el repositorio ni en el encargo. |
| P-10 | Golden de `nesting_presets` | Sin golden de origen (N/A justificado). | Abierta: golden nuevo antes de M5 | `core/nesting_presets.py` no carga en el origen (`ParamGet` sin `FreeCAD`). Hay que arreglar la carga y generar un golden marcado como nuevo. |

---
## 2. Decisiones de la fase de minimalismo, sesión del 2026-11-03

| ID | Tema | Decisión | Estado | Motivo |
|---|---|---|---|---|
| D-11 | Locale decimal (`es_CO`) en hojas de `Params` | Aprobada por el usuario. | Aprobada; golden `guardian.json` pendiente de regenerar | FreeCAD lee `0.4` como `0` en `es_CO`. |
| D-12 | Ciclo `cad.colocacion` a `cad.propiedades` | `aplicar_rotacion` se mueve a `cad/colocacion.py`. | Aplicada | Elimina el ciclo dentro de `cad`. |
| D-13 | Forma de escribir números en hojas | Mantener `=N/D` con redondeo a 10 decimales y error si supera 2^53. | Decidida; aplicación pendiente de verificar | Es la única escritura independiente del locale. Acepta que la celda muestre `=2 / 5`. |
| D-14 | Regenerar golden `guardian.json` | Se regenera si el diff toca solo `canto_fino`. | Decidida; condicionada al diff | La lectura de vuelta da el mismo valor en ambos locales. |
| D-15 | Documentos guardados con `0` por el locale | No se corrigen automáticamente. | Pendiente de revisión manual por el usuario | No hay forma segura de adivinar el valor original. |
| D-16 | Literales de dominio | Constantes en `datos/valores.py`; los JSON conservan literales. | Aplicada | `minimalismo_final` registra 0 hallazgos. |
| D-17 | `MODULE_SPECS` | Se mueve a `datos/modulos.json`; `core/module_specs.py` conserva las funciones. | Aplicada | Es un dato puro, MN-04. |
| D-18 | Estado de módulo de solo lectura | Constantes de solo lectura (`MappingProxyType` o tuplas) no cuentan como estado mutable. | Decidida; aplicación pendiente de verificar | MN-08 prohíbe estado mutable, no datos de solo lectura. |
| H-21 | Ruta del catálogo de herrajes | Una sola ruta, `CATALOGO_PATH` en `core/hardware_hub.py`. | Aplicada | Corrige un defecto: el gestor leía y guardaba en una ruta inexistente. |
| H-23 | `LUCIDE_ICONS` | Una tabla de 19 claves en `ui/tema_*.py`; `inglete_45` toma la versión del chasis. | Aplicada; verificación visual pendiente | Las dos tablas solo compartían una clave, con SVG distinto. |
| H-24 | Caché de iconos y logger | No se unifican. | Aplicada (no unificar) | No son hechos de dominio. |
| P-07 (aplicación) | Tablas idénticas | Duplicados exactos sustituidos por importación. | Aplicada | Tablas idénticas: de 2 a 0. |

### 2.1 Pendientes que se reflejan en la tabla

- Regenerar `tests/golden/guardian.json` (D-14). Sin ello, `test_goldens.test_guardian` queda en rojo con causa documentada.
- Revisar a mano los documentos guardados con `0` (D-15).
- Verificación visual (nivel 3) del icono `inglete_45` del box controller (H-23).
- P-04: los dos tests con `os._exit` cambiado a `sys.exit` siguen sin commitear. No son de este plan.
- Literales de dominio y `MODULE_SPECS` (H-22): `MODULE_SPECS` ya está en JSON (D-17).

### 2.2 Reglas de consulta

Solo se consulta al usuario ante borrado de datos del usuario, cambios fuera del repositorio o conflicto con otra sesión activa. El resto se decide, se registra y se avisa.

---

## 3. Decisiones de la fase de minimalismo, olas 1 a 8 y arreglos de la ejecución

| ID | Tema | Decisión | Estado | Motivo |
|---|---|---|---|---|
| D-19 | Alcance del gate de literales | Cubre el paquete de primer nivel, no `tools/` ni `tests/`. | Aplicada | D-16 exige cero literales en el paquete; `tools/` y `tests/` los usan a propósito. |
| D-20 | Alias `APERTURA_DESCUENTO_ALTO` | Se elimina. | Aplicada | Sin usos externos. |
| D-21 | `generar_tiras_perimetrales` como tabla de lados y reglas | Se reescribe con equivalencia exacta. | Aplicada; el gate "ramas baja en 1" no se cumple y se acepta | El criterio real es comportamiento congelado, no la cifra de ramas. |
| D-22 | Stubs de `app/` | Se eliminan `exportar_lista_corte.py` y `recargar_catalogo.py`. | Aplicada | MN-01 elimina `app/`. La regla R4 de `verificar.py` (congelado) queda en fallo por diseño. |
| ADR-005 | Segfault al cerrar el intérprete con widgets vivos | `qapplication()` único; `liberar_widgets()` con Python vivo; salida con `sys.exit`. | Aplicada | Causa real: `deleteLater` sin bucle de eventos. La versión con `atexit` no corría bajo `freecadcmd`. |
| ADR-005 (validación) | `VDO_TEST_OUT` inválido provocaba abort | Validación temprana con código 2 y `liberar_widgets()` en `finally`. | Aplicada | Cubierta por `tests/test_runner_salida.py`. |
| U-01 a U-03 | Tres ciclos dentro de `ui/` | Requieren mover lógica entre módulos de UI. | Abierta (deuda) | Fuera del alcance de las decisiones anteriores; ver `PLAN.md`. |

---

## 4. Decisiones de la fase de minimalismo, olas 8 a 58

| ID | Tema | Decisión | Estado | Motivo |
|---|---|---|---|---|
| D-23 | DTO de `app/` | Pasan a `core/dto.py`. | Aplicada | Dataclasses inmutables; MN-03. |
| D-24 | Módulo de creación | `vdo_creacion.py` y `crear_*.py` se unen en `creacion.py`. | Aplicada | Juntos con `commands.py` superarían 400 líneas. |
| D-25 | `test_app_no_importa_ui` sin `app/` | La regla se cumple si `app/` no existe. | Aplicada | MN-01 elimina `app/`. |
| D-26 | Mover clases Feature y `make_*` de `core/` a `cad/` | Bloqueada y revertida. | Pendiente de decisión del usuario | Nivel 2 dio fallos nuevos. Opciones: aprobar el cambio de rutas `factory` con la regeneración de `module_specs.json`, o mantener la arista como deuda. |
| D-27 | `vdo_coco_spaces`, `vdo_coco_core`, `vdo_panel_core` | No se mueven. | Aplicada | `forma_ref` cambia el contrato de goldens y tests. |
| D-28 | Rutas `factory` y golden `module_specs.json` | Regenerados. | Aplicada | El usuario confirmó que no hay documentos VDO que conservar. |
| D-29 | Última arista `core` a `cad` (`coco_spaces`) | Bloqueada y revertida. | Pendiente de rehacer | Nivel 2 con el cambio: solo fallan los tests de arquitectura. |
| D-30 | Clasificación del golden `coco_spaces` | Necesita formas OCC reales: se corrige la clasificación del test. | Aplicada | El skip previo era accidental. |
| D-31 | `ui/` importa `core` y `cad` | Se alinea la prueba con MN-03. Las escrituras de `ui/` en FreeCAD pasan a `cad/`. | Aplicada | El plan vinculante permite esa dirección. |
| D-32 | Escrituras residuales de `ui/` en FreeCAD | Se mueven a `cad/`, un commit por archivo. | Aplicada | `test_ui_no_escritura_freecad` fallaba por escrituras reales. |
| D-33 | `_tiene_escritura_freecad` en `test_arquitectura` | Se mantiene la regla amplia. | Aplicada | Marca lecturas también; se acepta por ser más estricta. |
| D-34 a D-36 | Partir `cad`, `layout` y despiece de cajón por concepto | Sin reexportaciones (P6). | Aplicadas | Un concepto por archivo. |
| D-39 | `cad/coco` | `CocoFeature` se queda en `cad/coco.py`; cortes y geometría a módulos por concepto. | Aplicada | Sin reexportación. |
| D-40 a D-52 | Partir módulos de `ui/` y `core/` por concepto (widgets COCO, box, chassis, reengrose, optimizador, espacios, cajón, puerta, hardware) | Mixins por concepto; sin cambios de código. | Aplicadas; verificación visual pendiente | El nivel 3 de cada panel está en `PRUEBAS_UI.md`. |
| D-42 | Bloque `QT_QPA_PLATFORM` | Pasa a `freecad/vdo/__init__.py`. | Aplicada | Debe ejecutarse antes de cualquier import Qt. |
| D-53 a D-58 | Dividir funciones largas en bloques (`calcular_despiece`, `planificar_divisiones_matriz`, `PuertaFeature.execute`, etc.) | Sin cambiar valores ni orden. | Aplicadas | Límite de P5 (60 líneas por función). La equivalencia se verifica con goldens y snapshots; en puerta, con FreeCAD real (D-56). |

---

## 5. Decisiones de la fase de minimalismo, olas 59 a 91

| ID | Tema | Decisión | Estado | Motivo |
|---|---|---|---|---|
| D-59 a D-67 | Partir funciones de `ui/` de más de 60 líneas por extracción literal | Verificadas con AST. | Aplicadas; verificación visual pendiente | Límite de P5. |
| D-62 | Cierre de excepciones de D-59 y D-61 | CSS de `chassis_estilos` a constante de módulo, texto idéntico. | Aplicada | Verificador AST ampliado. |
| D-68 | `classify_object` | Tabla de despacho. | Aplicada | Equivalencia exacta sobre tipos de proxy. |
| D-69 | Error previo: `fila=` duplicado en `chk_trasera` | Se quita el duplicado; intención igual. | Aplicada | Impedía construir el panel de zócalo desde `23d69a9`. |
| D-70 | Constructor genérico de formularios | Se usa `FormBuilder`; no se duplica. | Aplicada | MN-08. |
| D-71 a D-75 | Paneles de paneles, puerta, cajón y COCO migrados a especificación | Árbol de widgets idéntico; COCO solo en campos simples, rotación y pestañas. | Aplicadas (COCO parcial); visual pendiente | MN-08. El resto del panel COCO sigue a mano. |
| D-76 | `setStyleSheet` de `ui/` | Movidos a `ui/tema.py` (`aplicar_estilo`). | Aplicada (con cuatro hojas locales, ver `ARQUITECTURA.md` §5) | MN-07. |
| D-77 | Renombrado `vdo_*` a nombre sin prefijo (MN-09) | 65 archivos con `git mv`. | Aplicada | El prefijo repite el nombre del paquete. |
| D-78 y D-79 | Excepciones que tragan errores | Se registran en la consola sin cambiar el flujo. `core/` usa `logging`. | Aplicadas | P7: el flujo no cambia. |
| D-80 y D-81 | Ruff a cero en `freecad/`, `tests/`, `tools/` | Excepciones con `noqa` y motivo en la línea. `os._exit` a `sys.exit` en los tests. | Aplicadas | Cambios pendientes de una sesión anterior, confirmados por el usuario. |
| D-82 | Congelar `verificar.py` en reglas | Solo se corrige estilo, sin cambiar lógica ni reglas. | Aplicada | Decisión del director. Mypy queda fuera de esta regla. |
| D-83 a D-85 | `mypy --strict` en `core/` y `cad/` a cero | Solo anotaciones, sin cambio de comportamiento. Total: 1240 a 0. | Aplicadas | MN-10. |
| D-86 | Archivos y funciones que superaron límites tras anotar | Movimiento literal a módulos hermanos. | Aplicada | P5. |
| D-87 | Accept con la opción por defecto | Cambio de comportamiento intencional; prueba `test_cajon_montaje_defecto`. | Aplicada | Primer defecto preexistente corregido. |
| D-88 | Guardado atómico en `accept` de zócalo, panel, puerta, cajón y COCO | `cad/transaccion.py`; restauración en el camino de error. | Aplicada, con límite | En panel y COCO, algunas validaciones siguen tras la escritura y se cubren con la restauración. |
| D-89 | Zócalo de volumen 0 (B3) | Artefacto de prueba; sin cambio de código. | Aplicada (sin cambio) | Con los valores de referencia el volumen es correcto. |
| D-90 | SIGSEGV al cerrar el nivel 2 | No reproducido tras `0521803`; sin cambio de código. | Aplicada; vigilar | Veinte ejecuciones seguidas sin fallo. |
| D-91 | Código muerto de F5 | Se elimina: 71 funciones y métodos, 4 clases, 19 constantes y 3 módulos. | Aplicada | Sin usos. |

---

## 6. Decisiones de la fase de minimalismo, olas 92 a 109

| ID | Tema | Decisión | Estado | Motivo |
|---|---|---|---|---|
| D-92 y D-93 | Duplicación consolidada (una definición, el resto llama) | Detector AST de casi-duplicados. | Aplicadas | Reducción de duplicación sin cambio de valores. |
| D-94 | Revisión de 13 pares de casi-duplicados y colores fuera de tema | 11 pares unificados; 2 no unificados por diferencia real. 249 literales de color a `ui/tema`. | Aplicada | MN-07. Verificación por equivalencia AST en 15 ficheros. |
| D-95 | Ahorro posible con `FormBuilder` | Solo medición, sin cambio de código. | Aplicada (informativa) | Su detalle está fuera del repositorio. |
| D-96 | Registro de deuda corregido con mediciones | Cambios en `DEUDA_TECNICA.md` (ahora en `PLAN.md`). | Aplicada | Cifras medidas. |
| D-97 | Duplicados B7a y B7b | Una definición cada uno. | Aplicada | Duplicados. |
| D-98 | Catálogo y manifiesto en `core/` | Movidos a `datos/` sin prefijo. | Aplicada | MN-04 y MN-09. |
| D-99 | Golden de `nesting_presets` (P-10) | Pasa de N/A a golden nuevo, no de origen. | Aplicada | El módulo no cargaba en el origen. |
| D-100 | Escrituras de `nesting_presets` al importar | Se quita la llamada de nivel de módulo; la inicialización se hace al abrir el diálogo. | Aplicada | Defecto D4: un import escribía presets en las preferencias. Prueba de regresión incluida. |
| D-101 | Logs del paquete sin llegar a la consola de FreeCAD | Handler sobre el logger `freecad.vdo`. | Aplicada | Límite: INFO solo sale si el nivel del logger lo permite. |
| D-102 | Ciclos de `ui/` U-01 y U-02 | Símbolos de exportación movidos a `cad/lista_corte.py`. | Aplicada | U-02 ya no existía tras D-91. |
| D-103 | Ciclo de `ui/` U-03 | `VDOViewProviderBase` y los ViewProvider de cajón y puerta a `ui/view_provider_base.py`. | Aplicada | Cerraba un ciclo con `drag_handles`. Sin reexportación (P6). |
| D-104 | Caída al importar (B5) | No reproducida. | Aplicada (sin cambio) | Vigilar; si reaparece, reabrir con su log. |
| D-105 | `noqa` del paquete | Causas resueltas: de 167 a 0. | Aplicada | Constantes de interfaz en `ui/tema_*.py`; funciones divididas; E402 reordenado. |
| D-106 | `ui/tema.py` (465 líneas) | Partido por concepto, sin reexportaciones. | Aplicada | P6 y P5. |
| D-107 | Ruff en la raíz y reglas de tema | Ruff a cero; se quitan reexportaciones (P6); un test se elimina porque dependía de la reexportación. | Aplicada | Golden de `facade_contract` ajustado a la nueva ubicación, sin cambio de valores. |
| D-108 | Alcance cerrado (C4, J1, C5, D2) | `mypy --strict` solo en `core/` y `cad/`; el motor de despiece no se unifica; excepción de `_fallar_accept` aceptada; cuatro hojas de ventana aceptadas. | Aplicada | Decisión del director. |
| D-109 | Deuda cerrada (A1, A2, A3, G1, H1, I1) | Reducción de líneas no cumplida y cerrada; revisión visual al final; `dist/` se regenera al preparar la instalación; G1 cerrado. | Aplicada | El usuario confirmó que no hay documentos VDO que conservar. |

---

## 7. Decisiones de la fase de interfaz, olas 110 a 121

| ID | Tema | Decisión | Estado | Motivo |
|---|---|---|---|---|
| D-110 | Tokens de diseño de la UI | Tipografía, espaciados y radios en `ui/tema_tipografia.py`. | Aplicada | Un valor, un lugar. Cadenas verificadas con snapshot. |
| D-111 | Tablero de nesting a `FormBuilder` | Sin tipos nuevos en el builder. | Aplicada | Único candidato que encaja sin ampliar el builder. |
| D-112 | Medidas del box de reengrose a `FormBuilder` | Nuevo método `construir_rejilla`; snapshot regenerado solo por cambio de formato. | Aplicada | Especificación `BOX_PANEL_MEDIDES`. |
| D-113 | Algoritmo de nesting a `FormBuilder` | Especificación `NESTING_ALGORITMO`. | Aplicada | Árbol de widgets verificado con snapshot. |
| D-114 | Capacidades nuevas de `FormBuilder` (filas horizontales) | `construir_fila` y ancho fijo en botones. | Aplicada | Prepara migraciones posteriores sin alterar el árbol de widgets. |
| D-115 | Micro-cabecera del inspector a `FormBuilder` | Especificación `CABECERA_MEDIDES`. | Aplicada | Árbol verificado con snapshot. |
| D-116 | Filas verticales en `FormBuilder` | `construir_filas_verticales`. | Aplicada | Reutilizable por subdivisión e inserción. |
| D-117 | Panel de subdivisión del vano a `FormBuilder` | Especificación `PANEL_SUBDIVISION`. | Aplicada | Árbol verificado con snapshot. |
| D-118 | Botones de esquina del box | Clase C (presentación); no se migran. | Aplicada (sin cambio de código) | No son pares etiqueta-campo. |
| D-119 | Pruebas de imagen e interacción del visor 2D de COCO | Escritas primero sobre la base; huella de píxeles y clic. | Aplicada | Regla vinculante: el visor 2D no se sustituye. |
| D-120 | Formularios reactivos de COCO a `FormBuilder` | No se migran. | Aplicada (bloqueo de la regla del visor) | Forman parte de la interacción del editor de divisiones. |
| D-121 | Inspector y listas | Presentación pura (clase C); no se migran. | Aplicada; fase de interfaz cerrada | Los formularios de alto valor ya estaban migrados. |

---

## 8. Decisiones del Director General (ronda ER-01, QA de GUI)

Nota: las pruebas `tests/test_qa_*` citadas en estas decisiones solo existen en la rama `wip/noche-2026-12-28`, no en la rama de trabajo. Las referencias a `/tmp/vdo_qa/` apuntan a evidencia fuera del repositorio.

| ID | Tema | Decisión | Estado | Motivo |
|---|---|---|---|---|
| DG-01 | Permisos de ejecución del plan | Lista fijada en el lanzador; lo que no esté en ella queda bloqueado con sustituto. | Aplicada (proceso) | No pedir permisos durante la ejecución. |
| DG-02 | Sin AT-SPI | Se mide el teclado con pytest-qt. | Aplicada; limitación documentada | No hay `sudo` para instalar `pyatspi`. |
| DG-03 | Orden de fases de QA | Stop-ship primero. | Aplicada | Seguridad de datos antes que contenido. |
| DG-04 | Umbrales `[a medir]` | Se fijan en F3 con la línea base. | Aplicada; los `[a medir]` siguen abiertos | Registrado en `PRUEBAS_UI.md` §3. |
| DG-05 | Esquema canónico de vanos `"i,j"` | Una sola fuente de verdad: la que lee el constructor. El punto 2 queda revocado por DG-07. | Aplicada | Lectores normalizan; datos legados se convierten al leer. |
| DG-06 | Escritura por diferencias del panel COCO al aceptar | Solo se escribe lo que cambió; el contenido se fusiona por celda. | Aplicada | No pierde cambios del Inspector ni del panel. Las medidas siguen con DF-05 abierto. |
| DG-07 | La página Vano edita el inserto existente | Aplicar escribe los valores mostrados sobre el inserto. | Aplicada | Cumple D-M y S11. |
| DG-08 | Vocabulario de corredera y agarre del Vano | El Vano usa el vocabulario del constructor y del panel. | Aplicada | Un cajón creado desde el Vano salía telescópico por error. |
| DG-09 | Título de grupo de herrajes a 320 px | Se quita el identificador de código del título visible; el tooltip no lo contiene. | Aplicada | Recorte a 320 px. |
| DG-09b | Desviación de DG-09 | Se acepta como incumplimiento de DP-07 corregido. | Pendiente de confirmación del DG | El término era un identificador de código visible. |
| DG-10 | Documentos de la ronda 1 con "Oculta Blum Tandem" | Se aceptan sin migrar y se avisa en el informe. | Pendiente: decidir si se migran | Se construyen como telescópicos hasta reescribirse. |
| DG-11 | Pestañas de la página Vano solo preparan | "Aplicar" escribe en una sola transacción. | Aplicada | DP-09: cada edición se deshace en un paso. |
| DG-12 | Cajón como objeto propio frente a inserto de celda | Vía principal: inserto de celda. La otra avisa, sin bloquear. | Aplicada; aviso visible pendiente en GUI | H-09 y MJ-18. La altura única de 90 mm no se aplicó (ver DG-14b). |
| DG-13 | Ciclo COCO/hijo | `ParentCOCO` es el enlace canónico; `Hijos` se deriva. | Aplicada (`Hijos` almacenado como propiedad oculta) | El grafo tenía un ciclo y el recompute avisaba. |
| DG-13b | Desviación de DG-13 | `Hijos` queda como espejo oculto y almacenado. | Abierta: derivarlo en F6 | Derivarlo exige cambiar la UI y un hook de borrado no verificado. |
| DG-14 | Valor por defecto del alto de caja (DF-09) | Bloqueado: no se cambia el valor ni el golden; se mitiga con aviso visible. | Bloqueada; pendiente de decisión del DG | El golden es el oráculo de la especificación. |
| DG-14b | Aclaración tras la revisión de motor | `make_cajon` y el manifiesto vuelven a 120 mm; el inserto de celda sigue en 90 mm. | Aplicada | Ningún valor por defecto cambia en esta fase. |
| DG-15 | Pruebas de un DF abierto | Se marcan con `expectedFailure` y el ID DF-NN; se quita al corregir. | Aplicada | Sin constancia, el defecto desaparece. El runner no avisa de un `unexpectedSuccess`: limitación abierta. |
| DG-16 | Vocabulario de `TipoSistema` | La enumeración del constructor manda; la GUI solo ofrece esos valores. | Aplicada | DG-05: el constructor es la fuente de verdad. |
| DG-16b | Valores desconocidos en contenido existente | La celda no cambia y se avisa al usuario. | Aplicada | Un documento solo cambia por una acción del usuario. |
| DG-17 | Búsqueda de hijos COCO al aceptar (DF-23) | El hijo se localiza por `ParentCOCO` y el índice de celda, no por nombre. | Aplicada | El nombre de visualización no coincide con el interno. |
| DG-18 | Estado de H-14 (optimizador y CSV) | Motor refutada; GUI confirmada; estado combinado pendiente. | Pendiente: el DG fija el supuesto sobre el CSV antiguo | Un supuesto sin registrar no se convierte en conclusión. |
| DG-19 | Límite de la cabecera del Inspector (DF-24) | `LIMITE_MEDIDA_MM` (6000 mm); se escriben solo los campos editados. | Aplicada; snapshot actualizado | El requisito de 6000 mm lo confirmó el usuario. |
| DG-20 | Alcance de F4 | MVP de §11; el resto pasa al ciclo siguiente con su ID. | Aplicada (alcance); ciclo siguiente pendiente | El informe declara lo que queda fuera. |

---

## 9. Pendientes del usuario (fuente: PENDIENTES_HUMANO, cierre de M11)

Estado comprobado en el cierre de M11 (2026-11-06). Algunos puntos se han resuelto después; se indica en la columna de estado.

| ID | Tema | Opciones | Estado | Bloquea |
|---|---|---|---|---|
| PH-01 | Objetivo de líneas: +6,6 % frente a −30 % | Aceptar y documentar, o abrir una fase de reducción con alcance concreto. | Pendiente | Cierre formal de la meta de reducción. |
| PH-02 | `dist/VDO-1.1.0.zip` sobrescrito | Regenerar con `tools/build_zip.py` o no conservar el zip en el repositorio. | Pendiente | Entrega del zip. |
| PH-03 | Revisión visual de paneles de M4, M6 y M7 | Revisión humana en FreeCAD (D-40 a D-75). | Pendiente (V4) | Cierre de M6, M7 y M10. |
| PH-04 | 168 `noqa` | Si cada uno tiene motivo aceptable. | Resuelta (D-105: 0 `noqa`) | Nada. |
| PH-05 | Fase de depuración | Por dónde empezar con los defectos de `DEUDA_TECNICA.md` (B1 a B5). | Pendiente; el ejecutor recomienda B1 y B2 | Depuración de datos guardados. |
| PH-06 | Merge de `minimalismo/noche-20261102` | Si se mergea y cuándo. | Pendiente | Nada en la rama de trabajo. |
| PH-07 | Planes y ADR anteriores en `docs/` | Archivar o borrar; MN-11 descarta los ADR anteriores. | Resuelta por la fusión de esta propuesta (pendiente de aprobación) | Ver `PROPUESTA_DOCS` (fuera del repositorio). |
| PH-08 | Duplicado del mapeo de módulos (copia en `docs/`) | Eliminar la copia o conservarla. | Resuelta: la copia se eliminó en la limpieza documental | Ver `ARQUITECTURA.md` §3 (MN-09). |

### 9.1 Historial de los pendientes de la sesión anterior (P-01 a P-10)

| ID | Estado al cierre de M11 | Estado actual |
|---|---|---|
| P-01 | Resuelto en parte: `guardian` tiene golden. | `nesting_presets` pasa a P-10. |
| P-02 | Resuelto: golden de 3 entradas. | Cerrado. |
| P-03 | Decidido: cubiertos por `creacion_modulos.json`. | Cerrado. |
| P-04 | Por confirmar. | Ver §2.1. |
| P-05 | Pendiente de aprobación. | Aprobada por delegación (§1). |
| P-06 | Pendiente. | Abierta (§1). |
| P-07 | Por confirmar. | Aplicada en la parte de tablas idénticas (§1). |
| P-08 | Resuelto. | Paso 1 aplicado; paso 2 abierto (§1). |
| P-09 | Sin definir. | Retirada (§1). |
| P-10 | Pendiente. | Abierta (§1). |

---
## 10. Decisiones del plan de corrección (2026-12-27)

Fuente: sección 5 de `PLAN_CORRECCION_PUNTUACION.md`. Todas aprobadas por el usuario el 2026-12-27, salvo que se indique.

| ID | Decisión | Estado |
|---|---|---|
| PC-01 | ERP y nesting se congelan: sin funciones nuevas hasta cerrar el núcleo. El código se conserva y se documenta como opcional. | Aprobada |
| PC-02 | Se acepta el +6,6 % de líneas. La reducción solo elimina duplicación real, con su prueba. | Aprobada |
| PC-03 | Documentos antiguos: se archivan. Un único `ARQUITECTURA.md` vigente. | Aprobada; aplicada por esta limpieza |
| PC-04 | Revisión visual después de corregir D-12, D-05 y D-11. Fusión a `main` solo tras aprobación por panel. | Aprobada |
| PC-05 | WIP de `wt-d05`: separar en commits; conservar D-05; revertir el cambio de snapshot salvo justificación. | Aprobada |
| PC-06 | Borrar artefactos de pruebas en el perfil de FreeCAD tras confirmar que son de las pruebas. `user.cfg` no se toca sin ver el diff. | Aprobada |
| PC-07 | D-12: cascada solo si el deshacer restaura los hijos; si no, reparentar con aviso. | Aprobada |
| PC-08 | D-05: validar en `core`, aviso en el inspector y `minimo` en el spinbox. | Aprobada; enmendada (ver PC-08b) |
| PC-08b | Enmienda de PC-08: el rango de `FormBuilder` se amplía (mínimo −5000 en cabecera y −3000 en panel), porque un mínimo mayor que 0 impedía que −100 llegara a `core`. | Aprobada (día de cierre) |
| PC-09 | D-11: colocación a `cad/` como función pura, con prueba de puerta. | Aprobada |
| PC-10 | SIGSEGV (B5 y QA-D08): bloqueante hasta tener log. | Aprobada; no reproducido en 25 ejecuciones; pendiente de aceptar el motivo o pedir campaña más larga |
| PC-11 | Los IDs del QA se renombran a `QA-*`. | Aprobada |
| PC-12 | Suite GUI en offscreen con home aislado para el baseline. | Aprobada |

---

## 11. Decisiones de cierre (2026-12-29)

- **DC-01** Resolución de referencia: 1920×1080 y dock de 515 px por defecto. Validar también en 360 px y 560 px. Valor de partida. No confirmado por el usuario; es la resolución que usa el arnés de UI. Revisable: sí.
- **DC-02** Reglas de carpintería (valores de partida, revisables):
  - a) Interferencia entre piezas: tolerancia 1 mm.
  - b) Holgura de puerta batiente frente a divisiones y laterales: 2 mm.
  - c) Cajón escuadrado: diagonales que difieren menos de 1 mm.
  - d) Dimensión mínima de panel: 50 mm.
  - e) Luz máxima de balda sin carga: 800 mm para melamina de 18 mm. Revisable: sí.
- **DC-03** Listones: ancho por defecto 40 mm y separación por defecto 20 mm, ambos configurables. Motivo: valor de partida sin datos del usuario. Revisable: sí.
- **DC-04** S6 (fresado 4 surcos 6×8 mm): NO es requisito. No medido en la imagen de referencia. Se descarta como dato de diseño. Revisable: sí.
- **DC-05** S7 (baldas a 800 y 400 mm desde abajo): supuesto de la referencia, no dato medido. Se mantiene solo como valor de referencia. Revisable: sí.
- **DC-06** D-49 (volumen de 2,6 M mm³ por COCO): descartado. Es un valor interno del director, no un requisito. Revisable: no.
- **DC-07** Referencia relativa al reabrir (2 pruebas que fallan en HEAD): es el primer bug a corregir en la rama de carpintería. La corrección existe en `wip/noche-2026-12-28` (commit `0b3023f`); se trae con su prueba, no el código completo. Revisable: sí.
- **DC-08** Capturas (263 en `~/.local/share/vdo-ui/capturas`): se conservan hasta que el siguiente ciclo genere capturas nuevas. Revisable: sí.
- **DC-09** Tests de HEAD (75 creados desde el 28 de diciembre): Conservar. Pasa la suite junto con el resto; el número exacto que pasa de estos archivos no está verificado y debe comprobarse antes de cualquier borrado. Revisable: sí.
- **DC-10** Los 9 archivos de tests portables de WIP NO se portan: dependen de código que no está en HEAD. Quedan en la rama WIP. Revisable: sí.
- **DC-11** Archivo final de ER-01: ER01_referencia_r37.FCStd. Según el director nocturno (consulta de solo lectura, sesión bifurcada), es la versión declarada final en la ronda 37. Los objetos COCO_4C_010, COCO_4C_011 y Panel_Base_005 se retiraron en r37 como objetos de prueba de la ronda 36; el director no registró la retirada como decisión numerada y no pudo confirmar sus volúmenes (35.649.216, 35.649.216 y 7.932.600 mm³). Estado: aceptado por el usuario como versión final. La justificación de la retirada NO está verificada. Revisable: sí.

### Hallazgos del proceso

- La ronda R36-02 (botón Subdiv) fue la más cara: unos 185k tokens de C42 y 182k de U38, más 351k de U37 (entrevista del director, §1). Se atribuyó primero a VDO y después al arnés (R38-01) (§2).
- La prueba de 0f31cf4 llamaba a `click()` sobre un widget suelto y no podía detectar un fallo de entrega del ratón (§1).
- Decisiones tomadas sin validación humana: D-22, S7, D-49, D-38, D-18, D-51, D-52, D-53, D-54 y D-55. El dock de 515 px se dio por validado sin serlo (§3, §7).
- La resolución 1920×1080 del arnés no se comprobó contra la del usuario; el arnés tenía un RandR de 1280×1024 hasta U38 (§3).
- En la sesión principal no se ejecutaron pruebas: las corrieron subagentes y no hay línea de comando exacta registrada (§6).
- No se midió la imagen de referencia para S6, S7 y D-49; S6 y S7 se tomaron como supuestos (§3, §8).
