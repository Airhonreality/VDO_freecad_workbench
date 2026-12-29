"""Fila de widgets que salta de línea cuando no cabe en el ancho (D-54).

Sustituye a un QHBoxLayout en filas que, con el dock estrecho, fijaban el mínimo del formulario
(botones de borde y medidas del reengrose). Cada widget se coloca a su tamaño natural
(sizeHint), así un spin nunca se comprime por debajo de su valor. El mínimo de la fila es el del
widget más ancho, no la suma de todos. Genérico: no conoce el formulario ni sus campos.
"""

from freecad.vdo.qt_compat import QtCore, QtWidgets


class FilaEnvolvente(QtWidgets.QLayout):
    """Dispone los widgets en fila y pasa a la línea siguiente cuando no cabe el ancho."""

    def __init__(self, espaciado=6, parent=None):
        super().__init__(parent)
        self._elementos = []
        self._espaciado = espaciado
        self.setContentsMargins(0, 0, 0, 0)

    # -- Gestión de elementos ------------------------------------------------
    def addItem(self, elemento):
        self._elementos.append(elemento)
        self.invalidate()

    def addWidget(self, widget):
        self.addChildWidget(widget)
        self.addItem(QtWidgets.QWidgetItem(widget))

    def count(self):
        return len(self._elementos)

    def itemAt(self, indice):
        if 0 <= indice < len(self._elementos):
            return self._elementos[indice]
        return None

    def takeAt(self, indice):
        if 0 <= indice < len(self._elementos):
            elemento = self._elementos.pop(indice)
            self.invalidate()
            return elemento
        return None

    # -- Medidas ---------------------------------------------------------------
    def expandingDirections(self):
        return QtCore.Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, ancho):
        return self._colocar(QtCore.QRect(0, 0, ancho, 0), solo_medir=True)

    def minimumSize(self):
        minimo = QtCore.QSize(0, 0)
        for elemento in self._elementos:
            minimo = minimo.expandedTo(elemento.minimumSize())
        margenes = self.contentsMargins()
        return minimo + QtCore.QSize(margenes.left() + margenes.right(),
                                     margenes.top() + margenes.bottom())

    def sizeHint(self):
        return self.minimumSize()

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._colocar(rect, solo_medir=False)

    # -- Colocación ------------------------------------------------------------
    def _colocar(self, rect, solo_medir):
        """Coloca los elementos por líneas y devuelve la altura ocupada (se usa también para medir)."""
        margenes = self.contentsMargins()
        area = rect.adjusted(margenes.left(), margenes.top(), -margenes.right(), -margenes.bottom())
        x = area.x()
        y = area.y()
        alto_linea = 0
        for elemento in self._elementos:
            if elemento.isEmpty():
                continue
            tamano = elemento.sizeHint()
            if x > area.x() and x + tamano.width() > area.right() + 1:
                x = area.x()
                y += alto_linea + self._espaciado
                alto_linea = 0
            if not solo_medir:
                elemento.setGeometry(QtCore.QRect(QtCore.QPoint(x, y), tamano))
            x += tamano.width() + self._espaciado
            alto_linea = max(alto_linea, tamano.height())
        return y + alto_linea - rect.y() + margenes.bottom()
