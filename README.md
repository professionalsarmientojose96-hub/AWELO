# AWELO — A Watchful Eye on Linux Operations

*El welo que todo lo ve: un ojo vigilante sobre los registros de tu Linux.*

Herramienta en **Python** para revisar los registros de Linux (**journald** y archivos como `auth.log`
o `secure`): detecta problemas de salud del sistema y actividad sospechosa, y lo explica en español con
un reporte claro. Edición hermana de
[AWELA](https://github.com/professionalsarmientojose96-hub/Advanced_Windows_Event_Log_Analyzer)
(Windows).

> 🚧 **En construcción — fase 0.** Por ahora contiene el núcleo compartido con AWELA (motor de reglas,
> anonimización, exportación y reporte) y sus tests. El plan completo está en
> [PLAN_DE_MEJORA.md](PLAN_DE_MEJORA.md).

## La familia

| Herramienta | Plataforma | Significado |
|---|---|---|
| AWELA | Windows | Advanced Windows Event Log Analyzer |
| **AWELO** | **Linux** | **A Watchful Eye on Linux Operations** |

## Requisitos

- Linux con systemd (Ubuntu, Debian, Fedora…) o archivos de log clásicos
- Python 3.10 o superior
- Sin dependencias adicionales para usarlo

## Desarrollo

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m pytest
```

## Hoja de ruta

- [x] **Fase 0 — Preparación:** repo, núcleo tomado de AWELA 4.0.0, tests y CI
- [ ] **Fase 1 — Base sólida:** lectores de journald y archivos, permisos, exportación anonimizada
- [ ] **Fase 2 — Salud del sistema:** kernel, disco, memoria, servicios caídos, apagados inesperados
- [ ] **Fase 3 — Seguridad:** fuerza bruta por SSH, sudo, usuarios nuevos, cron, firewall, logs borrados
- [ ] **Fase 4 — Reporte y automatización:** reporte HTML, datos de ejemplo, CI multi-distro, systemd timer

## Privacidad

Los registros reales **nunca se suben**: `salidas/` y los archivos `.json`/`.csv`/`.log` están en
`.gitignore`. Las exportaciones se anonimizan por defecto.

## Licencia

[MIT](LICENSE)
