#!/usr/bin/env bash
# AWELO — programa un reporte diario con un systemd timer (o cron si no hay systemd).
#
# Uso:
#   scripts/programar.sh                    # timer de tu usuario, todos los días a las 09:00
#   scripts/programar.sh --hora 20:30
#   sudo scripts/programar.sh --sistema     # timer del sistema: corre aunque no hayas iniciado sesión
#   scripts/programar.sh --quitar           # (con --sistema si lo instalaste así)
#   scripts/programar.sh --simular          # muestra qué instalaría, sin cambiar nada
#
# Los reportes quedan en salidas/ del proyecto, anonimizados, con la fecha en el nombre.
# Para que el reporte incluya la seguridad completa, tu usuario debe estar en el grupo adm
# (Debian/Ubuntu) o systemd-journal; el modo --sistema lo agrega solo para el servicio.

set -euo pipefail

NOMBRE="awelo-reporte"
HORA="09:00"
MODO="usuario"
ACCION="instalar"
SIMULAR=0

PROYECTO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

uso() { sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

while [ $# -gt 0 ]; do
    case "$1" in
        --hora)    HORA="${2:-}"; shift 2 ;;
        --sistema) MODO="sistema"; shift ;;
        --quitar)  ACCION="quitar"; shift ;;
        --simular) SIMULAR=1; shift ;;
        -h|--help) uso 0 ;;
        *) echo "Opción desconocida: $1" >&2; uso 1 ;;
    esac
done

if ! [[ "$HORA" =~ ^([01][0-9]|2[0-3]):[0-5][0-9]$ ]]; then
    echo "Hora inválida: '$HORA'. Usa el formato HH:MM, por ejemplo 20:30." >&2
    exit 1
fi

PYTHON="$(command -v python3 || true)"
if [ -z "$PYTHON" ]; then
    echo "No se encontró python3. Instálalo (sudo apt install python3) y vuelve a intentar." >&2
    exit 1
fi

# ¿Hay systemd funcionando? (en contenedores o WSL sin systemd no lo hay)
hay_systemd() { [ -d /run/systemd/system ] && command -v systemctl >/dev/null; }

hacer() {
    if [ "$SIMULAR" = 1 ]; then echo "  [simulación] $*"; else "$@"; fi
}

escribir() {   # escribir RUTA CONTENIDO
    if [ "$SIMULAR" = 1 ]; then
        echo "  [simulación] se escribiría $1:"
        printf '%s\n' "$2" | sed 's/^/      /'
    else
        printf '%s\n' "$2" > "$1"
    fi
}

COMANDO="$PYTHON $PROYECTO/main.py reporte"

if [ "$MODO" = "sistema" ]; then
    if [ "$SIMULAR" = 0 ] && [ "$(id -u)" -ne 0 ]; then
        echo "El modo --sistema necesita sudo: sudo $0 $*" >&2
        exit 1
    fi
    CARPETA="/etc/systemd/system"
    USUARIO="${SUDO_USER:-$(id -un)}"
    SYSTEMCTL=(systemctl)
    EXTRA="User=$USUARIO
SupplementaryGroups=systemd-journal"
    OBJETIVO="timers.target"
else
    CARPETA="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
    SYSTEMCTL=(systemctl --user)
    EXTRA=""
    OBJETIVO="timers.target"
fi

# ---------------------------------------------------------------- quitar

if [ "$ACCION" = "quitar" ]; then
    if hay_systemd && [ -f "$CARPETA/$NOMBRE.timer" ]; then
        hacer "${SYSTEMCTL[@]}" disable --now "$NOMBRE.timer"
        hacer rm -f "$CARPETA/$NOMBRE.timer" "$CARPETA/$NOMBRE.service"
        hacer "${SYSTEMCTL[@]}" daemon-reload
        echo "Listo: se quitó el timer $NOMBRE."
    elif crontab -l 2>/dev/null | grep -q "# $NOMBRE"; then
        if [ "$SIMULAR" = 1 ]; then
            echo "  [simulación] se quitaría la línea '# $NOMBRE' de tu crontab"
        else
            crontab -l | grep -v "# $NOMBRE" | crontab -
        fi
        echo "Listo: se quitó la tarea de cron $NOMBRE."
    else
        echo "No hay ningún reporte diario de AWELO programado (modo $MODO)."
    fi
    exit 0
fi

# ---------------------------------------------------------------- instalar

if hay_systemd; then
    SERVICIO="[Unit]
Description=AWELO: reporte diario de salud y seguridad
Documentation=https://github.com/professionalsarmientojose96-hub/AWELO

[Service]
Type=oneshot
WorkingDirectory=$PROYECTO
ExecStart=$COMANDO
$EXTRA"
    TIMER="[Unit]
Description=AWELO: reporte diario a las $HORA

[Timer]
OnCalendar=*-*-* $HORA:00
Persistent=true

[Install]
WantedBy=$OBJETIVO"

    hacer mkdir -p "$CARPETA"
    escribir "$CARPETA/$NOMBRE.service" "$SERVICIO"
    escribir "$CARPETA/$NOMBRE.timer" "$TIMER"
    hacer "${SYSTEMCTL[@]}" daemon-reload
    hacer "${SYSTEMCTL[@]}" enable --now "$NOMBRE.timer"

    echo
    echo "Listo: reporte diario a las $HORA con systemd ($MODO)."
    echo "  Próxima ejecución:  ${SYSTEMCTL[*]} list-timers $NOMBRE.timer"
    echo "  Probar ahora:       ${SYSTEMCTL[*]} start $NOMBRE.service"
    if [ "$MODO" = "usuario" ]; then
        echo "  Ver qué pasó:       journalctl --user -u $NOMBRE.service"
    else
        echo "  Ver qué pasó:       journalctl -u $NOMBRE.service"
    fi
    if [ "$MODO" = "usuario" ]; then
        echo "  Nota: un timer de usuario solo corre mientras tienes sesión abierta. Para que corra"
        echo "  siempre: sudo loginctl enable-linger $(id -un)   (o usa --sistema)"
    fi
else
    MINUTO="${HORA#*:}"; MINUTO="${MINUTO#0}"
    HORA_CRON="${HORA%:*}"; HORA_CRON="${HORA_CRON#0}"
    LINEA="$MINUTO $HORA_CRON * * * cd $PROYECTO && $COMANDO >/dev/null 2>&1 # $NOMBRE"
    if [ "$SIMULAR" = 1 ]; then
        echo "  [simulación] no hay systemd; se agregaría a tu crontab:"
        echo "      $LINEA"
    else
        { crontab -l 2>/dev/null | grep -v "# $NOMBRE" || true; echo "$LINEA"; } | crontab -
    fi
    echo
    echo "Listo: reporte diario a las $HORA con cron (este sistema no usa systemd)."
    echo "  Ver la tarea: crontab -l"
fi
echo "  Reportes en: $PROYECTO/salidas/ (anonimizados)"
