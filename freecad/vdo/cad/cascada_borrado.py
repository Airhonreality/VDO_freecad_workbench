# =====================================================================
# cascada_borrado.py
# Capa cad: borrado en cascada de los insertos de un COCO.
#
# Causa (medida en FreeCAD 26.3, ver docs/QA_D12_HUERFANOS.md):
#   - COCO.Hijos enlaza los insertos (cajones, puertas) y cada inserto
#     apunta a su COCO con ParentCOCO. FreeCAD no borra los objetos
#     enlazados al borrar el enlazador: solo los desvincula.
#   - Ningún hook del Proxy (onDelete, onRemove) ni del ViewProvider
#     (onDelete) se ejecuta al borrar por API (doc.removeObject); el
#     ViewProvider solo lo hace con Std_Delete en la GUI.
#   - El único punto común a API y GUI es el observador de documento:
#     slotDeletedObject recibe el objeto ya borrado y su Hijos sigue
#     siendo legible.
#
# Criterio de propiedad: solo se borra un inserto que esté en Hijos del
# objeto borrado y cuyo ParentCOCO apunte a ese mismo objeto. Un objeto
# del usuario sin ese enlace no se toca.
#
# Evidencia de la rama elegida (decisión 7 del plan: cascada solo si el
# deshacer restaura los hijos). FreeCAD 26.3.0 (Revision 49480), 2026-12-27:
#   - Medido: 2 insertos antes; tras borrar el COCO, 0; tras deshacer, 2.
#     El COCO se restaura y la geometría de los objetos es igual.
#   - Cubierto por tests/test_coco_borrado_insertos.py
#     (test_borrar_coco_por_api_retira_sus_insertos y
#     test_deshacer_restaura_coco_e_insertos). Detalle: docs/QA_D12_HUERFANOS.md.
#
# Límite (headless): el observador se registra solo desde
# commands.register_all, que InitGui llama al cargar la GUI. Sin GUI
# (freecadcmd, scripts, CI) el borrado por API NO cascadea y los insertos
# quedan huérfanos, como antes de esta corrección.
# =====================================================================

from typing import Any

import FreeCAD as App

from freecad.vdo.cad.documento import eliminar_objeto

_OBSERVADOR: Any = None  # FreeCAD no conserva la referencia al observador


def insertos_propios(padre: Any) -> list[Any]:  # Any: objeto de FreeCAD
    """Insertos de ``padre``: los objetos del documento cuyo ParentCOCO es ``padre``.

    La pertenencia se guarda una sola vez, en el inserto. La lista de hijos se calcula al
    leerla: el COCO no guarda un enlace a sus hijos (D-09), así no hay ciclo en el grafo.
    """
    doc = padre.Document
    if doc is None:
        return []
    nombre = padre.Name
    propios: list[Any] = []  # objetos de FreeCAD sin tipo
    for obj in doc.Objects:
        if obj.Name == nombre:
            continue
        enlace = getattr(obj, "ParentCOCO", None)
        if enlace is not None and enlace.Name == nombre:
            propios.append(obj)
    return propios


def asociar_inserto(padre: Any, inserto: Any) -> None:  # Any: objetos de FreeCAD
    """Escribe la pertenencia del inserto: ParentCOCO. Es el único escritor de esa regla.

    Idempotente. ``padre`` no recibe ningún dato: sus hijos se calculan con insertos_propios. Marca
    como cambiados el padre anterior y el nuevo: el árbol de FreeCAD solo vuelve a preguntarle sus
    hijos (claimChildren) cuando el padre cambia. Sin esto, un inserto nuevo queda en la raíz del árbol.
    """
    anterior = getattr(inserto, "ParentCOCO", None)
    inserto.ParentCOCO = padre
    for coco in (anterior, padre):
        if coco is not None:
            coco.touch()


class _ObservadorCascadaBorrado:
    """Observador de documento: retira los insertos del objeto que acaba de borrarse."""

    def slotDeletedObject(self, obj: Any) -> None:  # Any: objeto de FreeCAD
        try:
            propios = insertos_propios(obj)
        except Exception as exc:  # el borrado del usuario no debe fallar por esto
            App.Console.PrintWarning(f"[VDO] No se pudo revisar los insertos de {obj}: {exc}\n")
            return
        for hijo in propios:
            doc = hijo.Document
            if doc is None or doc.getObject(hijo.Name) is None:
                continue
            try:
                eliminar_objeto(doc, hijo.Name)
            except Exception as exc:
                App.Console.PrintWarning(
                    f"[VDO] No se pudo borrar el inserto {hijo.Name}: {exc}\n")


def registrar_cascada_borrado() -> None:
    """Instala el observador una sola vez por sesión de FreeCAD (idempotente).

    Sin la API de documentos (FreeCAD simulado en pruebas de arranque) no hay
    nada que registrar: se sale sin error.
    """
    global _OBSERVADOR
    registrar = getattr(App, "addDocumentObserver", None)
    if _OBSERVADOR is None and registrar is not None:
        _OBSERVADOR = _ObservadorCascadaBorrado()
        registrar(_OBSERVADOR)
