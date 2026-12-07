# AWELO — A Watchful Eye on Linux Operations

[![CI](https://github.com/professionalsarmientojose96-hub/AWELO/actions/workflows/ci.yml/badge.svg)](https://github.com/professionalsarmientojose96-hub/AWELO/actions/workflows/ci.yml)
[![Reporte de demo](https://img.shields.io/badge/reporte-demo-6d28d9)](https://professionalsarmientojose96-hub.github.io/AWELO/)
[![Versión](https://img.shields.io/badge/versi%C3%B3n-4.0%20LTS-6d28d9)](#hoja-de-ruta)

*El welo que todo lo ve: un ojo vigilante sobre los registros de tu Linux.*

**[Ver el reporte de demo →](https://professionalsarmientojose96-hub.github.io/AWELO/)** (generado con datos sintéticos)

Herramienta en **Python** para revisar los registros de Linux (**journald** y archivos como `auth.log`
o `secure`) desde la terminal: filtra por prioridad, programa, unidad de systemd y fecha, y exporta a CSV
o JSON **anonimizados**.

Con `python3 main.py salud` **diagnostica** el equipo: kernel panic, apagados inesperados, fallas de
disco, memoria agotada, sobrecalentamiento, servicios caídos y programas que se cierran por error, y
explica en español qué significa cada problema y qué hacer. Con `python3 main.py seguridad` busca
**actividad sospechosa**: fuerza bruta por SSH, entradas como root, cuentas nuevas, cambios de sudo, cron
y firewall, y registros borrados. Y con `python3 main.py reporte` junta todo en un **reporte HTML** con
semáforo, gráficas y un resumen ejecutivo que se guarda como **PDF**.

Edición hermana de
[AWELA](https://github.com/professionalsarmientojose96-hub/Advanced_Windows_Event_Log_Analyzer)
(*Advanced Windows Event Log Analyzer*), que hace lo mismo con el Visor de eventos de Windows.

```
AWELO · Origen: journald
Seguridad — últimos 30 días
Eventos revisados: 202 en 6 arranque(s)

[ALTA ] Intentos fallidos de inicio de sesión por SSH — 6 veces
        Del 2026-12-04 al 2026-12-04 00:01
        usuario-inexistente (local) (6)
        ¡Atención! 1 ráfaga(s) de 5 o más en 10 minutos:
          2026-12-04 00:01 a 00:01 — 6 intentos desde 127.0.0.1
        Alguien intentó entrar por SSH con una contraseña incorrecta o un usuario que no existe.
        Qué hacer: Usa llaves en lugar de contraseñas (PasswordAuthentication no), no expongas SSH a
        internet si no hace falta e instala fail2ban para bloquear IPs.
```

## La familia

| Herramienta | Plataforma | Significado | Estado |
|---|---|---|---|
| [AWELA](https://github.com/professionalsarmientojose96-hub/Advanced_Windows_Event_Log_Analyzer) | Windows | Advanced Windows Event Log Analyzer | 4.0 LTS |
| **AWELO** | **Linux** | **A Watchful Eye on Linux Operations** | **4.0 LTS** |
| PADRINO | Windows + Linux | Platform Audit, Detection & Response for Infrastructure, Nodes & Operations | Versión Pro ([ver abajo](#versión-pro-padrino)) |

Las tres comparten el motor de reglas, la anonimización y el formato de los hallazgos: un problema que
existe en ambos sistemas (apagado inesperado, servicio caído, fuerza bruta, cuenta nueva…) se llama igual
en AWELA y en AWELO.

Proyecto relacionado: [vulnerabilidades-sql](https://github.com/professionalsarmientojose96-hub/vulnerabilidades-sql),
una base local de vulnerabilidades conocidas (NVD, CISA KEV y FIRST EPSS) para analizarlas con SQL.

## Requisitos

- Linux con systemd (Ubuntu, Debian, Fedora…) o con archivos de log clásicos (`/var/log`)
- Python 3.10 o superior
- **Sin dependencias**: solo la librería estándar de Python

Probado en Ubuntu 24.04 (también dentro de WSL), Debian y Fedora. La demo y los tests funcionan en
cualquier sistema, Windows incluido.

## Uso

```bash
git clone https://github.com/professionalsarmientojose96-hub/AWELO.git
cd AWELO
python3 main.py                                   # errores de los últimos 7 días
python3 main.py --prioridad advertencia --dias 1  # advertencias o peor, último día
python3 main.py --fuente sshd sudo --prioridad info
python3 main.py --unidad ssh --buscar "Failed password" --prioridad info
python3 main.py --origen archivos --log auth      # leer /var/log/auth.log (y sus rotados .gz)
python3 main.py --exportar csv                    # guarda en salidas/ (anonimizado)
python3 main.py --help                            # todas las opciones
```

| Opción | Qué hace | Por defecto |
|---|---|---|
| `--prioridad` | Ese nivel y los más graves: `critico`, `error`, `advertencia`, `info`, `depuracion` (solo `eventos`) | `error` |
| `--fuente` | Solo mensajes de estos programas (`sshd`, `sudo`, `kernel`…) | todos |
| `--unidad` | Solo estas unidades de systemd (`ssh`, `cron.service`…) | todas |
| `--buscar` | Solo mensajes que contengan este texto | — |
| `--origen` | `journald`, `archivos` o `auto` (journald si existe) | `auto` |
| `--log` | Con archivos: `auth`, `syslog`, `kern` | `auth` y `syslog` |
| `--dias` | Revisar los últimos N días (`0` = sin límite) | `7` (`salud`, `seguridad` y `reporte`: `30`) |
| `--max` | Máximo de eventos a leer | `5000` (los demás comandos: `20000`) |
| `--mostrar` | Cuántos eventos mostrar en pantalla | `20` |
| `--exportar` | Guardar en `salidas/` como `csv` o `json` | — |
| `--sin-anonimizar` | Exportar o generar el reporte sin ocultar datos (solo uso local) | — |
| `--desde-archivo` | Analizar un JSON (ejemplo o exportación) en vez de los registros del sistema | — |
| `--salida` / `--abrir` | Ruta del reporte HTML y abrirlo en el navegador (solo `reporte`) | `salidas/reporte_FECHA.html` |

### Salud del sistema

```bash
python3 main.py salud                 # últimos 30 días
python3 main.py salud --dias 90
```

| Gravedad | Qué detecta | Cómo lo reconoce |
|---|---|---|
| Alta | Apagado inesperado | Una sesión anterior del journal terminó sin apagado limpio |
| Alta | Error grave del kernel (panic / oops) | kernel: `Kernel panic`, `Oops:`, `BUG:` |
| Alta | Error de lectura/escritura en disco | kernel: `I/O error, dev sdX` |
| Alta | Error de comunicación con el disco | kernel: `ataN: exception`, `nvmeN: … timeout` |
| Alta | Sistema de archivos con errores | kernel: `EXT4-fs error`, XFS, BTRFS |
| Alta | Disco con alerta SMART | smartd: `FAILING_NOW`, sectores pendientes |
| Media | Memoria agotada (OOM killer) | kernel: `Out of memory: Killed process` |
| Media | Disco lleno | cualquiera: `No space left on device` |
| Media | Sobrecalentamiento | kernel: `temperature above threshold` |
| Media | Servicio caído | systemd: `X.service: Failed with result` |
| Media | Programa cerrado por error | kernel `segfault`, `systemd-coredump` |
| Baja | Actualización fallida | apt/dnf, `apt-daily-upgrade.service` |
| Baja | Servicio que no inicia | systemd: `Failed to start` |

Los apagados inesperados se detectan **por sesión** y no solo por ID de arranque, porque en WSL el ID
de arranque es de la máquina virtual y sobrevive a `wsl --terminate`.

### Seguridad

```bash
sudo python3 main.py seguridad        # últimos 30 días
python3 main.py seguridad --dias 7    # sin sudo si tu usuario está en el grupo adm
```

| Gravedad | Qué detecta |
|---|---|
| Alta | **Fuerza bruta por SSH:** 5 o más fallos en 10 minutos desde la misma IP |
| Alta | Inicio de sesión como root por SSH |
| Alta | Usuario creado · usuario agregado a sudo/wheel/admin |
| Alta | Registros borrados o vaciados |
| Media | Intentos fallidos de SSH sueltos · inicios remotos por SSH · sudo fallido |
| Media | Servicio habilitado · firewall modificado o apagado · cron modificado |
| Baja | Cambio a root con `su` |

Borrar logs, habilitar un servicio o apagar el firewall no dejan un mensaje propio en el journal, pero
sudo sí registra el comando (`journalctl --vacuum`, `truncate /var/log/…`, `ufw disable`). Lo que se
haga como root sin sudo se detecta comparando `/var/log` con el journal: `auth.log` borrado o vacío
aunque hubo actividad, o `wtmp` vacío aunque hubo sesiones.

> **Uso responsable:** AWELO es para revisar **tus propios equipos** o los que administres con permiso.

### Reporte HTML y resumen ejecutivo (PDF)

```bash
python3 main.py reporte --abrir       # últimos 30 días, se abre en el navegador
python3 main.py reporte --desde-archivo datos/eventos_ejemplo.json --abrir   # demo, en cualquier sistema
```

Un solo archivo `.html` en `salidas/`, sin instalar nada más:

- **Semáforo** general: verde (todo en orden), ámbar (hay detalles que revisar) o rojo (requiere atención).
- **Indicadores**, **resumen ejecutivo** con qué hacer primero y **detalle** de cada hallazgo, incluidas
  las ráfagas de fuerza bruta con su IP de origen.
- **Gráficas** (Chart.js): problemas por día (críticos, errores y advertencias), hallazgos más frecuentes
  y un mapa de calor por día y hora.
- **PDF** con el botón *Guardar PDF*; modo oscuro automático; adaptable al celular; anonimizado por defecto.
- Misma familia visual que AWELA con acento propio: violeta.

### Ejecución diaria

```bash
scripts/programar.sh                    # systemd timer de tu usuario, todos los días a las 09:00
scripts/programar.sh --hora 20:30
sudo scripts/programar.sh --sistema     # timer del sistema: corre aunque no hayas iniciado sesión
scripts/programar.sh --simular          # muestra qué instalaría, sin cambiar nada
scripts/programar.sh --quitar
```

Si el sistema no usa systemd (contenedores, distros antiguas), el script usa cron.

### Permisos

Para leer **todo** el journal y `/var/log/auth.log` hace falta `sudo` o pertenecer al grupo `adm`
(o `systemd-journal`). Sin ellos AWELO avisa y muestra solo lo que sí puede leer:

```bash
sudo usermod -aG adm $USER   # después cierra la sesión y vuelve a entrar
```

## Privacidad

- Las exportaciones y reportes se **anonimizan por defecto**: usuarios (también en mensajes de sshd,
  PAM, sudo, su, cron y en rutas `/home/…`), nombre del equipo, IPv4/IPv6, MAC y correos se cambian por
  marcadores consistentes como `USUARIO_1` o `IP_2`. `root` se deja visible a propósito.
- `salidas/` y los archivos `.csv`/`.json`/`.log` están en `.gitignore`: **tus registros nunca se suben**.
- La demo publicada y los tests usan **solo eventos sintéticos** (`datos/eventos_ejemplo.json`) con IPs
  de documentación (192.0.2.x, 198.51.100.x, 203.0.113.x).
- Los campos internos del journal (UID, PID, ID de arranque) nunca se exportan.
- Todo texto que viene de los registros se escapa en el reporte: un nombre de usuario escrito por un
  atacante en un intento de SSH no puede inyectar código.
- La anonimización es una protección razonable, no perfecta: revisa un archivo antes de compartirlo.

## Estructura

```
├── main.py                    # Punto de entrada: eventos, salud, seguridad y reporte
├── awelo/
│   ├── lectores/
│   │   ├── journald.py        # journalctl -o json → eventos
│   │   └── archivos.py        # auth.log, secure, syslog, kern.log y rotados .gz
│   ├── filtros.py             # Prioridad, programa, unidad, texto y fecha
│   ├── anonimizar.py          # Usuarios, equipos, IPs, MAC, correos
│   ├── exportar.py            # CSV (compatible con Excel) y JSON
│   ├── archivo.py             # Leer eventos desde JSON (demo, tests, otros sistemas)
│   ├── arranques.py           # Apagados inesperados por sesión
│   ├── registros.py           # Registros de /var/log borrados o vaciados
│   ├── reglas/
│   │   ├── __init__.py        # Motor: Event ID o patrón de texto, ráfagas por grupo
│   │   ├── salud.py           # 13 reglas de salud
│   │   └── seguridad.py       # 11 reglas de seguridad
│   └── reporte/               # Reporte HTML: plantilla, estilos y gráficas
├── datos/
│   ├── eventos_ejemplo.json   # Eventos SINTÉTICOS para la demo y los tests
│   └── generar_ejemplo.py     # Cómo se generan (semilla fija)
├── scripts/programar.sh       # Ejecución diaria con systemd timer o cron
├── tests/                     # pytest: corren en cualquier sistema
├── .github/workflows/ci.yml   # Tests en Ubuntu, Debian y Fedora + publicación de la demo
└── PLAN_DE_MEJORA.md          # Hoja de ruta
```

## Hoja de ruta

- [x] **Fase 0 — Preparación:** repo, núcleo tomado de AWELA 4.0.0, tests y CI
- [x] **Fase 1 — Base sólida:** lectores de journald y archivos, permisos, exportación anonimizada
- [x] **Fase 2 — Salud del sistema:** kernel, disco, memoria, servicios caídos, apagados inesperados
- [x] **Fase 3 — Seguridad:** fuerza bruta por SSH, sudo, usuarios nuevos, cron, firewall, logs borrados
- [x] **Fase 4 — Reporte y automatización:** reporte HTML con PDF, datos de ejemplo, CI multi-distro, systemd timer
- [x] **4.0 LTS:** versión de soporte a largo plazo. Solo recibe correcciones de errores y de
  seguridad (`4.0.x`); las funciones nuevas van en [PADRINO](#versión-pro-padrino).
  - **4.0.1:** el reporte anonimizado ocultaba la IP de los hallazgos pero no la cuenta ("luis desde
    IP_4", "invitado"). Ahora la cuenta también sale como `USUARIO_n`, con el mismo marcador que en los
    mensajes; las cuentas del sistema (`root`, `nobody`) se siguen viendo.

## Desarrollo

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m pytest                     # 125 tests
python3 datos/generar_ejemplo.py      # regenerar los eventos de ejemplo
```

La integración continua corre los tests en Ubuntu (Python 3.10 y 3.14) y en contenedores Debian y
Fedora, prueba la lectura real del journal del servidor y de `auth.log`/`secure`, y publica el reporte
de demo en GitHub Pages.

## Versión Pro: PADRINO

**PADRINO** — *Platform Audit, Detection & Response for Infrastructure, Nodes & Operations* — es la
edición profesional de la familia, en desarrollo. Junta AWELA y AWELO para **infraestructura híbrida**:

- Equipos **Windows y Linux en un solo reporte**, con los mismos hallazgos y la misma escala de gravedad.
- **Varios equipos a la vez**: servidores, estaciones de trabajo y máquinas virtuales.
- **Correlación entre equipos**: por ejemplo, la misma IP intentando entrar por RDP en Windows y por SSH en Linux.
- **Historial y tendencias** para ver si un problema empeora con el tiempo.
- **Alertas y reportes programados** para el equipo de TI o la dirección.
- **Teléfonos de la empresa**: estado de seguridad (parches, cifrado, root, apps fuera de la tienda)
  a través del MDM que ya uses, sin leer ubicación ni contenido personal.

¿Te interesa PADRINO para tu empresa, o quieres soporte o una versión a la medida? Escríbeme a
**[professional.sarmientojose96@gmail.com](mailto:professional.sarmientojose96@gmail.com)**.

## Licencia

[MIT](LICENSE)
