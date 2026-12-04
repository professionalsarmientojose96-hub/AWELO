"""Detección de apagados inesperados comparando arranques.

journald marca cada mensaje con el ID del arranque en que se escribió
(_BOOT_ID, que el lector guarda en campos["arranque"]). Cuando Linux se apaga
bien, los últimos mensajes de ese arranque lo dicen ("Journal stopped",
"Reached target Power-Off", "System is rebooting"...). Si un arranque
anterior termina sin ninguno de esos mensajes, el equipo se apagó de golpe.

`apagados_inesperados()` genera un evento sintético por cada arranque así,
con fuente "awelo", para que la regla `apagado_inesperado` lo cuente como
cualquier otro evento.

Limitaciones:
- Requiere journal persistente (/var/log/journal) para tener arranques
  anteriores, y no funciona con archivos de log ni exportaciones (no traen
  el ID de arranque).
- El arranque actual nunca se evalúa: todavía no termina.
"""

import re

from .reglas.salud import FUENTE_ARRANQUES

_CIERRE_LIMPIO = re.compile(
    r"Journal stopped|Reached target (?:System )?(?:Power-Off|Reboot|Shutdown|Halt|Kexec)"
    r"|System is (?:powering down|rebooting|halting)|systemd-shutdown|Shutting down\.?$"
    r"|Stopped target (?:Multi-User System|Graphical Interface)",
    re.IGNORECASE,
)


def _arranques(eventos):
    """{id_arranque: [eventos]} solo de los eventos que traen ID de arranque."""
    grupos = {}
    for e in eventos:
        arranque = (e.get("campos") or {}).get("arranque")
        if arranque:
            grupos.setdefault(arranque, []).append(e)
    return grupos


def apagados_inesperados(eventos):
    """Eventos sintéticos, uno por cada arranque anterior que terminó sin apagado limpio."""
    grupos = _arranques(eventos)
    if len(grupos) < 2:
        return []
    # Del arranque más viejo al más reciente, según su último mensaje
    ordenados = sorted(grupos.values(), key=lambda lista: max(e["fecha"] for e in lista))
    resultado = []
    for lista in ordenados[:-1]:       # el último es el arranque actual
        if any(_CIERRE_LIMPIO.search(e["mensaje"]) for e in lista):
            continue
        inicio = min(e["fecha"] for e in lista)
        ultimo = max(lista, key=lambda e: e["fecha"])
        resultado.append({
            "fecha": ultimo["fecha"],
            "plataforma": "linux",
            "log": "journal",
            "nivel": "critico",
            "fuente": FUENTE_ARRANQUES,
            "event_id": 0,
            "equipo": ultimo.get("equipo", ""),
            "mensaje": (f"El arranque iniciado el {inicio:%Y-%m-%d %H:%M} terminó el "
                        f"{ultimo['fecha']:%Y-%m-%d %H:%M} sin un apagado limpio. Último mensaje: "
                        f"{ultimo['fuente']}: {ultimo['mensaje'][:200]}"),
            "datos": [],
            "campos": {"arranque": (ultimo.get("campos") or {}).get("arranque", "")},
        })
    return resultado
