# Registro de decisiones del Director General (ejecución del plan ER-01 / QA GUI)

Formato (§0.9): alternativas, criterio, coste estimado, cómo revertir.
Rama: `qa/er01-2026-12-27`. Sin push (D-H).

## DG-01 · Permisos de ejecución (D-Y, §0.14)
- **Alternativas:** (a) pedir aprobación por grupo; (b) usar la lista `--allowedTools` del lanzador.
- **Elegida:** (b). La lista de `~/.local/bin/vdo-qa-director.sh` cubre grupos A, B y C. Lo no listado
  se deniega (`dontAsk`) y queda BLOQUEADO con sustituto.
- **Criterio:** §0.14 prohíbe pedir permisos durante la ejecución. Con (a) cada comando fuera de la lista
  detendría el plan esperando una aprobación; con (b) la lista se fija antes del lanzamiento y lo que no
  está en ella queda BLOQUEADO con sustituto, sin detener las demás ramas.
- **Coste:** comandos fuera de la lista no se pueden ejecutar (sudo, pkill, pip fuera de venv).
- **Reversión:** ampliar la lista en el lanzador.

## DG-02 · Sin AT-SPI
- **Motivo:** `pyatspi` no instalado (no está en PyPI en este equipo); instalar el paquete del sistema exige `sudo`
  (grupo D no aprobado).
- **Alternativas:** (a) pedir el grupo D (rechazada: §0.14 dice que no se piden permisos durante la ejecución);
  (b) pytest-qt sobre la jerarquía de widgets (elegida); (c) marcar DP-02 y U-05 como no medidos (rechazada: pierde
  la comprobación de teclado).
- **Criterio:** la medición de teclado sigue siendo posible con pytest-qt (foco, `QShortcut`, `:checked`).
- **Coste:** no se mide lo que ve un lector de pantalla real; queda como limitación en el informe.
- **Reversión:** si el usuario aprueba el grupo D, añadir una prueba AT-SPI como segunda vía.

## DG-03 · Orden de fases
- **Alternativas:** (a) seguir el orden de §0.8 (elegida); (b) hacer F2 antes que F0b (rechazada: viola D-Q).
- **Elegida:** F0 → F0b (H-01, H-02, H-17) → F1 → F2 → F3 → F4 → F5 → F6, según §0.8 y §10.
- **Criterio:** stop-ship primero (D-Q, §0.7).
- **Coste:** F2 espera a que las correcciones de stop-ship estén en verde antes de tocar contenido de celda.
- **Reversión:** reordenar el registro; no afecta al código.

## DG-04 · Umbrales [a medir]
- **Alternativas:** (a) fijarlos ahora sin base (rechazada: §0.5 prohíbe fijar sin línea base); (b) fijarlos en F3
  con la línea base (elegida); (c) dejarlos sin fijar hasta el final (rechazada: F4 necesita criterio).
- **Criterio:** se fijan en F3 con la línea base medida y se registran con fecha en `docs/QA_UMBRALES.md`. Los
  fijados en F0 no cambian.
- **Nota:** §0.5 dice "línea base de F2" (y §9 lo repite); el DG fija en F3 porque F3 es la línea base medida
  (§10: "DP-01 a DP-13 sobre la GUI actual; umbrales [a medir] fijados"; §12: "se fijan con F3"). Motivo: F2 solo
  confirma hipótesis (H-03 a H-18) y no mide DP-01 a DP-13. La línea base de F2 también serviría como entrada, pero
  el plan sitúa la fijación en F3. Contradicción del plan registrada aquí; ningún umbral cambia por esta nota (§0.5).
- **Coste:** F4 no puede empezar hasta cerrar F3.
- **Reversión:** solo con decisión nueva y motivo registrado (§0.9).

## DG-05 · Esquema canónico del contenido de vanos (DF-01, H-01)
- **Estado:** punto 2 de "Decisiones concretas" REVOCADO por DG-07 (ronda 2). Los puntos 1 y 3 a 6 siguen vigentes.
- **Alternativas:** (a) el Inspector escribe el esquema del panel: clave `"i,j"` con `{tipo, config}` (elegida);
  (b) que el constructor y el panel lean la etiqueta y el esquema plano del Inspector (rechazada: el constructor,
  el panel y el lector de datos usan índices; el plano no trae `cantidad` ni `apertura`); (c) unificar ya los
  vocabularios de corredera y agarre (rechazada: el constructor cambia la geometría; registrado como DF-03).
- **Criterio:** una sola fuente de verdad, la que lee el constructor (`ui/coco_unified_task.py`) y escribe el panel.
  Los datos antiguos con etiqueta se convierten al leerlos (`freecad/vdo/core/contenido_vanos.py`).
- **Decisiones concretas:**
  1. El Inspector escribe `"i,j"` con `{tipo, config}`. Puerta y cajón.
  2. Divisiones es dueño de la configuración de un inserto que ya existe. Si la celda ya tiene un inserto del
     mismo tipo, la página Vano conserva su `config` (cantidad, apertura, corredera). Solo crea el inserto si la
     celda no tiene ninguno. Así se cumple el resultado esperado de H-01 (cantidad 3 y Push se conservan).
     **Revocado por DG-07 (ronda 2):** la página Vano sí edita el inserto existente y escribe los valores que muestra. Este punto ya no describe el comportamiento vigente.
  3. El árbol del Inspector cuenta `cantidad` (antes `n_cajones`), leyendo el canónico.
  4. Los lectores normalizan: `"i,j"` canónico prevalece sobre la etiqueta legada de la misma celda. Las claves que
     no corresponden a ninguna celda de primer nivel se descartan con aviso, en vez de descartar todo el contenido.
  5. Los insertos solo van en celdas de primer nivel. Una celda subdividida no admite inserto desde el Inspector
     (antes se guardaba bajo su etiqueta, pero el constructor nunca la construía).
  6. Los valores de corredera y agarre se guardan tal como los escribe cada superficie. Su unificación es DF-03.
- **Coste:** (el efecto descrito en esta línea corresponde al punto 2 revocado por DG-07, ya no vigente.
  Con DG-05 solo, cambiar cantidad o apertura desde la página Vano de un inserto existente no tenía efecto y había
  que hacerlo en Divisiones; desde DG-07 la página Vano lo aplica.) Lo que sigue vigente: no hay aviso en pantalla en el
  caso de celda subdividida (solo se registra en consola). Los datos ya guardados con etiqueta se reescriben al
  primer guardado. Verificado: `tests/test_qa_df0102_contenido_vanos.py` (13 pruebas `def test_`, todas en
  `ContenidoVanosTests`; la del punto 2 se sustituyó por la de DG-07, ver DG-07) y
  `test_qa_f0b_caracterizacion.py::test_h01_...` (sin `expectedFailure`).
- **Reversión:** `git revert` del commit de la corrección. Manual: en `ui/inspector_acciones.py` volver a
  `contenido[celda_lbl] = cfg`, y en los lectores volver al `split(",")` anterior. El módulo nuevo puede quedar sin usar.

## DG-06 · Escritura por diferencias del panel COCO al aceptar (DF-02, H-02)
- **Alternativas:** (a) bloquear el Inspector mientras el panel está abierto (rechazada: cambia `ui/view_provider_base.py`
  y la interacción); (b) detectar el cambio y avisar o recargar el panel (rechazada: UI nueva y riesgo de perder cambios
  del panel); (c) el panel escribe solo lo que cambió desde que se abrió; el contenido se fusiona por celda sobre el
  documento (elegida); (d) re-leer todo y recargar el panel antes de aceptar (rechazada: pierde cambios del panel).
- **Criterio:** la opción mínima y reversible. Conserva los dos flujos, no añade UI y no suprime cambios del panel.
- **Implementación:** `CocoUnifiedTaskPanel` guarda una instantánea de divisiones y contenido al abrirse
  (`_instantanea_al_abrir`). En `_guardar_divisiones`: `VDO_Divisiones` solo se escribe si el panel la cambió; el contenido
  se fusiona por celda (`fusionar_contenido`: una celda que el panel cambió toma su valor, el resto conserva el del
  documento); si la matriz no cambió, el editor se resincroniza con el documento antes de `_construir_insertos`.
- **Coste:** si el panel y el Inspector cambian la misma matriz a la vez, gana el panel (no hay fusión de árboles).
  El panel no refleja un cambio del Inspector hasta reabrirse. Las medidas (Alto, etc.) siguen con el mismo defecto:
  DF-05, no cubierto por esta decisión.
- **Verificado:** `test_h02_cambio_del_inspector_sobrevive_al_aceptar_el_panel_df02` (sin `expectedFailure`), y en
  `verif_extra.py` la variante (b) (cajón del Inspector y luego Aceptar).
- **Reversión:** `git revert` del commit. Manual: en `_guardar_divisiones` volver a escribir `dumps()` y
  `dumps_contenido()` directamente, y quitar la llamada a `_instantanea_al_abrir` de `CocoUnifiedTaskPanel.__init__`.

## DG-07 · Revisión de DG-05 punto 2: la página Vano edita el inserto existente (D-M, S11)
- **Problema:** DG-05 dejaba que cambiar cantidad o apertura desde la página Vano de un inserto existente no tuviera
  efecto (hay que ir a Divisiones). Eso contradice D-M (el Inspector es el único editor del contenido de celda) y el
  paso S11 del plan (cambiar la cantidad de A de 3 a 4 desde el Inspector y conservar el resto de campos).
- **Alternativas:** (a) mantener DG-05 y añadir un aviso (rechazada: sigue sin cumplir D-M ni S11); (b) quitar la
  edición de insertos de Divisiones (rechazada: rompe H-04 y el flujo de creación); (c) la página Vano carga la
  configuración canónica del inserto existente en sus controles y "Aplicar" escribe ese mismo esquema con los valores
  mostrados (elegida).
- **Criterio:** D-M y S11 con H-01: lo que se aplica desde Vano conserva la cantidad, la apertura y el SKU que se
  muestran; cambiar un valor en Vano lo cambia en el documento. Divisiones sigue siendo el origen de la configuración
  inicial de un inserto nuevo.
- **Coste:** la página Vano pasa a tener los controles de inserto cargados desde el documento (un poco más de código).
- **Reversión:** volver a DG-05 punto 2 (`git revert` del commit de esta decisión).
- **Vocabulario de corredera (DF-03):** se unifica a los valores que acepta el constructor, en las dos superficies,
  con prueba. Sin esto, la página Vano podría producir geometría distinta de la que muestra.
- **Revisión de DG-06 y medidas (DF-04, DF-05):** las mismas reglas de escritura por diferencias se aplican a las
  medidas del panel (Alto, etc.) y a "Restaurar Vacío" (DF-04). Son severidad A (§0.7).
- **Clasificación de DF-06 (ESTILO_GRUPO_CABECERA a 320 px):** severidad B, origen GUI, porque el título de grupo
  se recorta a 320 px (DP-05). Reproducido en el caso mínimo (319 px frente a 328 px pedidos).
- **Implementación (ronda 2, S10-S11):** `PaginaVano.cargar_inserto` carga en los controles la configuración canónica del
  inserto de la celda (al pulsar la celda en el árbol o en el visor). `entrada_desde_vano` escribe sobre el inserto
  existente cantidad, corredera y apertura (cajón), o sistema, sentido y agarre (puerta); el resto de campos (nombre,
  marca, SKU, medidas) se conserva. El botón sigue llamándose "Insertar Cajón"/"Insertar Puerta" (no se renombra).
- **Prueba de regresión:** `tests/test_qa_r2_vano_insertos.py::test_dg07_vano_cambia_cantidad_a_4_y_conserva_push_y_el_resto`.
  Antes: `AssertionError: 1 != 3` (la página Vano no cargaba la cantidad 3). Después: OK. Salida: `GUI_R2/iter/r2_vano_iter1b.txt`.
- **Aserción sustituida (DG-05 punto 2 revocado):** `tests/test_qa_df0102_contenido_vanos.py::test_vano_conserva_cantidad_y_apertura_de_un_inserto_existente`
  afirmaba el comportamiento que DG-07 revoca (la página Vano no cambia un inserto existente). Se sustituyó por
  `test_vano_aplica_sus_valores_sobre_un_inserto_existente_y_conserva_el_resto` (mismo escenario de inserto existente, con el
  contrato de DG-07). No se relajó ningún umbral. El DG debe confirmar esta sustitución al revisar el commit.
- **DF-06 (clasificación):** se mantiene severidad B. Su corrección se registra en DG-09.

## DG-08 · Vocabulario de corredera y agarre de la página Vano (DF-03, B)
- **Problema:** la página Vano ofrecía "Oculta Blum Tandem", "Telescópica 45mm", "Perfil Gola", "Chaflán 45°". El constructor
  (`ui/coco_unified_task.py`) solo reconoce "Oculta" (cualquier otro texto es telescópica) y apertura Tirador/Gola/45°/Push.
  Un cajón creado desde el Vano con la corredera por defecto salía telescópico (`TipoCorredera = 'telescopica'`).
- **Alternativas:** (a) que el constructor acepte también las etiquetas del Vano (rechazada: cambia el módulo que genera la
  geometría y deja dos vocabularios vivos); (b) la página Vano usa el vocabulario del constructor y del panel COCO (elegida);
  (c) un mapeo intermedio en datos, en lectura y escritura (rechazada: más piezas, y si se olvida el mapeo el constructor
  recibe texto no canónico).
- **Criterio:** se cambia la superficie que escribe el valor no reconocido, no la que lo interpreta. El constructor no se
  toca, así que la geometría de los valores ya reconocidos no cambia. Las etiquetas antiguas se leen y se convierten
  (`corredera_canonica`, `apertura_cajon` en `core/contenido_vanos.py`).
- **Cambios:** Vano corredera = ["Oculta", "Telescópica"]; Vano agarre de cajón = ["Tirador", "Gola", "45°", "Push"] (la
  apertura del constructor y del panel); cantidad 1 a 6 (el rango del panel). Puerta sin cambios: el agarre de puerta ya
  llega al constructor como constante de apertura (`APERTURA_PUERTA_DESDE_AGARRE`).
- **Verificación:** `test_df03_vocabulario_del_vano_es_el_del_panel` (conjuntos de valores iguales) y
  `test_df03_cada_valor_del_vano_da_la_geometria_del_valor_del_panel` (8 combinaciones corredera x agarre: propiedades de
  fabricación y posición de los cajones iguales por vía Vano y por vía panel). Antes: FAIL por vocabulario distinto
  (`GUI_R2/iter/r2_antes_iter0.txt`); después: OK (`GUI_R2/iter/r2_vano_iter1b.txt`). También
  `test_df03_cajon_desde_vano_con_oculta_se_construye_como_oculta`.
- **Coste:** los documentos escritos con la etiqueta antigua "Oculta Blum Tandem" (solo datos de la ronda 1) siguen
  construyéndose como telescópicos hasta que la página Vano o el panel los reescriba; el constructor no migra datos al
  leerlos. La página Vano muestra ya el valor normalizado. Decisión de DG: aceptar o añadir una migración de datos.
- **Reversión:** `git revert` del commit. Manual: volver a las listas de `inspector_pagina_vano.py` y quitar las
  conversiones de `corredera_canonica` y `apertura_cajon`.

## DG-09 · Título de grupo a 320 px en el gestor de herrajes (DF-06, DP-05)
- **Problema:** el grupo de detalle técnico de `ui/hardware_manager.py` (estilo `ESTILO_GRUPO_CABECERA`) pide 317 px para su
  título y mide 308 px en un contenedor de 320 px (detector de `tests/soporte/recorte.py`, sin cambios).
- **Alternativas:** (a) ancho mínimo del grupo (rechazada: fuerza desplazamiento horizontal a 320 px, P-01); (b) acortar el
  título quitando el identificador de código entre paréntesis, con el identificador en un tooltip (elegida); (c) cambiar
  `ESTILO_GRUPO_CABECERA` (sangría 10 a 4 px y relleno 4 a 2 px; mide 309 px frente a 308 px): rechazada porque cambia la
  cadena de estilo compartida y rompe `tests/test_tema_estilos_cadenas.py::test_cadenas_identicas_al_snapshot`, que no se
  edita; (d) bajar el margen del detector (rechazada: prohibido).
- **Criterio y desviación a revisar:** la regla de DG para acortar era "solo si es vocabulario de taller de DP-07". El
  término quitado, `parametros_tecnicos`, es un identificador de código visible en la UI, no vocabulario de taller. Lo trato
  como incumplimiento de DP-07 (términos del desarrollador visibles en la interfaz) y lo dejo para que el DG lo confirme
  (registrado como DG-09b).
- **Cambio:** `TITULO_GRUPO_DETALLE = "Inspeccion y edicion tecnica"` (constante de `hardware_manager.py`) y tooltip
  `grupo.setToolTip("Medidas y datos técnicos del herraje seleccionado")` (`freecad/vdo/ui/hardware_manager.py:111`; la revisión C, RC-03, señaló que el texto que este registro citaba no existe en el código). La prueba lee la constante, así que no hay dos copias del título.
- **Verificación:** `tests/test_ui_recorte_texto.py::test_titulo_de_grupo_cabecera_no_se_corta_a_320_px`. Antes: FAIL
  (`mide 308px, pide 317px`, con el título antiguo; `GUI_R2/iter/recorte_antes_iter2.txt`). Después: OK
  (`GUI_R2/iter/recorte_despues_iter2.txt`). ANCHOS incluye 320 px para todos los paneles, y todos pasan.
- **Coste:** el grupo deja de mostrar el identificador `parametros_tecnicos` en pantalla, y el tooltip real tampoco lo contiene: el usuario no lo ve en ningún sitio.
- **Reversión:** restaurar el literal antiguo y el tooltip. La prueba de 320 px dejaría de pasar, lo que es correcto.

## DG-09b (desviación registrada de DG-09) · Título de herrajes a 320 px
- **Cerrado (revisión C, RC-03; antes RB-05):** el tooltip que DG-09 citaba no existe en el código. El tooltip real
  (`freecad/vdo/ui/hardware_manager.py:111`) es "Medidas y datos técnicos del herraje seleccionado" y no contiene
  `parametros_tecnicos`. Ya no hay nada pendiente de GUI-4 en este punto. La aceptación de abajo cubre el recorte del
  título y el tooltip.
- La regla de DG-09 permitía acortar solo vocabulario de taller. La corrección de DF-06 quitó del título visible el
  identificador `parametros_tecnicos` y no lo puso en el tooltip (RC-03: el tooltip real no lo contiene). Se acepta: el término era un identificador de código visible
  (contra DP-07) y el detector confirma 0 recortes a 320 px. Alternativa rechazada: cambiar `ESTILO_GRUPO_CABECERA`,
  que rompe `test_cadenas_identicas_al_snapshot`.

## DG-10 · Documentos creados antes de DF-03 con "Oculta Blum Tandem"
- **Alternativas:** (a) migrar al leer, reescribiendo la corredera a "Oculta" (rechazada: cambia geometría de datos
  existentes sin que el usuario lo pida); (b) aceptar sin migrar y avisar en el informe (elegida); (c) bloquear la
  apertura de esos documentos (rechazada: rompe datos).
- **Criterio:** los datos de la ronda 1 son de pruebas de QA y el constructor sigue usando su vocabulario. El informe
  lo menciona para que el usuario decida si migrar.
- **Coste:** un documento con "Oculta Blum Tandem" guardado antes de DF-03 se construye como telescópico
  (`TipoCorredera = 'telescopica'`) hasta que se reescriba desde el Vano o el panel COCO. El constructor no
  migra al leer. Mientras tanto, la página Vano muestra el valor normalizado, así que la vista y la geometría
  pueden diferir en esos documentos. Esto va en el informe.
- **Reversión:** añadir la migración en el lector de `freecad/vdo/core/contenido_vanos.py`.

## DG-11 · Pestañas de la página Vano: solo preparan, Aplicar escribe (DF-07, DF-08)
- **Problema:** pulsar Subdividir, Cajón, Puerta o Vacío escribe en el documento; Vacío quita una subdivisión sin pedirlo.
  Viola DP-09 (cada edición se deshace en un paso) y el principio de que un clic no cambia la geometría. DF-08 es severidad A
  (cambia geometría con un clic, igual que DF-04).
- **Alternativas:** (a) dejar Cajón y Puerta escribiendo y corregir solo Vacío (rechazada: incoherente); (b) pestaña = solo
  preparar, Aplicar = una transacción (elegida); (c) quitar las pestañas (rechazada: cambia la navegación de §5).
- **Criterio:** la señal de la pestaña se conserva (test_workbench_convergence la exige); solo cambia el manejo, que queda
  en "preparar". Insertar Cajón e Insertar Puerta son botones explícitos y siguen escribiendo al pulsarse.
- **Coste:** un clic extra para aplicar.
- **Reversión:** volver a escribir al pulsar la pestaña en `ui/inspector_pagina_vano.py`.

## DG-12 · Cajón como objeto propio frente a inserto de celda (DF-09, H-09)
- **Alternativas:** (a) bloquear la segunda vía (rechazada: quita un flujo legítimo); (b) avisar en pantalla al insertar un
  cajón que ya es objeto propio, o al revés, sin bloquear (elegida); (c) eliminar uno de los dos caminos (rechazada: rompe H-01/H-04).
- **Vía principal:** el inserto de celda (es el que usan Divisiones, Vano, S04 y S11). El objeto propio sigue existiendo para
  casos sueltos.
- **Altura por defecto:** una sola constante de origen para las dos vías (la del inserto, 90 mm), para que el mismo cajón no
  salga con dos alturas (DF-09).
- **Criterio:** H-09 y MJ-18: "una vía principal; la otra avisa". El aviso es visible (DP-01).
- **Coste:** el aviso es un cambio en `ui/` (GUI), no en motor; hasta que esté, las dos vías producen el mismo cajón con
  piezas distintas (DF-09). La altura única de 90 mm no se aplicó al objeto propio: DG-14 (aclaración de la revisión
  C de motor) revierte el valor por defecto de `make_cajon` a 120 mm, así que el valor por defecto sigue dividido.
- **Reversión:** quitar el aviso y restaurar el valor de origen en la vía de objeto propio.
- **Nota (revisión D, RD-05):** la frase de "Altura por defecto" (una sola constante de origen, 90 mm) queda superada por DG-14 y
  DG-14b. `CAJON_ALTO_DEFAULT` vale 120 (`freecad/vdo/core/defaults.py:96`) y se usa en la ruta de objeto propio; el inserto de
  celda usa `FACTOR_ALTO_CAJA_INSERTO` x espesor (5 x 18 = 90 mm).

## DG-13 · Ciclo COCO/hijo en cad/ (DF-10, colateral H-13)
- **Alternativas:** (a) mantener `Hijos` y `ParentCOCO` (rechazada: el grafo tiene un ciclo y el recompute avisa en cada paso);
  (b) `ParentCOCO` es el enlace canónico; `Hijos` se deriva y sale del ciclo (elegida); (c) eliminar `ParentCOCO` (rechazada:
  rompe la pertenencia de todos los módulos).
- **Criterio:** una sola dirección de enlace; sin mensaje "The graph must be a DAG"; la pose y la lista de corte no cambian
  (prueba antes/después con H-13).
- **Coste:** los documentos antiguos con `Hijos` como lista visible se migran al abrirlos (`onDocumentRestored` en
  `freecad/vdo/cad/coco.py:214`, que pasa `Hijos` a `PropertyLinkListHidden`; ver DG-13b). Coste de la desviación:
  `Hijos` sigue siendo una propiedad almacenada y no derivada; la GUI la escribe a mano (`ui/coco_unified_task.py:176` en el
  árbol de trabajo; `:119` en HEAD) hasta F6.
- **Reversión:** `git revert` del commit de la corrección.

## DG-13b (desviación registrada) · Hijos como espejo oculto y no derivado
- DG-13 pedía que `Hijos` se derivara. El agente de motor lo dejó como propiedad oculta almacenada (`PropertyLinkListHidden`),
  con migración en `onDocumentRestored`. Motivo: derivarlo exige cambiar `ui/` y un hook previo al borrado para la cascada,
  que no está verificado en FreeCAD 26.3 (ver `cad/cascada_borrado.py`). Lo que cierra DF-10 es que `Hijos` ya no forma
  ciclo ni aparece en Touched; `ParentCOCO` sigue siendo el enlace canónico. Pendiente para F6: derivarlo.

## DG-14 · DF-09 (valor por defecto del alto de caja): BLOQUEADO, con mitigación
- **Hallazgo:** cambiar `alto_caja` de `cajon_oculta` en `datos/modulos.json` de 120 a 90 (la altura del inserto) rompe
  `tests/golden/module_specs.json` (test_module_specs_golden).
- **Alternativas:** (a) cambiar el valor y actualizar el golden (rechazada: el golden es el oráculo de la especificación;
  cambiarlo para que pase contradice §0.12.8 y "nunca edites un test para que pase"); (b) cambiar el valor del inserto a 120
  (rechazada: cambia la geometría de los insertos que ya usa la ruta principal, DG-12); (c) dejar los dos valores, revertir el
  cambio de motor, y mitigar con un aviso visible al insertar un duplicado (elegida).
- **Criterio:** DP-01 (fallo del usuario con mensaje visible) y DP-09 (edición reversible) de §9.1; §0.12.8: no se edita
  el golden para que un test pase, y un valor por defecto no cambia sin decisión del DG.
- **Coste:** DF-09 queda sin corregir en valor por defecto: `alto_caja` de `cajon_oculta` sigue en 120 mm y el inserto
  en 90 mm, así que el mismo cajón tiene dos alturas hasta la decisión del DG; solo se mitiga con aviso.
- **Estado:** DF-09 queda BLOQUEADO en la parte de valor por defecto. La mitigación (aviso visible de duplicado) se hace en GUI.
  La prueba `test_mismo_cajon_por_dos_vias_misma_altura_de_lateral` queda con `@unittest.expectedFailure` y el ID DF-09 (ver DG-15).
- **Reversión / cierre:** decisión nueva en F6 con el usuario o con el golden revisado de forma explícita.

## DG-15 · Convención para pruebas que documentan un DF abierto
- Una prueba que reproduce un defecto abierto se marca con `@unittest.expectedFailure` y el ID DF-NN en el mensaje.
- Solo es válida si falla POR LA ASERCIÓN del defecto y no por excepción de preparación (revisor de evaluación lo comprueba).
- Al corregir el defecto, se quita el decorador en el mismo commit. Así la suite queda verde y el defecto sigue visible en el
  informe (§0.12.9). Esto cierra RV-09.
- **Alternativas:** (a) no registrar el defecto en la suite (rechazada: desaparece sin constancia); (b) marcar la
  prueba con `@unittest.expectedFailure` y el ID DF-NN (elegida); (c) dejar la prueba en rojo (rechazada: bloquea la
  suite de todas las fases mientras el defecto esté abierto).
- **Criterio:** §0.12.9 (todo DF aparece en el informe con su estado) y la suite debe seguir en verde sin relajar la
  aserción del defecto.
- **Coste:** la prueba no aparece como fallo; el defecto solo se ve en el informe y depende de quitar el decorador al
  corregir el defecto.
- **Reversión:** quitar el decorador en el mismo commit de la corrección. Si la convención se abandona, sustituir por
  prueba en rojo con decisión registrada.
- **Limitación del runner (RD-29, revisión D):** `tools/run_tests.py` cuenta un `expectedFailure` como OK sin marcarlo, y un
  `unexpectedSuccess` tampoco se avisa. La suite puede estar en verde con un defecto ya corregido y el decorador sin quitar. Hasta
  cambiar el runner, los `expectedFailure` vigentes se listan con `grep -rn "expectedFailure" tests/` en el informe final
  (`tests/test_qa_r4_motor_dag.py:187` y `:199`; `tests/test_qa_r7_gui.py:293`).

## DG-16 · Vocabulario de TipoSistema (DF-01, DF-22)
- **Hallazgo:** la página Vano escribe "Batiente (Cazoleta 35mm)"; el panel ofrece "Batiente" y "Basculante"; el constructor
  (`cad/puerta.py:239`) solo acepta su enumeración. El aceptar del COCO lanza ValueError y deja contenido inválido guardado.
- **Alternativas:** (a) añadir a la enumeración del constructor los valores de la GUI (rechazada: cambia geometría y el
  contrato del motor); (b) la enumeración del constructor manda y la GUI (Vano y panel) solo ofrece esos valores (elegida);
  (c) normalizar en el lector (rechazada como única medida: oculta el origen).
- **Criterio:** DG-05 (el constructor es la fuente de verdad). El lector del contenido además rechaza un valor desconocido
  con aviso visible y no persiste contenido inválido.
- **Coste:** las puertas guardadas con el valor antiguo no se normalizan al leer; quedan sin cambios y con aviso (DG-16b).
- **Reversión:** `git revert` del commit.

## DG-16b · Valores desconocidos en contenido existente
- **Hallazgo:** un documento guardado antes de DG-16 puede tener un `TipoSistema` fuera de la enumeración del constructor
  (por ejemplo "Batiente (Cazoleta 35mm)"). DG-16 pide rechazarlo con aviso visible y no persistir contenido inválido.
- **Decisión:** el valor desconocido queda sin cambios en la celda. El aviso (`avisar_valor_desconocido`, `freecad/vdo/ui/avisos.py:36`,
  canal único de DP-01) dice "La celda no se ha cambiado". "No persistir" se refiere a la escritura nueva: al aceptar o aplicar no se
  guarda un valor fuera de la enumeración. El valor se normaliza solo cuando el usuario edita la celda; la página Vano muestra
  entonces el primer valor válido (`ui/inspector_pagina_vano.py`, `_cargar_puerta`) y el panel COCO no construye la puerta
  (`ui/coco_unified_task.py:257`).
- **Alternativas:** (a) normalizar al leer (rechazada: cambia datos sin petición del usuario); (b) dejar la celda sin cambios y avisar
  (elegida).
- **Criterio:** DG-05 y DG-16 (el constructor es la fuente de verdad) y DP-01 (el aviso es visible). Un documento solo cambia por una
  acción del usuario, igual que DG-10.
- **Coste:** mientras el usuario no edite la celda, la página Vano muestra un valor distinto del guardado; la vista y el dato pueden
  diferir. Las puertas que el panel no puede construir siguen sin puerta hasta que se corrijan.
- **Reversión:** normalizar al leer en `freecad/vdo/core/contenido_vanos.py`, con una decisión nueva registrada en este fichero.

## DG-17 · Búsqueda de hijos COCO al aceptar (DF-23)
- **Hallazgo:** en HEAD, `ui/coco_unified_task.py:264` busca el hijo por el nombre con paréntesis (`if hijo.Name == nombre`, con
  `nombre = nombre_base_NN`), pero FreeCAD guarda el nombre interno (`Cajon__0__0__01`). Al reaceptar sin cambios se recrea el hijo y
  se pierden las ediciones (AltoCaja 100 → 90). En el árbol de trabajo la búsqueda está en `_buscar_cajon_vinculado`
  (`ui/coco_unified_task.py:64`, llamada en `:334`). Pre-existente en HEAD; severidad A.
- **Alternativas:** (a) mantener la búsqueda por nombre (rechazada: es la causa del hallazgo); (b) localizar el hijo por `ParentCOCO` +
  índice de celda (elegida). No consta otra alternativa en el registro.
- **Criterio:** el hijo se localiza por un enlace estable (`ParentCOCO` + índice de celda), no por nombre de visualización.
- **Coste:** al reaceptar, el hijo existente conserva su AltoCaja y no se recalcula. Es el cambio de comportamiento registrado en
  `/tmp/vdo_qa/DEFECTOS.md` (DF-23).
- **Reversión:** `git revert`.

## DG-18 · Estado de H-14 (optimizador y CSV)
- H-14 queda dividida: la parte de motor (flujo normal, CSV de la misma lista) REFUTADA en motor (docs/QA_F2_MOTOR.md).
  La parte de GUI (ruta por defecto ~/Desktop frente a ~, diálogo que no puede leer un CSV antiguo) CONFIRMADA en GUI
  (docs/QA_F2_GUI.md).
- **Estado combinado: PENDIENTE.** La revisión de motor pidió dejar la hipótesis como PENDIENTE; se acepta esa forma: el CSV
  antiguo sin supuesto registrado no se descarta como "Interpretación" sin registro.
- **Alternativas:** (a) dar H-14 por REFUTADA en su conjunto (rechazada: el CSV antiguo sin supuesto registrado no se descarta sin
  registro); (b) dividirla en motor y GUI y dejar el estado combinado PENDIENTE (elegida).
- **Criterio:** §0.9 (un supuesto sin registrar no se convierte en conclusión) y §0.12.3 (la clasificación "Interpretación" la decide
  el DG con supuesto registrado).
- **Coste:** H-14 queda abierta en el registro hasta que el DG fije el supuesto sobre el CSV antiguo. Los DF de GUI asociados son
  DF-18 y DF-19 (`/tmp/vdo_qa/DEFECTOS.md`).
- **Reversión:** cerrar la hipótesis con una entrada nueva de DG que fije el supuesto (CSV antiguo aceptado o rechazado).

## DG-14b · Aclaración tras la revisión C de motor
- Se revierte el valor por defecto de `make_cajon` y del manifiesto a 120 mm (objeto propio). El inserto de celda sigue en
  90 mm por su constante `FACTOR_ALTO_CAJA_INSERTO` (5) por el espesor (`freecad/vdo/ui/coco_unified_constantes.py:5`,
  `freecad/vdo/ui/coco_unified_task.py:371`): 5 x 18 = 90 mm. `CAJON_ALTO_DEFAULT` vale 120 (`freecad/vdo/core/defaults.py:96`) y se
  usa en la ruta de objeto propio (`freecad/vdo/cad/cajon.py:66` y `:308`), no en el inserto. Ningún valor por defecto cambia en
  esta fase; DF-09 queda BLOQUEADO en valor por defecto, como decidió DG-14.

## DG-19 · Límite de la cabecera del Inspector y escritura solo de lo editado (DF-24)
- **Hallazgo:** la cabecera limita a ±5000 mm y escribe las cuatro dimensiones desde los spinbox (`ui/inspector_acciones.py:80-126`).
  Al editar H a 2880, W pasa de 6000 a 5000 sin aviso (DF-24, severidad A). El límite de ±5000 lo fija el snapshot F-UI-2
  (`tests/fixtures/inspector_cabecera_medidas_snapshot.json`), anterior al requisito de 6000 mm de D-V.
- **Criterio de cambio (§0.5):** la evidencia (D-V, 6000 mm confirmado por el usuario) muestra que ±5000 estaba mal para este uso.
  Se usa `LIMITE_MEDIDA_MM` (el mismo que el panel) y el snapshot se actualiza con esta decisión como causa.
- **Alternativas:** (a) mantener ±5000 y aceptar que ER-01 no se pueda construir por la cabecera (rechazada: bloquea un requisito);
  (b) subir el límite y escribir solo los campos editados (elegida, mismo mecanismo que DG-06); (c) quitar el límite (rechazada: sin control).
- **Coste:** cambia el snapshot de la cabecera; se registra aquí como única excepción.
- **Reversión:** `git revert` del commit y restaurar el snapshot.

## DG-20 · Alcance de F4: MVP de §11 y ciclo siguiente
- **Alternativas:** (a) corregir todos los DF de F2 antes de cerrar la fase (rechazada: §11 dice que el resto entra en ciclos posteriores);
  (b) solo las correcciones de stop-ship (rechazada: MJ-02 y el canal de avisos son del MVP); (c) MVP de §11 (elegida).
- **MVP:** MJ-02 (inserto de cajón o puerta editable desde su página: DF-13, DF-14), MJ-16 parcial (avisos visibles en lista de corte
  y CSV: DF-17, DF-18, DF-19), DF-16 (scroll a 360 px, P-01), DF-21 (DP-11, motivo de deshabilitado). MJ-17 (contraste) se mide en F3
  y se corrige en F4 solo si el medido incumple DP-06.
- **Ciclo siguiente:** DF-12 (H-04, doble clic no abre el panel COCO; severidad B, sin decisión previa), DF-15, DF-20, DF-25, DF-26, DF-27 (B), MJ-01 (árbol-guía con conteos), MJ-03 a MJ-18 restantes, y DF-09 (valor por defecto, BLOQUEADO).
- **Criterio:** §11 del plan define el MVP. Lo que §11 no incluye pasa al ciclo siguiente con su ID, para que el informe lo declare
  (§0.12.9).
- **Coste:** F4 no cierra el catálogo completo; el informe lo dice.
- **Reversión:** mover un DF entre MVP y ciclo siguiente con una entrada nueva de este registro. No afecta al código.
