# -*- coding: utf-8 -*-
"""Auditoría y respaldo seguro de configuraciones de red - Telecom Transandina.

Se conecta por SSH (Netmiko) a cada equipo del inventario, extrae la
running-config, la guarda en un archivo con marca de tiempo UTC y registra
cada paso en un log de auditoría estructurado (archivo, consola y, de forma
opcional, un servidor Syslog centralizado).

Las credenciales NO están en el código: se leen desde variables de entorno
(USER_ROUTER, PASS_ROUTER), por ejemplo desde los Secrets de Google Colab.

Variables de entorno:
    USER_ROUTER   Usuario SSH (obligatoria)
    PASS_ROUTER   Contraseña SSH (obligatoria)
    HOSTS_RED     IP de los equipos separadas por coma (obligatoria)
    DIR_RESPALDOS Carpeta de salida de los respaldos (opcional, "respaldos")
    SYSLOG_HOST   Servidor Syslog central (opcional)
    SYSLOG_PORT   Puerto UDP de Syslog (opcional, 514)
"""

import logging
import logging.handlers
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from netmiko import ConnectHandler
from netmiko.exceptions import (
    NetmikoAuthenticationException,
    NetmikoTimeoutException,
)

# --- Variables globales ----------------------------------------------------
NOMBRE_EMPRESA = "Telecom Transandina"
ARCHIVO_LOG = "auditoria_red.log"
COMANDO_RESPALDO = "show running-config"
TIMEOUT_CONEXION = 10  # segundos

logger = logging.getLogger("auditoria_red")


def configurar_logging() -> None:
    """Configura el registro de auditoría estructurado.

    Cada línea lleva marca de tiempo en UTC (ISO 8601), nivel, módulo y
    función. Si existe SYSLOG_HOST, los eventos también se envían al
    servidor Syslog central (RFC 5424) para conservar evidencia fuera del
    equipo que ejecuta el script.
    """
    formato = logging.Formatter(
        "%(asctime)s.%(msecs)03dZ | %(levelname)s | %(funcName)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    formato.converter = time.gmtime  # hora UTC, coherente con NTP

    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    manejadores = [logging.FileHandler(ARCHIVO_LOG, encoding="utf-8"),
                   logging.StreamHandler(sys.stdout)]

    servidor = os.getenv("SYSLOG_HOST")
    if servidor:
        puerto = int(os.getenv("SYSLOG_PORT", "514"))
        manejadores.append(logging.handlers.SysLogHandler(
            address=(servidor, puerto),
            facility=logging.handlers.SysLogHandler.LOG_LOCAL0))

    for manejador in manejadores:
        manejador.setFormatter(formato)
        logger.addHandler(manejador)


def obtener_credenciales() -> tuple:
    """Lee usuario y contraseña desde variables de entorno.

    Raises:
        EnvironmentError: si falta alguna variable (evita ejecutar con
            credenciales vacías o incrustadas en el código).
    """
    usuario = os.getenv("USER_ROUTER")
    clave = os.getenv("PASS_ROUTER")
    if not usuario or not clave:
        raise EnvironmentError("Faltan USER_ROUTER y/o PASS_ROUTER")
    return usuario, clave


def respaldar_dispositivo(host: str, usuario: str, clave: str,
                          carpeta: Path):
    """Respalda la running-config de un equipo.

    Args:
        host: dirección IP o nombre del equipo.
        usuario: usuario SSH.
        clave: contraseña SSH.
        carpeta: directorio donde se guarda el respaldo.

    Returns:
        Path del archivo generado, o None si hubo un error controlado.
    """
    dispositivo = {
        "device_type": "cisco_ios",
        "host": host,
        "username": usuario,
        "password": clave,
        "conn_timeout": TIMEOUT_CONEXION,
        "auth_timeout": TIMEOUT_CONEXION,
    }
    try:
        logger.info("Inicio de conexion SSH con %s", host)
        with ConnectHandler(**dispositivo) as conexion:
            configuracion = conexion.send_command(COMANDO_RESPALDO)

        marca = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        archivo = carpeta / f"backup_{host}_{marca}.cfg"
        archivo.write_text(configuracion, encoding="utf-8")
        archivo.chmod(0o600)  # solo el propietario puede leerlo
        logger.info("Respaldo generado: %s (%d bytes)", archivo.name,
                    archivo.stat().st_size)
        return archivo

    except NetmikoTimeoutException:
        logger.error("Timeout de conexion con %s: equipo no responde", host)
    except NetmikoAuthenticationException:
        logger.error("Fallo de autenticacion en %s", host)
    except Exception:
        # logger.exception agrega el Traceback completo al registro.
        logger.exception("Error inesperado respaldando %s", host)
    return None


def main() -> int:
    """Ejecuta el respaldo para todos los equipos del inventario.

    Returns:
        0 si todos los respaldos fueron exitosos, 1 en caso contrario.
    """
    configurar_logging()
    logger.info("Inicio de auditoria de %s", NOMBRE_EMPRESA)
    try:
        usuario, clave = obtener_credenciales()
    except EnvironmentError as error:
        logger.critical("%s", error)
        return 1

    hosts = [h.strip() for h in os.getenv("HOSTS_RED", "").split(",")
             if h.strip()]
    if not hosts:
        logger.critical("HOSTS_RED vacia: no hay equipos que respaldar")
        return 1

    carpeta = Path(os.getenv("DIR_RESPALDOS", "respaldos"))
    carpeta.mkdir(parents=True, exist_ok=True)

    exitosos = 0
    for host in hosts:  # un fallo NO detiene el resto del inventario
        if respaldar_dispositivo(host, usuario, clave, carpeta):
            exitosos += 1

    logger.info("Resumen: %d/%d respaldos exitosos", exitosos, len(hosts))
    return 0 if exitosos == len(hosts) else 1


if __name__ == "__main__":
    sys.exit(main())
