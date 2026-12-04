"""AWELO — A Watchful Eye on Linux Operations.

Comandos:
    python3 main.py [eventos]   Lista eventos filtrados (por defecto: errores de los últimos 7 días).

Ejemplos:
    python3 main.py --dias 7                          # errores de la semana
    python3 main.py --prioridad advertencia --dias 1  # advertencias o peor, último día
    python3 main.py --fuente sshd sudo --prioridad info
    python3 main.py --unidad ssh --buscar "Failed password" --prioridad info
    python3 main.py --origen archivos --log auth      # leer /var/log/auth.log
    python3 main.py --exportar csv                    # guarda en salidas/ (anonimizado)
    python3 main.py --desde-archivo salidas/eventos_X.json   # reanalizar una exportación

Para leer todo el journal hace falta sudo o pertenecer al grupo adm o systemd-journal.
"""

import argparse
import sys
import textwrap

LARGO_MENSAJE = 400   # caracteres que se muestran de cada mensaje en pantalla
DIAS_POR_COMANDO = {"eventos": 7}

AVISO_SIN_PERMISOS = """\
+----------------------------------------------------------------------+
|  Sin permisos para leer todos los registros: solo verás los          |
|  mensajes de tu propio usuario, no los del sistema (sshd, sudo,      |
|  kernel, servicios).                                                 |
|                                                                      |
|  Para el análisis completo, elige una opción:                        |
|    - Ejecutar con sudo:       sudo python3 main.py ...               |
|    - Unirte al grupo adm:     sudo usermod -aG adm $USER             |
|      (cierra la sesión y vuelve a entrar para que aplique)           |
+----------------------------------------------------------------------+"""


def crear_parser():
    from awelo.exportar import FORMATOS
    from awelo.filtros import NIVELES_VALIDOS
    from awelo.lectores.archivos import LOGS_DISPONIBLES

    parser = argparse.ArgumentParser(
        prog="awelo",
        description="AWELO — A Watchful Eye on Linux Operations: revisa los registros de Linux.",
        epilog="Para leer todo el journal: sudo, o el grupo adm / systemd-journal.",
    )
    parser.add_argument("comando", nargs="?", default="eventos", choices=("eventos",),
                        help="eventos: lista eventos filtrados (por defecto).")
    parser.add_argument("--origen", choices=("auto", "journald", "archivos"), default="auto",
                        help="De dónde leer: journald (journalctl), archivos (/var/log) o "
                             "auto = journald si existe, si no los archivos (por defecto).")
    parser.add_argument("--log", nargs="+", choices=LOGS_DISPONIBLES, metavar="LOG",
                        help=f"Solo con archivos. Logs a leer: {', '.join(LOGS_DISPONIBLES)} "
                             "(por defecto: auth y syslog).")
    parser.add_argument("--prioridad", choices=NIVELES_VALIDOS, metavar="NIVEL",
                        help=f"Mostrar este nivel y los más graves: {', '.join(NIVELES_VALIDOS)} "
                             "(por defecto: error). Los archivos de log no traen prioridad: "
                             "con ellos se muestran todos.")
    parser.add_argument("--fuente", nargs="+", metavar="PROGRAMA",
                        help="Solo mensajes de estos programas (p. ej. sshd sudo kernel).")
    parser.add_argument("--unidad", nargs="+", metavar="UNIDAD",
                        help="Solo estas unidades de systemd (p. ej. ssh o cron.service).")
    parser.add_argument("--buscar", metavar="TEXTO",
                        help="Solo mensajes que contengan este texto (sin distinguir mayúsculas).")
    parser.add_argument("--dias", type=int, default=None,
                        help="Revisar los últimos N días; 0 = sin límite (por defecto: 7).")
    parser.add_argument("--max", type=int, default=5000, dest="maximo",
                        help="Máximo de eventos a leer (por defecto: 5000).")
    parser.add_argument("--mostrar", type=int, default=20,
                        help="Cuántos eventos mostrar en pantalla (por defecto: 20).")
    parser.add_argument("--exportar", choices=FORMATOS,
                        help="Guardar los eventos encontrados en salidas/ como csv o json.")
    parser.add_argument("--sin-anonimizar", action="store_true",
                        help="Exportar sin ocultar usuarios, equipos e IPs (solo para uso local).")
    parser.add_argument("--desde-archivo", metavar="JSON",
                        help="Analizar eventos de un archivo JSON (una exportación) en lugar de "
                             "los registros del sistema. Funciona en cualquier sistema.")
    return parser


# ---------------------------------------------------------------------------
# Lectura
# ---------------------------------------------------------------------------

def leer_sistema(args, desde):
    """Lee los registros de este Linux. Regresa (eventos, descripción del origen, ¿trae prioridad?)."""
    from awelo.lectores import LectorNoDisponible, LogSinPermiso, archivos, journald, tiene_permisos

    if not tiene_permisos():
        print(AVISO_SIN_PERMISOS + "\n")

    origen = args.origen
    if origen == "auto":
        origen = "journald" if journald.disponible() else "archivos"

    if origen == "journald":
        try:
            eventos = journald.leer_eventos(maximo=args.maximo, desde=desde,
                                            nivel=args.prioridad or "error",
                                            unidades=args.unidad)
            return eventos, "journald", True
        except (LectorNoDisponible, LogSinPermiso, RuntimeError) as e:
            if args.origen == "journald":
                raise
            print(f"No se pudo leer journald ({e}); se usarán los archivos de /var/log.\n")

    eventos, leidos = [], []
    for log in args.log or ("auth", "syslog"):
        try:
            encontrados = archivos.leer_eventos(log, maximo=args.maximo, desde=desde)
        except LogSinPermiso:
            print(f"  {log}: sin permiso para leerlo (usa sudo o el grupo adm).")
            continue
        leidos.append(f"{log} ({len(encontrados)})")
        eventos.extend(encontrados)
    eventos.sort(key=lambda e: e["fecha"], reverse=True)
    return eventos[:args.maximo], "archivos: " + (", ".join(leidos) or "ninguno"), False


def leer_archivo(args):
    """Lee una exportación JSON. Regresa (eventos, descripción, ¿trae prioridad?, desde)."""
    from awelo.archivo import FuenteArchivo

    fuente = FuenteArchivo(args.desde_archivo)
    desde = fuente.desde_dias(args.dias)   # los días cuentan desde el evento más reciente
    eventos = [e for e in fuente.eventos if desde is None or e["fecha"] >= desde]
    con_prioridad = any(e["log"] == "journal" for e in eventos)
    return eventos[:args.maximo], f"archivo {args.desde_archivo}", con_prioridad, desde


# ---------------------------------------------------------------------------
# Salida
# ---------------------------------------------------------------------------

def una_linea(texto, largo=LARGO_MENSAJE):
    texto = " ".join(texto.split())
    return texto[:largo] + "…" if len(texto) > largo else texto


def mostrar_evento(e):
    print(f"  [{e['fecha']:%Y-%m-%d %H:%M:%S}] {e['nivel'].upper():<11} {e['fuente']}")
    mensaje = una_linea(e["mensaje"])
    if mensaje:
        print(textwrap.indent(textwrap.fill(mensaje, width=100), "      "))


def exportar_si_se_pidio(args, eventos):
    if not args.exportar:
        return
    from awelo.anonimizar import anonimizar_eventos
    from awelo.exportar import exportar

    datos = eventos if args.sin_anonimizar else anonimizar_eventos(eventos)
    ruta = exportar(datos, args.exportar)
    nota = "SIN anonimizar: no lo compartas" if args.sin_anonimizar else "anonimizado"
    print(f"\nExportado ({nota}): {ruta}")


# ---------------------------------------------------------------------------
# Comando: eventos
# ---------------------------------------------------------------------------

def comando_eventos(args, eventos, con_prioridad, desde):
    from collections import Counter

    from awelo.filtros import filtrar, niveles_hasta

    prioridad = args.prioridad or "error"
    niveles = niveles_hasta(prioridad) if con_prioridad else None
    encontrados = filtrar(eventos, niveles=niveles, desde=desde, fuentes=args.fuente,
                          unidades=args.unidad if con_prioridad else None, texto=args.buscar)

    periodo = f"últimos {args.dias} días" if desde else "todo el historial disponible"
    filtro_nivel = f"{prioridad} o más grave" if con_prioridad else "todos los niveles"
    print(f"Eventos — {filtro_nivel} — {periodo}\n")
    if not encontrados:
        print("  Sin eventos que cumplan los filtros. El welo no vio nada raro.")
    for e in encontrados[:args.mostrar]:
        mostrar_evento(e)
    if len(encontrados) > args.mostrar:
        print(f"  … y {len(encontrados) - args.mostrar} más "
              "(usa --mostrar o --exportar para verlos todos)")

    print("\n=== Resumen ===")
    print(f"  {len(encontrados)} encontrados de {len(eventos)} revisados")
    if encontrados:
        por_nivel = Counter(e["nivel"] for e in encontrados)
        print("  Por nivel:  " + " · ".join(f"{n} {nivel}" for nivel, n in por_nivel.most_common()))
        por_fuente = Counter(e["fuente"] for e in encontrados).most_common(5)
        print("  Programas:  " + " · ".join(f"{fuente} ({n})" for fuente, n in por_fuente))

    exportar_si_se_pidio(args, encontrados)


# ---------------------------------------------------------------------------

def main(argv=None):
    # Algunos mensajes traen caracteres que la consola no puede mostrar
    sys.stdout.reconfigure(errors="replace")

    from awelo.filtros import fecha_desde_dias

    args = crear_parser().parse_args(argv)
    if args.dias is None:
        args.dias = DIAS_POR_COMANDO[args.comando]

    if args.desde_archivo:
        try:
            eventos, origen, con_prioridad, desde = leer_archivo(args)
        except (OSError, ValueError, KeyError) as e:
            print(f"No se pudo leer {args.desde_archivo}: {e}")
            return 1
    elif not sys.platform.startswith("linux"):
        print("AWELO lee los registros de Linux y este sistema no lo es.\n"
              "  - En Windows usa AWELA: "
              "https://github.com/professionalsarmientojose96-hub/Advanced_Windows_Event_Log_Analyzer\n"
              "  - O analiza una exportación hecha en Linux: python main.py --desde-archivo ARCHIVO.json")
        return 1
    else:
        desde = fecha_desde_dias(args.dias)
        try:
            eventos, origen, con_prioridad = leer_sistema(args, desde)
        except Exception as e:  # noqa: BLE001 — journald elegido a mano y no disponible
            print(f"No se pudieron leer los registros: {e}")
            return 1

    print(f"AWELO · Origen: {origen}")
    comando_eventos(args, eventos, con_prioridad, desde)
    return 0


if __name__ == "__main__":
    sys.exit(main())
