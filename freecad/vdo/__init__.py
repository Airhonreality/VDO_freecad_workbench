"""Paquete VDO. Subpaquetes: core (motor), ui (interfaz).

No hay __init__.py en freecad/: el paquete freecad es un espacio de nombres compartido
con FreeCAD y los addons.
"""

# No se fija QT_QPA_PLATFORM aquí: forzar "offscreen" en el arranque deja FreeCAD sin ventana
# real. La plataforma la elige Qt (o el usuario). Las pruebas la fijan en tests/soporte/.

# Logs del paquete a la consola de FreeCAD (E1). Un solo punto; sin FreeCAD no hace nada.
from .registro import instalar_consola_freecad as _instalar_consola_freecad

_instalar_consola_freecad()
