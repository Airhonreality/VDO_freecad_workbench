# =====================================================================
# placement.py
# Colocación interactiva de módulos VDO.
#
# Prioridad:
#   1. Gui.Snapper (Draft): respeta el snap activo del usuario.
#   2. Fallback propio: eventos Coin3D + getPoint/getObjectInfo.
#
# El módulo se crea oculto y aparece al mover el mouse, de modo que
# nunca "salta" al centro del modelo. El clic deposita; Esc cancela.
# =====================================================================

import logging

import FreeCAD as App

from freecad.vdo.cad.colocacion import (
    aplicar_colocacion,
    preparar_colocacion,
    punto_de_referencia,
    registrar_punto_colocado,
)

_LOG = logging.getLogger(__name__)

try:
    import FreeCADGui as Gui
except ImportError as exc:  # FreeCADCmd
    _LOG.debug("placement: Gui no disponible (FreeCADCmd): %s", exc)
    Gui = None

try:
    from pivy import coin
except ImportError as exc:
    _LOG.debug("placement: coin no disponible: %s", exc)
    coin = None


def _es_casilla(casilla):
    """Contrato de casilla que usa VDO: leer, marcar y la señal `toggled` con connect/disconnect."""
    senal = getattr(casilla, "toggled", None)
    return (callable(getattr(casilla, "isChecked", None))
            and callable(getattr(casilla, "setChecked", None))
            and callable(getattr(senal, "connect", None))
            and callable(getattr(senal, "disconnect", None)))


def _casillas_de_modo(barra):
    """Devuelve (relativo, global) si la barra de Draft ofrece sus dos casillas, o None.

    Draft crea las casillas al montar su panel dentro de Snapper.getPoint; antes no existen
    (R17-02). Es el único punto que nombra esas casillas. VDO no finge el modo si no están.
    """
    casillas = (getattr(barra, "isRelative", None), getattr(barra, "isGlobal", None))
    if not all(_es_casilla(casilla) for casilla in casillas):
        return None
    return casillas


def _fijar_modo_relativo(relativo, global_):
    """Deja la colocación en Relativo: la referencia es el último módulo (R16-02)."""
    relativo.setChecked(True)
    global_.setChecked(False)


def _vincular_modo_unico(relativo, global_):
    """Hace que Relativo y Global se excluyan mientras dura la colocación (R16-02).

    Las dos casillas de Draft son independientes; con las dos marcadas, Draft muestra "Global ΔX".
    Devuelve la función que retira la vinculación.
    """
    def excluir(otra):
        def al_marcar(marcada):
            if marcada and otra.isChecked():
                otra.setChecked(False)
        return al_marcar

    pares = [(relativo, excluir(global_)),
             (global_, excluir(relativo))]
    for casilla, manejador in pares:
        casilla.toggled.connect(manejador)

    def desvincular():
        for casilla, manejador in pares:
            casilla.toggled.disconnect(manejador)
    return desvincular


class ColocadorModulo:
    """Herramienta de colocación de un módulo con el mouse."""

    def __init__(self, obj, on_done=None, on_cancel=None, anclaje=None):
        self.obj = obj
        self.on_done = on_done
        self.on_cancel = on_cancel
        self.plan = preparar_colocacion(obj, anclaje)
        self._medio = None
        self._finalizado = False
        self._visible = False
        self._view = None
        self._callbacks = []
        self._ultimo_punto = None
        self._punto = None  # punto de anclaje aplicado; referencia de la siguiente colocación
        self._desvincular_modo = None  # retira la exclusión Relativo/Global (R16-02)

    # -----------------------------------------------------------------
    # API pública
    # -----------------------------------------------------------------
    def iniciar(self):
        if Gui is None:
            self._cancelar()
            return False
        if not self._hay_vista():
            self._cancelar()
            return False

        try:
            import Draft
        except Exception:
            App.Console.PrintWarning("[VDO] Draft no disponible para colocación")

        snapper = getattr(Gui, "Snapper", None)
        if snapper is not None:
            try:
                self._medio = "draft"
                # `last` es la base del modo relativo (ΔX tecleado): el último módulo colocado.
                snapper.getPoint(
                    last=punto_de_referencia(self.obj.Document),
                    callback=self._on_point,
                    movecallback=self._on_move,
                    title="Colocar módulo",
                )
                # Draft monta sus casillas dentro de getPoint (R17-02): solo ahora se pueden fijar.
                self._fijar_modo_colocacion(getattr(Gui, "draftToolBar", None))
                self._status(
                    "Mueve el mouse y haz clic para colocar. Esc cancela.")
                return True
            except Exception as exc:
                App.Console.PrintWarning(
                    f"[VDO] Draft Snapper no disponible, usando fallback: "
                    f"{exc}\n")
                self._medio = None

        self._medio = "fallback"
        return self._iniciar_fallback()

    # -----------------------------------------------------------------
    # Draft Snapper
    # -----------------------------------------------------------------
    def _fijar_modo_colocacion(self, barra):
        """Relativo y Global como un solo modo (R16-02), si Draft ofrece sus casillas (R17-02)."""
        casillas = _casillas_de_modo(barra) if barra is not None else None
        if casillas is None:
            return
        relativo, global_ = casillas
        _fijar_modo_relativo(relativo, global_)
        self._desvincular_modo = _vincular_modo_unico(relativo, global_)

    def _on_move(self, point, snap_info=None):
        if self._finalizado or point is None:
            return
        self._mostrar()
        self._aplicar(point)

    def _on_point(self, point, snap_info=None):
        if self._finalizado:
            return
        if point is None:
            self._cancelar()
            return
        self._mostrar()
        self._aplicar(point)
        self._finalizar()

    # -----------------------------------------------------------------
    # Fallback Coin3D
    # -----------------------------------------------------------------
    def _iniciar_fallback(self):
        try:
            self._view = Gui.ActiveDocument.ActiveView
        except Exception as exc:
            App.Console.PrintWarning(f"[VDO] placement: vista 3D no obtenida: {exc}\n")
            self._view = None
        if self._view is None or coin is None:
            self._cancelar()
            return False
        try:
            self._callbacks = [
                (coin.SoLocation2Event.getClassTypeId(),
                 self._view.addEventCallbackPivy(
                     coin.SoLocation2Event.getClassTypeId(),
                     self._event_move)),
                (coin.SoMouseButtonEvent.getClassTypeId(),
                 self._view.addEventCallbackPivy(
                     coin.SoMouseButtonEvent.getClassTypeId(),
                     self._event_click)),
                (coin.SoKeyboardEvent.getClassTypeId(),
                 self._view.addEventCallbackPivy(
                     coin.SoKeyboardEvent.getClassTypeId(),
                     self._event_key)),
            ]
            self._status(
                "Mueve el mouse y haz clic para colocar. Esc cancela.")
            return True
        except Exception as exc:
            App.Console.PrintError(
                f"[VDO] No se pudo iniciar la colocación: {exc}\n")
            self._cancelar()
            return False

    def _event_move(self, event_cb):
        if self._finalizado or self._view is None:
            return
        try:
            pos = event_cb.getEvent().getPosition()
            punto = self._punto_bajo_cursor(pos)
        except Exception as exc:
            _LOG.debug("placement: punto de evento no leido: %s", exc)
            return
        if punto is not None:
            self._ultimo_punto = punto
            self._mostrar()
            self._aplicar(punto)

    def _event_click(self, event_cb):
        if self._finalizado or coin is None:
            return
        try:
            ev = event_cb.getEvent()
            if (ev.getButton() == coin.SoMouseButtonEvent.BUTTON1
                    and ev.getState() == coin.SoMouseButtonEvent.DOWN):
                punto = self._ultimo_punto
                if punto is None:
                    punto = self._punto_bajo_cursor(ev.getPosition())
                if punto is not None:
                    self._aplicar(punto)
                    self._finalizar()
        except Exception:
            App.Console.PrintWarning(
                "[VDO] Error procesando clic de colocación")

    def _event_key(self, event_cb):
        if self._finalizado or coin is None:
            return
        try:
            if event_cb.getEvent().getKey() == coin.SoKeyboardEvent.ESCAPE:
                self._cancelar()
        except Exception:
            App.Console.PrintWarning("[VDO] Error procesando tecla ESC")

    def _punto_bajo_cursor(self, pos):
        pos = (pos[0], pos[1])
        try:
            info = self._view.getObjectInfo(pos)
        except Exception as exc:
            App.Console.PrintWarning(f"[VDO] placement: informacion de punto no leida: {exc}\n")
            info = None
        if info and all(k in info for k in ("x", "y", "z")):
            return App.Vector(info["x"], info["y"], info["z"])
        try:
            return self._view.getPoint(pos)
        except Exception as exc:
            App.Console.PrintWarning(f"[VDO] placement: punto no leido, devuelve None: {exc}\n")
            return None

    # -----------------------------------------------------------------
    # Estado
    # -----------------------------------------------------------------
    def _hay_vista(self):
        try:
            return Gui.ActiveDocument is not None and \
                Gui.ActiveDocument.ActiveView is not None
        except Exception as exc:
            App.Console.PrintWarning(f"[VDO] placement: vista activa no comprobada, devuelve False: {exc}\n")
            return False

    def _mostrar(self):
        if self._visible:
            return
        try:
            self.obj.ViewObject.Visibility = True
        except Exception:
            App.Console.PrintWarning(
                "[VDO] No se pudo mostrar el ViewObject")
        self._visible = True

    def _aplicar(self, punto):
        self._punto = punto
        aplicar_colocacion(self.obj, punto, self.plan)

    def _finalizar(self):
        if self._finalizado:
            return
        self._finalizado = True
        self._quitar_callbacks()
        self._status("")
        # Un módulo colocado queda visible aunque no se haya movido el ratón antes del clic.
        self._mostrar()
        if self._punto is not None:
            registrar_punto_colocado(self.obj, self._punto)
        if self.on_done:
            self.on_done()

    def _cancelar(self):
        if self._finalizado:
            return
        self._finalizado = True
        self._quitar_callbacks()
        if self._medio == "draft" and Gui is not None:
            try:
                Gui.Snapper.getPoint()
            except Exception:
                App.Console.PrintWarning(
                    "[VDO] No se pudo finalizar el Snapper de Draft")
        self._status("")
        if self.on_cancel:
            self.on_cancel()

    def _quitar_callbacks(self):
        # Al terminar o cancelar, la exclusión Relativo/Global deja de aplicarse (R16-02).
        if self._desvincular_modo is not None:
            self._desvincular_modo()
            self._desvincular_modo = None
        if self._view is None:
            self._callbacks = []
            return
        for tipo, callback in self._callbacks:
            try:
                self._view.removeEventCallbackPivy(tipo, callback)
            except Exception:
                App.Console.PrintWarning(
                    "[VDO] No se pudo remover callback de lugar")
        self._callbacks = []

    def _status(self, mensaje):
        try:
            mw = Gui.getMainWindow()
            if mw is not None:
                mw.statusBar().showMessage(mensaje)
        except Exception:
            App.Console.PrintWarning("[VDO] No se pudo actualizar la barra de estado")


def iniciar_colocacion(obj, on_done=None, on_cancel=None, anclaje=None):
    """Punto de entrada único para colocar un módulo VDO."""
    if obj is None:
        if on_cancel:
            on_cancel()
        return False
    return ColocadorModulo(
        obj, on_done=on_done, on_cancel=on_cancel, anclaje=anclaje
    ).iniciar()
