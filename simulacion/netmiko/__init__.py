"""Netmiko SIMULADO solo para pruebas sin equipos reales.

Uso: PYTHONPATH=simulacion python backup_config.py
Hosts de prueba (rango reservado TEST-NET-1, RFC 5737):
    192.0.2.11  responde y entrega una running-config de ejemplo
    192.0.2.12  provoca NetmikoTimeoutException (nodo caido)
    192.0.2.13  provoca NetmikoAuthenticationException
    192.0.2.14  provoca un error inesperado (para ver el Traceback)
"""
from .exceptions import (NetmikoAuthenticationException,
                         NetmikoTimeoutException)

CONFIG_EJEMPLO = """Building configuration...

hostname RTR-{host}
!
ip ssh version 2
ntp server 200.160.0.8
logging host 10.10.10.50
!
interface GigabitEthernet0/0
 ip address {host} 255.255.255.0
 no shutdown
!
end
"""


class ConnectHandler:
    def __init__(self, **datos):
        self.host = datos["host"]
        if self.host == "192.0.2.12":
            raise NetmikoTimeoutException(
                f"TCP connection to device failed: {self.host}:22")
        if self.host == "192.0.2.13":
            raise NetmikoAuthenticationException("Authentication failed.")
        if self.host == "192.0.2.14":
            raise OSError("Socket is closed")

    def send_command(self, comando):
        return CONFIG_EJEMPLO.format(host=self.host)

    def disconnect(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.disconnect()
