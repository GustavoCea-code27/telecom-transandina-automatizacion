# Telecom Transandina - Auditoría y respaldo seguro de configuraciones

Script en Python (Netmiko) que respalda la `running-config` de equipos de red por SSH,
con control de excepciones y registro de auditoría estructurado (archivo, consola y Syslog).
Trabajo de la asignatura Programación y Automatización de Redes Inteligentes (IACC).

## Requisitos
- Python 3.9 o superior
- `pip install -r requirements.txt` (Netmiko)

## Configuración (sin credenciales en el código)
Defina las variables de entorno (vea `.env.example`; **no suba su `.env` a GitHub**):

| Variable | Descripción |
|---|---|
| `USER_ROUTER` / `PASS_ROUTER` | Usuario y clave SSH (obligatorias) |
| `HOSTS_RED` | IP de los equipos separadas por coma (obligatoria) |
| `DIR_RESPALDOS` | Carpeta de salida (opcional, `respaldos`) |
| `SYSLOG_HOST` / `SYSLOG_PORT` | Servidor Syslog central (opcionales) |

En Google Colab guarde las credenciales en *Secretos* y cárguelas con `google.colab.userdata`.

## Uso
```bash
export USER_ROUTER=usuario PASS_ROUTER=clave HOSTS_RED=192.0.2.11
python backup_config.py
```
El código de salida es `0` si todos los respaldos fueron exitosos y `1` en caso contrario.

## Pruebas sin equipos reales
La carpeta `simulacion/` contiene un módulo Netmiko simulado (hosts del rango de documentación
192.0.2.0/24):

```bash
PYTHONPATH=simulacion HOSTS_RED=192.0.2.11,192.0.2.12,192.0.2.13,192.0.2.14 python backup_config.py
```
- `192.0.2.11` responde y entrega una configuración de ejemplo
- `192.0.2.12` simula `NetmikoTimeoutException`
- `192.0.2.13` simula `NetmikoAuthenticationException`
- `192.0.2.14` simula un error inesperado (se registra el Traceback)

## Buenas prácticas aplicadas
Comentarios y docstrings, variables de entorno para credenciales, registro con hora UTC,
Traceback en el log (`logger.exception`), respaldos con permisos `600`, `.gitignore` para secretos.
