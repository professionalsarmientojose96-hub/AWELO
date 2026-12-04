# Plan — AWELO (A Watchful Eye on Linux Operations)

**AWELO** es el *welo*: la pareja de **AWELA** para Linux. Un ojo vigilante que lee los registros del
sistema, detecta problemas de salud y actividad sospechosa, y lo explica en español con un reporte claro.

```
AWELA    → Advanced Windows Event Log Analyzer       (la wela, Windows)   ✅ 4.0 LTS
AWELO    → A Watchful Eye on Linux Operations        (el welo, Linux)     ✅ 4.0 LTS (este plan)
PADRINO  → Platform Audit, Detection & Response for  (el padrino, Pro híbrida, futuro)
           Infrastructure, Nodes & Operations
```

Cada fase termina en algo que funciona y se puede subir por sí solo. Las tareas están pensadas como
**un commit cada una** (los mensajes son sugerencias, en el estilo `[JSC:ADD]` / `[JSC:FIX]`).

---

## Decisiones de arranque

| Tema | Decisión | Por qué |
|---|---|---|
| Repositorio | **Repo nuevo `AWELO`** | Identidad propia en el portafolio; el de AWELA ya se llama "Windows" |
| Código compartido | Se **copia** el núcleo portable de AWELA v4.0.0 (motor de reglas, anonimización, exportación, archivo, reporte) | Arranque rápido. En la fase de PADRINO se unifica en un paquete común |
| Lenguaje | Python 3.10+ | Mismo stack que AWELA |
| Dependencias | **Ninguna** para usarlo (solo librería estándar) | Se lee `journalctl` como JSON con `subprocess`; no hace falta pywin32 ni nada más |
| Desarrollo | `pytest` (solo para tests) | Igual que AWELA |
| Dónde probar | WSL (Debian dentro de tu Windows) + CI de GitHub en Ubuntu, Debian y Fedora | No necesitas otra computadora |
| Ramas | `main` para la base; `awelo-2.0`, `awelo-3.0`… por fase | Mismo flujo que WELA |

---

## Diferencias clave con Windows (lo que cambia)

| | Windows (AWELA) | Linux (AWELO) |
|---|---|---|
| Fuente principal | Visor de eventos (System, Application, Security) | **journald** (`journalctl -o json`) |
| Respaldo | — | Archivos de texto: `/var/log/auth.log` (Debian/Ubuntu), `/var/log/secure` (RHEL/Fedora), `syslog`, `kern.log`, incluidos los rotados `.gz` |
| Identificar un evento | **Event ID + fuente** | **Servicio (unidad o identificador) + patrón de texto** (no hay IDs) |
| Nivel | error, advertencia, info, auditoría | Prioridad syslog 0–7 (emerg … debug) |
| Permisos | Security requiere administrador | El journal completo requiere `sudo` o pertenecer a los grupos `adm` / `systemd-journal` |
| Tarea programada | Programador de tareas (`Programar-Tarea.ps1`) | **systemd timer** (o cron) |
| Datos sensibles | `C:\Users\<nombre>`, SIDs | `/home/<usuario>`, `usuario@equipo`, IPs de SSH |

---

## Estructura objetivo (al terminar la fase 4)

```
AWELO/
├── main.py                    # python main.py [eventos|salud|seguridad|reporte]
├── awelo/
│   ├── __init__.py
│   ├── lectores/
│   │   ├── journald.py        # journalctl -o json → eventos normalizados
│   │   └── archivos.py        # auth.log / secure / syslog (+ .gz) como respaldo
│   ├── filtros.py             # por prioridad, unidad, fecha
│   ├── anonimizar.py          # + /home/<usuario>, usuario@equipo
│   ├── exportar.py            # CSV / JSON (sin campos crudos)
│   ├── archivo.py             # --desde-archivo (demo, tests)
│   ├── reglas/
│   │   ├── __init__.py        # motor: ID+fuente (Windows) y servicio+patrón (Linux)
│   │   ├── salud.py           # OOM, disco, kernel, servicios caídos...
│   │   └── seguridad.py       # SSH, sudo, usuarios, cron, firewall...
│   └── reporte/               # mismo HTML con semáforo, adaptado a AWELO
├── datos/
│   ├── eventos_ejemplo.json   # eventos SINTÉTICOS (formato journald)
│   └── generar_ejemplo.py
├── tests/
├── scripts/
│   ├── instalar.sh            # crea entorno y verifica permisos
│   └── programar.sh           # instala systemd timer diario (o cron)
├── .github/workflows/ci.yml   # tests en Ubuntu, Debian y Fedora + demo en Pages
├── salidas/                   # exportaciones locales (nunca se suben)
├── requirements-dev.txt
├── LICENSE
└── README.md
```

---

## Fase 0 — Preparación

**Meta:** repo listo, entorno de pruebas funcionando y el núcleo de AWELA trasplantado.

| # | Tarea | Commit sugerido |
|---|---|---|
| 0.1 | Crear el repo `AWELO` con LICENSE (MIT), `.gitignore` (salidas, *.json salvo ejemplos) y README inicial | `[JSC:ADD] Estructura inicial de AWELO` |
| 0.2 | Copiar el núcleo portable de AWELA v4.0.0: motor de reglas, anonimización, exportación, `archivo.py`, reporte. Anotar en el README de dónde viene | `[JSC:ADD] Núcleo compartido tomado de AWELA 4.0.0` |
| 0.3 | WSL: ya tienes **Debian** instalado; falta `wsl --update` (kernel) y activar systemd en WSL para tener journald real | — (local) |
| 0.4 | CI mínima: tests en Ubuntu | `[JSC:ADD] CI inicial` |

**Listo cuando:** `python -m pytest` pasa en WSL y en GitHub Actions con el núcleo copiado.

---

## Fase 1 — Base sólida (AWELO 1.0) ✅

**Meta:** leer los registros de Linux de forma confiable y exportarlos anonimizados, como la fase 1 de WELA.

| # | Tarea | Commit sugerido |
|---|---|---|
| 1.1 | `lectores/journald.py`: ejecutar `journalctl -o json --since ... --no-pager`, convertir cada línea al mismo formato de evento que AWELA (`fecha, log, nivel, fuente, event_id, equipo, mensaje, datos`) + campo `plataforma` | `[JSC:ADD] Lector de journald` |
| 1.2 | Mapeo de prioridad syslog → niveles en español (0–2 crítico, 3 error, 4 advertencia, 5–6 info, 7 depuración). Fuente = `SYSLOG_IDENTIFIER` o `_SYSTEMD_UNIT`. Manejar `MESSAGE` que llega como lista de bytes | `[JSC:ADD] Normaliza prioridades y fuentes de journald` |
| 1.3 | `lectores/archivos.py`: respaldo para sistemas sin journald (contenedores, distros antiguas). Leer `auth.log`/`secure`/`syslog` y rotados `.gz`; deducir el año, que el formato syslog clásico no incluye | `[JSC:ADD] Lector de archivos de log como respaldo` |
| 1.4 | Aviso claro de permisos: si no hay `sudo` ni grupo `adm`/`systemd-journal`, explicar cómo obtenerlos y seguir con lo que sí se puede leer | `[JSC:ADD] Avisa cuando faltan permisos para leer el journal` |
| 1.5 | Comando `eventos` con filtros (`--prioridad`, `--unidad`, `--dias`, `--max`) y exportación CSV/JSON | `[JSC:ADD] Comando eventos con filtros y exportación` |
| 1.6 | Anonimización para Linux: `/home/<usuario>`, `usuario@equipo`, nombre del host, IPs (IPv4 e IPv6) | `[JSC:ADD] Anonimización de datos propios de Linux` |

**Listo cuando:** `python main.py --dias 7` lista los errores de la semana en WSL, y una exportación no
contiene tu usuario, el nombre del equipo ni IPs reales.

**Hecho (2026-12-03):** probado contra el journal y los `/var/log` reales de WSL (Debian 11): 95 errores
en la semana; exportación de 3000 eventos sin usuario, equipo ni IPs. Opciones finales del comando:
`--prioridad`, `--fuente`, `--unidad`, `--buscar`, `--origen`, `--log`, `--dias`, `--max`, `--exportar`.

---

## Fase 2 — Salud del sistema (AWELO 2.0) ✅

**Meta:** detectar problemas conocidos del equipo, igual que `salud` en AWELA.

**Cambio en el motor:** además de "Event ID + fuente", una regla puede coincidir por
**fuente + patrón de texto** (regex). Las claves de hallazgo se nombran igual que en AWELA cuando el
problema es el mismo (`apagado_inesperado`, `servicio_caido`, `app_error`…) para que PADRINO pueda
unirlos después.

| Regla | Fuente / patrón | Gravedad |
|---|---|---|
| Kernel panic / oops | kernel: `Kernel panic`, `Oops:`, `BUG:` | Alta |
| Errores de disco | kernel: `I/O error`, `ata.*error`, `EXT4-fs error`, `XFS.*error` | Alta |
| Disco SMART en riesgo | `smartd`: `FAILING_NOW`, `Prefailure` | Alta |
| Apagado inesperado | Arranque sin apagado limpio en el arranque anterior (`--list-boots` + fin del boot previo) | Alta |
| Memoria agotada (OOM killer) | kernel: `Out of memory: Killed process` | Media |
| Disco lleno | cualquiera: `No space left on device` | Media |
| Servicio caído | systemd: `Failed with result`, `Main process exited` | Media |
| Programa cerrado por error | kernel `segfault`, `systemd-coredump` | Media |
| Sobrecalentamiento | kernel: `temperature above threshold`, `throttled` | Media |
| Actualizaciones fallidas | `apt`/`dnf`/`unattended-upgrades` con error | Baja |
| Servicio que no inicia | systemd: `Failed to start` | Baja |

| # | Tarea | Commit sugerido |
|---|---|---|
| 2.1 | Motor: coincidencia por fuente + regex y extracción de objeto con grupos de regex | `[JSC:ADD] Reglas por patrón de texto en el motor` |
| 2.2 | Catálogo `reglas/salud.py` con las reglas de la tabla | `[JSC:ADD] Reglas de salud para Linux` |
| 2.3 | Detección de apagados inesperados comparando arranques | `[JSC:ADD] Detecta apagados inesperados entre arranques` |
| 2.4 | Comando `salud` con resumen por gravedad | `[JSC:ADD] Comando salud` |

**Listo cuando:** provocando a propósito un servicio que falla (por ejemplo, una unidad de systemd de
prueba que termina con error) en WSL, `salud` lo reporta con su explicación y qué hacer.

**Hecho (2026-12-03):** probado en Ubuntu 24.04 (WSL) con
`systemd-run --unit=awelo-prueba /bin/false`: `salud` reportó `awelo-prueba` como servicio caído.
También encontró un problema real de WSL (`systemd-binfmt` no inicia). Reglas extra respecto a la
tabla: sistema de archivos con errores (`fs_danado`). Los apagados inesperados se detectan por **sesión** (ID de arranque +
"Journal started"), porque en WSL el ID de arranque es de la máquina virtual y sobrevive a
`wsl --terminate`. Probado: 9 cierres normales de WSL sin falsos positivos, y un corte simulado
(`echo b > /proc/sysrq-trigger`) reportado como apagado inesperado.

---

## Fase 3 — Seguridad (AWELO 3.0) ✅

**Meta:** detectar actividad sospechosa. Requiere `sudo` o grupo `adm` para leer la autenticación.

| Regla | Fuente / patrón | Gravedad | Equivale en AWELA |
|---|---|---|---|
| Fuerza bruta por SSH: 5+ fallos en 10 min | `sshd`: `Failed password`, `Invalid user` (umbral y ráfagas, igual que 4625) | Alta | `inicio_fallido` (4625) |
| Inicio de sesión como root por SSH | `sshd`: `Accepted .* for root` | Alta | — |
| Usuario agregado a sudo/wheel | `usermod`/`gpasswd`: grupo `sudo`, `wheel` o `admin` | Alta | `admin_agregado` (4732) |
| Usuario creado | `useradd`: `new user` | Alta | `usuario_creado` (4720) |
| Registros borrados o truncados | journal rotado a la fuerza (`--vacuum`), `wtmp`/`auth.log` vacíos o con huecos | Alta | `log_borrado` (1102) |
| Inicio remoto por SSH | `sshd`: `Accepted password/publickey ... from <IP>` | Media | `inicio_remoto` (4624 tipo 10) |
| Intentos de sudo fallidos | `sudo`: `authentication failure`, `NOT in sudoers` | Media | — |
| Servicio nuevo habilitado | systemd: unidad nueva o `Created symlink` en `multi-user.target.wants` | Media | `servicio_instalado` (7045) |
| Cambios en cron | `crontab`: `REPLACE`, `BEGIN EDIT` | Media | — |
| Firewall modificado o apagado | `ufw`, `firewalld`, `iptables` | Media | — |
| Uso de `su` a root | `su`: `session opened for user root` | Baja | — |

| # | Tarea | Commit sugerido |
|---|---|---|
| 3.1 | Catálogo `reglas/seguridad.py` | `[JSC:ADD] Reglas de seguridad para Linux` |
| 3.2 | Reutilizar el umbral de ráfagas de AWELA para SSH (cuenta + IP de origen) | `[JSC:ADD] Detecta fuerza bruta por SSH` |
| 3.3 | Detección de registros borrados o con huecos | `[JSC:ADD] Detecta registros borrados o truncados` |
| 3.4 | Comando `seguridad` con aviso de permisos | `[JSC:ADD] Comando seguridad` |

**Listo cuando:** generando 5 intentos de SSH con contraseña incorrecta contra tu propio WSL
(`ssh usuario-inexistente@localhost`), la herramienta lo reporta como fuerza bruta de gravedad alta.

**Hecho (2026-12-03):** 11 reglas en `reglas/seguridad.py`. Las ráfagas de SSH se cuentan **por IP de
origen** y no por cuenta + IP: un ataque típico prueba una cuenta distinta en cada intento desde la
misma IP. Borrar logs, habilitar servicios y tocar el firewall no dejan mensaje propio en el journal,
así que se reconocen por el comando registrado por sudo; lo que se hace como root sin sudo se cubre
comparando `/var/log` con el journal (`registros.py`). En Ubuntu 24.04 (WSL) detectó la creación del
usuario y su alta en `sudo` al instalar la distro.

> Uso responsable: la herramienta es para revisar **tus propios equipos** o los que administres con permiso.

---

## Fase 4 — Reporte, demo y automatización (AWELO 4.0) ✅

**Meta:** que se vea y funcione como AWELA: demo pública, tests y ejecución diaria.

| # | Tarea | Commit sugerido |
|---|---|---|
| 4.1 | `datos/eventos_ejemplo.json`: eventos **sintéticos** con formato de journald que cubran todas las reglas (semilla fija) | `[JSC:ADD] Eventos de ejemplo sintéticos` |
| 4.2 | `--desde-archivo` para analizar un JSON sin leer el sistema | `[JSC:ADD] Permite analizar eventos desde archivo` |
| 4.3 | Reporte HTML adaptado: identidad AWELO (misma familia visual que AWELA, acento propio), semáforo, resumen ejecutivo, gráficas, PDF | `[JSC:ADD] Reporte HTML de AWELO` |
| 4.4 | Tests: lectores (journald y archivos), cada regla, ráfagas, anonimización, reporte | `[JSC:ADD] Tests` |
| 4.5 | CI: tests en Ubuntu + contenedores Debian y Fedora (para `auth.log` y `secure`) + demo en GitHub Pages | `[JSC:ADD] CI multi-distro y publicación de la demo` |
| 4.6 | `scripts/programar.sh`: instala un **systemd timer** diario (o cron si no hay systemd) | `[JSC:ADD] Ejecución diaria con systemd timer` |
| 4.7 | README final: insignia de CI, link a la demo, tabla de reglas, capturas | `[JSC:ADD] README final con demo y CI` |

**Listo cuando:** el repo tiene insignia verde, link a un reporte publicado con datos de ejemplo y tus
registros reales nunca salen de tu computadora.

**Hecho (2026-12-04):** reporte con identidad AWELO (ojo, acento violeta, "el welo") y ráfagas con IP
de origen; 1406 eventos sintéticos que activan las 24 reglas (prueba de reproducibilidad incluida);
`scripts/programar.sh` con timer de usuario, de sistema o cron y modo `--simular`; CI con Ubuntu
(prueba real con `sudo` sobre el journal del servidor), contenedores Debian/Fedora (`auth.log` y
`secure` sintéticos) y publicación en Pages. 125 tests. Reporte real en Ubuntu 24.04 (WSL) anonimizado.

---

## Fase 5 — Puente a PADRINO (futuro, fuera de este plan; AWELA y AWELO quedan LTS)

> **AWELA 4.0 y AWELO 4.0 son LTS.** A partir de aquí no reciben funciones nuevas: solo
> correcciones de errores y de seguridad (`4.0.x`). Todo lo nuevo se construye en **PADRINO**, que
> parte de una *copia* del código de las dos; así nadie que use la versión LTS ve cambios inesperados.

Solo se anota para no cerrar puertas:

- Núcleo común (motor, anonimización, reporte) como paquete propio **dentro de PADRINO**, copiado de
  AWELA y AWELO. Las LTS siguen con su copia y no se refactorizan para usarlo.
- Catálogo único de claves de hallazgo (la misma `inicio_fallido` en Windows y Linux).
- Agente por equipo, historial con SQLite, alertas y panel híbrido.
- Módulo de **móviles** (abajo).

### Módulo de móviles (PADRINO)

Hay empresas que entregan teléfonos y necesitan saber en qué estado están. Esto **no** es una
extensión de AWELA ni de AWELO, por dos razones técnicas:

- Desde Android 4.1 una app normal no puede leer los registros del sistema; solo las apps del sistema
  o una computadora conectada por `adb`.
- iOS no da acceso a sus registros de ninguna forma.

La vía legítima es la gestión de dispositivos (MDM): Android Enterprise, Apple MDM, Microsoft
Intune, Jamf o Samsung Knox. En equipos *totalmente administrados*, Android Enterprise entrega
registros de seguridad: intentos fallidos de desbloqueo, uso de ADB, instalación de apps y eventos de
red. **PADRINO no construye un MDM:** se integra con uno (Android Management API o Microsoft Graph de
Intune) y convierte lo que este reporta en los mismos hallazgos, con el mismo semáforo.

| Hallazgo | Gravedad |
|---|---|
| Dispositivo con root o *jailbreak* | alta |
| Más de 90 días sin parche de seguridad | alta |
| Ráfaga de intentos fallidos de desbloqueo | alta |
| Sin cifrado o sin bloqueo de pantalla | media |
| ADB u opciones de desarrollador activas | media |
| Apps instaladas fuera de la tienda oficial | media |

**Privacidad y legalidad (México, LFPDPPP):**

1. Solo teléfonos **propiedad de la empresa**. En los personales (BYOD), solo el perfil de trabajo.
2. Aviso de privacidad a quien usa el teléfono **antes** de empezar.
3. Nunca ubicación, mensajes, fotos ni contenido personal: solo el estado de seguridad del equipo.
4. Mismas reglas que en todo el plan: anonimizado por defecto y demo con datos sintéticos.

**Orden:**

1. Primero el núcleo común de PADRINO, sin él cada plataforma repite el motor y el reporte.
2. **Prototipo pequeño por `adb`** para un Android propio conectado por USB, con depuración activada
   por el dueño. Lee el parche (`getprop ro.build.version.security_patch`), el cifrado
   (`getprop ro.crypto.state`), ADB y las opciones de desarrollador (`settings get global adb_enabled`,
   `development_settings_enabled`) y el origen de cada app (`pm list packages -i`). Genera el mismo
   reporte con semáforo. La demo y los tests usan dispositivos sintéticos.
3. Integración en PADRINO con Android Management API o Intune, para flotas.

---

## Reglas de privacidad (todas las fases)

1. **Nunca** se suben registros reales: `salidas/` y los `.json`/`.csv` están en `.gitignore`.
2. Exportaciones y reportes **anonimizados por defecto**; `--sin-anonimizar` solo para uso local.
3. La demo y los tests usan **solo eventos sintéticos**, con IPs de documentación (192.0.2.x, 198.51.100.x, 203.0.113.x).
4. Los campos crudos de los eventos nunca se exportan.
5. Todo texto que viene de los registros se escapa en el reporte HTML (un nombre de usuario de un
   atacante por SSH no puede inyectar código).

---

## Orden y esfuerzo estimado

| Fase | Contenido | Esfuerzo aproximado |
|---|---|---|
| 0 | Repo, WSL, núcleo copiado, CI mínima | 1 sesión |
| 1 | Lectores y comando eventos | 1–2 sesiones |
| 2 | Salud | 1–2 sesiones |
| 3 | Seguridad | 1–2 sesiones |
| 4 | Reporte, demo, tests, CI, timer | 2 sesiones |

Es más rápido que AWELA porque el motor de reglas, la anonimización, el reporte y la CI ya existen:
la mayor parte del trabajo nuevo son los lectores de Linux y los catálogos de reglas.
