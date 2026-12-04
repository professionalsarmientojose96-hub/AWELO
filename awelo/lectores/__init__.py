"""Lectores de registros de Linux (fase 1).

Cada lector convierte lo que lee al mismo formato de evento que usa el resto
del programa:

    {"fecha", "log", "nivel", "fuente", "event_id", "equipo", "mensaje", "datos"}

- journald.py: `journalctl -o json` (fuente principal).
- archivos.py: auth.log / secure / syslog, incluidos los rotados .gz (respaldo).
"""
