"""Excepciones simuladas con los mismos nombres que Netmiko."""


class NetmikoTimeoutException(Exception):
    pass


class NetmikoAuthenticationException(Exception):
    pass
