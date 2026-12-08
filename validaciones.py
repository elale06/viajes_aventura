"""Reglas compartidas. No contiene SQL ni muestra menús."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation


def texto(valor, campo, minimo=1, maximo=120):
    if not isinstance(valor, str) or not valor.isprintable():
        raise ValueError(f"{campo}: ingresa texto sin caracteres de control.")
    valor = " ".join(valor.split())
    if not minimo <= len(valor) <= maximo:
        raise ValueError(f"{campo}: debe tener entre {minimo} y {maximo} caracteres.")
    return valor


def nombre_usuario(valor):
    valor = texto(valor, "Nombre", 2, 120)
    if not any(c.isalpha() for c in valor) or not all(c.isalpha() or c in " '-" for c in valor):
        raise ValueError("Nombre: usa letras y espacios; se permiten tildes, guiones y apóstrofes.")
    return valor


def correo_valido(valor):
    mensaje = "Correo: ingresa una dirección válida, por ejemplo cliente@ejemplo.cl."
    if not isinstance(valor, str):
        raise ValueError(mensaje)
    valor = valor.strip().lower()
    if len(valor) > 254 or valor.count("@") != 1:
        raise ValueError(mensaje)
    local, dominio = valor.split("@")
    permitidos = "abcdefghijklmnopqrstuvwxyz0123456789.!#$%&'*+/=?^_`{|}~-"
    if (not 1 <= len(local) <= 64 or any(c not in permitidos for c in local)
            or local.startswith(".") or local.endswith(".") or ".." in local):
        raise ValueError(mensaje)
    etiquetas = dominio.split(".")
    if (len(etiquetas) < 2 or len(dominio) > 253
            or not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", e) for e in etiquetas)
            or not re.fullmatch(r"[a-z]{2,63}", etiquetas[-1])):
        raise ValueError(mensaje)
    return valor


def entero_positivo(valor, campo="Cantidad"):
    if type(valor) is not int or not 1 <= valor <= 1_000_000:
        raise ValueError(f"{campo}: usa un entero entre 1 y 1000000.")
    return valor


def dinero(valor, maximo="1000000000"):
    try:
        if isinstance(valor, (float, bool)):
            raise ValueError("Costo: usa texto o Decimal, no números float.")
        resultado = Decimal(valor)
        if not resultado.is_finite() or not 0 <= resultado <= Decimal(maximo):
            raise ValueError(f"Importe: debe estar entre 0 y {maximo} CLP.")
        if resultado != resultado.quantize(Decimal("0.01")):
            raise ValueError("Costo: se permiten como máximo dos decimales.")
        return resultado.quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError):
        raise ValueError("Costo: ingresa un importe válido, sin separadores de miles.") from None


def a_centavos(valor):
    # Convierte importes a enteros sin usar float.
    return int(dinero(valor, "50000000000") * 100)


def desde_centavos(valor):
    return Decimal(valor) / Decimal(100)


def fecha(valor):
    if type(valor) is date:
        return valor
    try:
        if not isinstance(valor, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", valor):
            raise ValueError()
        return date.fromisoformat(valor)
    except ValueError:
        raise ValueError("Fecha: usa una fecha real en formato AAAA-MM-DD.") from None
