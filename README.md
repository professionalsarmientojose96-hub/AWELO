# AWELO — A Watchful Eye on Linux Operations

*El welo que todo lo ve: un ojo vigilante sobre los registros de tu Linux.*

Herramienta en **Python** para revisar los registros de Linux (**journald** y archivos como `auth.log`
o `secure`): detecta problemas de salud del sistema y actividad sospechosa, y lo explica en español con
un reporte claro. Edición hermana de
[AWELA](https://github.com/professionalsarmientojose96-hub/Advanced_Windows_Event_Log_Analyzer)
(Windows).

> 🚧 **En construcción — fase 3 lista.** Lee journald y los archivos de `/var/log`, filtra, exporta
> anonimizado y detecta problemas de salud y actividad sospechosa. El reporte HTML llega en la fase 4. El plan completo está en
> [PLAN_DE_MEJORA.md](PLAN_DE_MEJORA.md).

## La familia

| Herramienta | Plataforma | Significado |
|---|---|---|
| [AWELA](https://github.com/professionalsarmientojose96-hub/Advanced_Windows_Event_Log_Analyzer) | Windows | Advanced Windows Event Log Analyzer |
| **AWELO** | **Linux** | **A Watchful Eye on Linux Operations** |
| PADRINO | Windows + Linux | Platform Audit, Detection & Response for Infrastructure, Nodes & Operations (versión Pro, en desarrollo) |

**PADRINO** junta AWELA y AWELO para infraestructura híbrida: varios equipos Windows y Linux en un solo
reporte, correlación entre ellos, historial y alertas. Para usarlo en tu empresa, soporte o una versión a la
medida: **[professional.sarmientojose96@gmail.com](mailto:professional.sarmientojose96@gmail.com)**.

## Requisitos

- Linux con systemd (Ubuntu, Debian, Fedora…) o archivos de log clásicos
- Python 3.10 o superior
- Sin dependencias adicionales para usarlo

## Uso

```bash
python3 main.py                                   # errores de los últimos 7 días
python3 main.py --prioridad advertencia --dias 1  # advertencias o peor, último día
python3 main.py --fuente sshd sudo --prioridad info
python3 main.py --unidad ssh --buscar "Failed password" --prioridad info
python3 main.py --origen archivos --log auth      # leer /var/log/auth.log (y sus rotados .gz)
python3 main.py --exportar csv                    # guarda en salidas/ (anonimizado)
python3 main.py --desde-archivo salidas/eventos_X.json   # reanalizar una exportación
python3 main.py salud                             # problemas conocidos de los últimos 30 días
sudo python3 main.py seguridad --dias 7           # actividad sospechosa de la semana
```

| Opción | Qué hace |
|---|---|
| `--prioridad NIVEL` | Ese nivel y los más graves: `critico`, `error` (por defecto), `advertencia`, `info`, `depuracion` |
| `--fuente`, `--unidad`, `--buscar` | Filtrar por programa, unidad de systemd o texto del mensaje |
| `--origen` | `journald`, `archivos` o `auto` (journald si existe) |
| `--dias N` / `--max N` | Periodo (0 = todo) y máximo de eventos a leer |
| `--exportar csv\|json` | Guarda en `salidas/`, anonimizado salvo con `--sin-anonimizar` |

### Salud del sistema

`python3 main.py salud` agrupa los problemas conocidos, del más grave al menos grave, y explica qué
significa cada uno y qué hacer:

| Gravedad | Qué detecta |
|---|---|
| Alta | Apagados inesperados, kernel panic / oops, errores de lectura en disco, fallas de conexión con el disco, sistema de archivos con errores, alertas SMART |
| Media | Memoria agotada (OOM killer), disco lleno, sobrecalentamiento, servicios caídos, programas cerrados por error (segfault, core dump) |
| Baja | Actualizaciones fallidas, servicios que no inician |

### Seguridad

`python3 main.py seguridad` revisa la autenticación (SSH, sudo, su, cuentas, grupos, cron) y los
comandos corridos con sudo:

| Gravedad | Qué detecta |
|---|---|
| Alta | Fuerza bruta por SSH (5 o más fallos en 10 minutos desde la misma IP), entrada como root por SSH, usuarios creados, cuentas agregadas a sudo/wheel/admin, registros borrados o vaciados |
| Media | Intentos fallidos de SSH (sin ráfaga), inicios remotos por SSH, sudo fallido, servicios habilitados, firewall modificado o apagado, cron modificado |
| Baja | Cambios a root con `su` |

Los registros borrados se detectan de dos formas: por el comando corrido con sudo (`journalctl
--vacuum`, `truncate`/`rm` sobre `/var/log`) y comparando los archivos de `/var/log` con el journal
(`auth.log` borrado o vacío, `wtmp` vacío aunque hubo sesiones).

> **Uso responsable:** AWELO es para revisar **tus propios equipos** o los que administres con permiso.

### Permisos

Para leer **todo** el journal y `/var/log/auth.log` hace falta `sudo` o pertenecer al grupo `adm`
(o `systemd-journal`). Sin ellos AWELO avisa y muestra solo lo que sí puede leer:

```bash
sudo usermod -aG adm $USER   # después cierra la sesión y vuelve a entrar
```

## Desarrollo

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m pytest
```

## Hoja de ruta

- [x] **Fase 0 — Preparación:** repo, núcleo tomado de AWELA 4.0.0, tests y CI
- [x] **Fase 1 — Base sólida:** lectores de journald y archivos, permisos, exportación anonimizada
- [x] **Fase 2 — Salud del sistema:** kernel, disco, memoria, servicios caídos, apagados inesperados
- [x] **Fase 3 — Seguridad:** fuerza bruta por SSH, sudo, usuarios nuevos, cron, firewall, logs borrados
- [ ] **Fase 4 — Reporte y automatización:** reporte HTML, datos de ejemplo, CI multi-distro, systemd timer

## Privacidad

Los registros reales **nunca se suben**: `salidas/` y los archivos `.json`/`.csv`/`.log` están en
`.gitignore`. Las exportaciones se anonimizan por defecto: usuarios (también en mensajes de sshd, PAM y
sudo, y en rutas `/home/...`), nombre del equipo, IPv4/IPv6, MAC y correos se cambian por marcadores
como `USUARIO_1` o `IP_2`. Las cuentas del sistema (`root`) se dejan visibles a propósito. Los tests usan
solo datos sintéticos con IPs de documentación (192.0.2.x, 198.51.100.x, 203.0.113.x).

## Licencia

[MIT](LICENSE)
