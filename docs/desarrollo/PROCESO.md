# Proceso de desarrollo de VDO

Documento de proceso: cómo se trabaja, quién hace qué y cuándo se cierra algo. No es un registro de rondas; el estado actual está en `docs/desarrollo/PLAN.md`, y las decisiones en `docs/desarrollo/DECISIONES.md`.

---

## 1. Reglas de ejecución

- El orquestador no hace trabajo técnico pesado. El trabajo lo hacen subagentes con un encargo cerrado: rol, archivos de entrada, salida esperada y límite de líneas en la respuesta.
- Ninguna acción destructiva sin revisión humana. Lo que se elimina primero se mueve a cuarentena, con manifiesto de origen y destino.
- Ningún `git push`, ningún `sudo`, ningún proceso ajeno se mata.
- Los commits van por nombre de archivo, nunca con `git add -A`.
- Ninguna cifra sin comando o ruta que la reproduzca.
- Ningún "verificado" sin captura de FreeCAD real o sin pruebas en verde (ver `PRUEBAS_UI.md`).

## 2. Roles

| Rol | Qué hace | Qué no hace |
|---|---|---|
| Orquestador | Reparte encargos, decide el orden, reporta al usuario. | Trabajo técnico pesado. |
| C (código) | Diagnostica y corrige defectos, con causa raíz y prueba. | Cerrar un defecto sin prueba. |
| U (usuario de prueba) | Valida en la GUI de FreeCAD, panel por panel. | Aprobar en nombre del usuario. |
| D (documentación) | Propone y aplica la estructura documental. | Aplicar sin aprobación. |
| Usuario | Aprueba eliminaciones, fusiones, decisiones pendientes y cierres. | — |

## 3. Ciclo de trabajo

El ciclo es de dos fases que se alternan: **C** corrige y **U** valida en la GUI real. Un cambio no se da por cerrado hasta que U lo ha visto en FreeCAD. Cuando U encuentra un fallo, se abre un nuevo ciclo C sobre ese fallo.

1. Encargo con alcance cerrado (un defecto o una función).
2. C reproduce, encuentra la causa y escribe la prueba que fallaba.
3. C corrige y deja la prueba en verde (nivel 1 y, si aplica, nivel 2).
4. U ejecuta el arnés de UI y revisa el resultado en la GUI.
5. El usuario aprueba o devuelve el cambio.

## 4. Puertas de cierre

Un elemento se cierra cuando cumple todas sus puertas:

| Puerta | Condición |
|---|---|
| Prueba | Prueba automática que falla antes del cambio y pasa después. |
| Suite | Nivel 1 y nivel 2 sin fallos nuevos. Los fallos heredados se listan con su causa. |
| GUI | U lo ha visto en FreeCAD real (no en offscreen). |
| Aprobación | El usuario aprueba el panel o el comportamiento. |
| Registro | La decisión queda en `DECISIONES.md` con ID, estado y motivo. |

Las capturas offscreen no cuentan como puerta GUI.

## 5. Presupuesto de rondas

La regla fijada es: una ronda es un ciclo completo C + U sobre un encargo. El presupuesto de rondas por encargo no está fijado en el repositorio. Está pendiente de decisión del usuario (ver `desarrollo/PLAN.md`, decisiones pendientes).

Referencia medida del ciclo anterior (fuente: registro de métricas de la sesión del director, fuera del repositorio):

- 42 rondas con marca, 73 lanzamientos de subagente, 236 llamadas a herramientas.
- 11 rondas sin commit, ni siquiera con resultado de agente; eran rondas de validación o de diagnóstico.
- Las ediciones se concentraron en un único archivo de estado (77 de 79), lo que sugiere que el estado se reescribía en lugar de añadirse.
- Dos errores de herramienta y cuatro tareas de subagente fallidas en total.

## 6. Documentos del proceso

| Documento | Para qué |
|---|---|
| `docs/desarrollo/PLAN.md` | Estado actual, fases y decisiones que espera el usuario. |
| `docs/desarrollo/DECISIONES.md` | Tabla única de decisiones: ID, estado (aprobada o pendiente) y motivo. |
| `docs/desarrollo/PRUEBAS_UI.md` | Qué cuenta como verificado y la tabla de aprobación por panel. |
| `docs/desarrollo/PROCESO.md` | Este documento. |
| `docs/desarrollo/entradas/` | Entradas del ciclo siguiente. Como máximo un archivo; se elimina al aplicarlo. |

## 7. Qué no es el proceso

- No es un registro de rondas. Lo que pasó en cada ronda está en el historial de git.
- No es una lista de tareas. Las tareas están en `PLAN.md`.
- Las entradas de un ciclo (métricas, entrevistas, propuestas) no se conservan en el repositorio una vez aplicadas sus conclusiones.
