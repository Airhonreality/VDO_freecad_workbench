"""cad/colocacion.py — geometría de colocación de módulos (adaptador FreeCAD).

Lee el anclaje y la rotación de un objeto y calcula su Placement a partir de
un punto del espacio. Vive en cad/ porque lee Shape.BoundBox y escribe
Placement. Movido desde core/module_props.py (F19.2-ter, regresión de
colocación): core/ no debe conocer objetos FreeCAD.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import FreeCAD as App

from freecad.vdo.cad.cascada_borrado import asociar_inserto
from freecad.vdo.cad.propiedades import rotacion_z
from freecad.vdo.core.dto import ColocarModuloDTO, ColocarModuloResultado
from freecad.vdo.core.module_props import ANCLAJE_DEFAULT
from freecad.vdo.core.view_base import _es_cajon, _es_coco, _es_puerta


def leer_rotacion(obj: Any) -> float:
    """Devuelve la rotación en grados (lee el atributo del objeto)."""
    try:
        return float(getattr(obj, "VDO_RotacionZ", 0.0))
    except (TypeError, ValueError) as exc:
        App.Console.PrintWarning(f"[VDO] colocacion: valor no calculable, devuelve 0.0: {exc}\n")
        return 0.0


def _hueco_declarado(obj: Any) -> tuple[float, float, float, float] | None:
    """Hueco (X min, X max, Z min, Z max) en marco local que declara el objeto, o None.

    Lo declaran los objetos cuya forma puede sobresalir del vano (la puerta). Los demás usan la
    caja de su forma.
    """
    declarar = getattr(getattr(obj, "Proxy", None), "hueco_local", None)
    return declarar(obj) if declarar is not None else None


def _forma_local(obj: Any) -> Any:
    """Forma del objeto en su marco local (sin su Placement)."""
    forma = obj.Shape.copy()
    forma.Placement = App.Placement()
    return forma


def ancla_local(obj: Any, anclaje: str | None = None) -> Any:
    """Devuelve el punto local (Vector) de la esquina de anclaje.

    Convención de ejes:
      X: izquierda (min) / derecha (max)
      Y: frente (min) / fondo (max)
      Z: inferior (min) / superior (max)
    """
    anclaje = anclaje or getattr(obj, "VDO_Anclaje", ANCLAJE_DEFAULT)
    # Siempre en marco local (sin el Placement del objeto). Medir el BoundBox de Shape daría la
    # caja en mundo: un objeto ya colocado tendría el ancla desplazada por su posición (R15-01).
    bb = _forma_local(obj).BoundBox
    hueco = _hueco_declarado(obj)
    if hueco is not None:
        # El hueco que declara la puerta no depende de dónde esté el objeto ahora (R12-B).
        xmin, xmax, zmin, zmax = hueco
    else:
        xmin, xmax = bb.XMin, bb.XMax
        zmin, zmax = bb.ZMin, bb.ZMax
    ymin, ymax = bb.YMin, bb.YMax

    izquierda = str(anclaje).startswith(("inferior_izquierda", "superior_izquierda"))
    derecha = str(anclaje).startswith(("inferior_derecha", "superior_derecha"))
    frente = str(anclaje).endswith("_frente")
    fondo = str(anclaje).endswith("_fondo")
    superior = str(anclaje).startswith("superior_")
    centro_inferior = str(anclaje) == "centro_inferior"

    from freecad.vdo.core.helpers import _get_app
    App = _get_app()
    if centro_inferior:
        return App.Vector((xmin + xmax) / 2.0, (ymin + ymax) / 2.0, zmin)
    return App.Vector(
        xmin if izquierda else (xmax if derecha else (xmin + xmax) / 2.0),
        ymin if frente else (ymax if fondo else (ymin + ymax) / 2.0),
        zmax if superior else zmin,
    )


def base_de_pose(obj: Any) -> Any:
    """Placement sobre el que se expresa la pose de ``obj``: el de su COCO, o la identidad."""
    coco = getattr(obj, "ParentCOCO", None)
    return coco.Placement if coco is not None else App.Placement()


def escribir_pose(obj: Any, mundo: Any) -> None:
    """Escribe la pose de ``obj`` a partir de un Placement en el mundo. Única escritura de posición.

    Si el objeto tiene LocalPlacement (puerta, cajón, división), guarda la pose relativa:
    LocalPlacement = base⁻¹ × mundo, con base el Placement de su COCO (D-10). Su Placement se
    deriva después en su execute. Si no lo tiene (COCO, zócalo), escribe Placement.
    """
    if hasattr(obj, "LocalPlacement"):
        obj.LocalPlacement = base_de_pose(obj).inverse().multiply(mundo)
        # Placement se deriva ya, sin esperar al recálculo: la vista previa sigue el ratón.
        derivar_placement(obj)
    else:
        obj.Placement = mundo


def derivar_placement(fp: Any) -> None:
    """Deriva el Placement de un inserto: Placement de su COCO x LocalPlacement (D-10).

    Sin COCO la base es la identidad, así que Placement = LocalPlacement. Lo llama el execute
    de cada inserto; el hijo depende de su COCO por ParentCOCO y se recalcula al cambiar este.
    """
    fp.Placement = base_de_pose(fp).multiply(fp.LocalPlacement)


def marcar_placement_derivado(fp: Any) -> None:
    """Marca el Placement de un inserto como solo lectura en el editor de propiedades (D-10).

    El execute lo reescribe con derivar_placement: un valor escrito a mano se revertiría en
    silencio. La posición se edita por LocalPlacement. El modo se guarda con el documento; el
    onDocumentRestored del inserto lo vuelve a fijar en archivos anteriores.
    """
    fp.setEditorMode("Placement", 1)  # 1 = solo lectura


def aplicar_rotacion(obj: Any, grados: float) -> None:
    """Aplica rotación Z alrededor del anclaje, manteniéndolo fijo.

    Vive aquí y no en cad/propiedades.py: necesita ancla_local, y propiedades
    no puede importar colocacion sin crear un ciclo (D-12).
    """
    ancla = ancla_local(obj)
    p = obj.Placement
    ancla_global = p.multVec(ancla)
    rot = rotacion_z(grados)
    base = ancla_global - rot.multVec(ancla)
    escribir_pose(obj, App.Placement(base, rot))
    if hasattr(obj, "VDO_RotacionZ"):
        obj.VDO_RotacionZ = float(grados)


@dataclass(frozen=True)
class PlanColocacion:
    """Rotación y anclaje de un módulo fijados antes de empezar a colocarlo."""

    rot: Any  # App.Rotation
    ancla: Any  # App.Vector, punto local del anclaje


def preparar_colocacion(obj: Any, anclaje: str | None = None) -> PlanColocacion:
    """Lee la rotación del objeto y calcula su punto de anclaje local."""
    rot = rotacion_z(leer_rotacion(obj))
    ancla = ancla_local(
        obj, anclaje or getattr(obj, "VDO_Anclaje", ANCLAJE_DEFAULT))
    return PlanColocacion(rot=rot, ancla=ancla)


def coco_que_contiene(doc: Any, punto: Any) -> Any | None:
    """COCO del documento cuyo volumen contiene ``punto`` (mundo), o None.

    Es la única regla de pertenencia por posición (R23-03). Un COCO sin forma válida no contiene nada.
    """
    for obj in doc.Objects:
        if not _es_coco(obj):
            continue
        bb = obj.Shape.BoundBox
        if not bb.isValid():
            continue
        if (bb.XMin <= punto.x <= bb.XMax and bb.YMin <= punto.y <= bb.YMax
                and bb.ZMin <= punto.z <= bb.ZMax):
            return obj
    return None


def _mismo_padre(a: Any, b: Any) -> bool:
    return getattr(a, "Name", None) == getattr(b, "Name", None)


def _admite_pertenencia(obj: Any) -> bool:
    """Inserto que puede colgar de un COCO: tiene ParentCOCO y LocalPlacement (D-34).

    Es una capacidad, no una clase: puerta, cajón, panel y división la tienen. Un COCO o un zócalo
    no la tienen, así que nunca se asocian.
    """
    return hasattr(obj, "ParentCOCO") and hasattr(obj, "LocalPlacement")


def _asignar_pertenencia(obj: Any, mundo: Any) -> None:
    """Asocia un inserto al COCO cuyo volumen contiene su caja en la pose ``mundo`` (R23-03, D-34).

    El centro de la caja del inserto, en mundo, decide el COCO. Es la misma regla para todos los
    insertos. Si ninguno lo contiene, el inserto conserva su pertenencia actual (D-29: no se
    desasocia al salir). Debe llamarse antes de escribir la pose: LocalPlacement se expresa
    respecto al COCO asociado.
    """
    if not _admite_pertenencia(obj):
        return
    caja = _forma_local(obj).BoundBox
    if not caja.isValid():
        return
    coco = coco_que_contiene(obj.Document, mundo.multVec(caja.Center))
    if coco is None or _mismo_padre(coco, getattr(obj, "ParentCOCO", None)):
        return
    asociar_inserto(coco, obj)
    # Al entrar en un COCO, el cajón toma sus medidas de él (R23-02). El proxy lo implementa.
    gancho = getattr(getattr(obj, "Proxy", None), "al_entrar_en_coco", None)
    if gancho is not None:
        gancho(obj, coco)


def aplicar_colocacion(obj: Any, punto: Any, plan: PlanColocacion) -> None:
    """Sitúa el objeto para que su anclaje quede en ``punto`` (mundo)."""
    base = punto - plan.rot.multVec(plan.ancla)
    mundo = App.Placement(base, plan.rot)
    _asignar_pertenencia(obj, mundo)
    escribir_pose(obj, mundo)


# Puntos de anclaje colocados, por documento (clave: doc.Uid), en orden de colocación, cada uno
# con la identidad del módulo que se colocó. Es la referencia del modo relativo de la colocación:
# el mismo papel que `last` en Draft. Vive aquí, no en la herramienta, para que cualquier entrada
# relativa (ΔX, ΔY, ΔZ) use una única fuente. La referencia es el último módulo que todavía existe
# (R16-01): si se borra, pasa al anterior vigente; si no queda ninguno, vuelve al origen. Los
# insertos no entran en la lista (R19-01).
_PUNTOS_COLOCADOS: dict[str, list[tuple[str, int, Any]]] = {}


def punto_de_referencia(doc: Any) -> Any | None:
    """Punto del último módulo colocado en ``doc`` que sigue existiendo; None si no queda ninguno."""
    if doc is None:
        return None
    for nombre, id_objeto, punto in reversed(_PUNTOS_COLOCADOS.get(doc.Uid, [])):
        # Nombre e ID: FreeCAD reutiliza el Name tras borrar, pero no el ID.
        obj = doc.getObject(nombre)
        if obj is not None and obj.ID == id_objeto:
            return App.Vector(punto)
    return None


def es_inserto(obj: Any) -> bool:
    """Puerta, cajón o división colgada de un COCO. Sus posiciones no son referencia (D-14)."""
    return _es_puerta(obj) or _es_cajon(obj) or getattr(obj, "ParentCOCO", None) is not None


def registrar_punto_colocado(obj: Any, punto: Any) -> None:
    """Añade ``punto`` como último colocado de su documento, ligado al módulo ``obj``.

    Un inserto no se registra (R19-01): la referencia de Relativo es el último módulo vigente.
    """
    if es_inserto(obj):
        return
    _PUNTOS_COLOCADOS.setdefault(obj.Document.Uid, []).append(
        (obj.Name, obj.ID, App.Vector(punto)))


def colocar_modulo(doc: Any,  # documento FreeCAD sin tipo
                    dto: ColocarModuloDTO) -> ColocarModuloResultado:
    """Coloca un módulo en el documento estableciendo su Placement."""
    if doc is None:
        raise ValueError("Documento requerido para colocar el módulo.")
    obj = doc.getObject(dto.nombre)
    if obj is None:
        return ColocarModuloResultado(nombre=dto.nombre, colocado=False)
    import FreeCAD as App
    obj.Placement = App.Placement(
        App.Vector(dto.x, dto.y, dto.z),
        App.Rotation(App.Vector(0, 0, 1), dto.rotacion),
    )
    doc.recompute()
    return ColocarModuloResultado(nombre=dto.nombre, colocado=True)
