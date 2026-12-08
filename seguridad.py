"""Credenciales: PBKDF2 con sal aleatoria y comparación segura."""
import hashlib
import hmac
import secrets
import unicodedata

ITERACIONES = 600_000
LONGITUD_MINIMA = 8
LONGITUD_MAXIMA = 128


def validar_clave(clave):
    if not isinstance(clave, str):
        raise ValueError("Contraseña: ingresa una contraseña válida.")
    faltantes = []
    if not LONGITUD_MINIMA <= len(clave) <= LONGITUD_MAXIMA:
        faltantes.append("entre 8 y 128 caracteres")
    if not any(c.isupper() for c in clave):
        faltantes.append("una mayúscula")
    if not any(c.islower() for c in clave):
        faltantes.append("una minúscula")
    if not any(c in "0123456789" for c in clave):
        faltantes.append("un número")
    if not any(unicodedata.category(c)[0] in "PS" for c in clave):
        faltantes.append("un carácter especial (por ejemplo @, # o !)")
    if any(c.isspace() for c in clave) or not clave.isprintable():
        faltantes.append("no incluir espacios ni caracteres de control")
    if faltantes:
        raise ValueError("Contraseña: falta cumplir: " + "; ".join(faltantes) + ".")


def derivar(clave, sal, iteraciones=ITERACIONES):
    return hashlib.pbkdf2_hmac("sha256", clave.encode("utf-8"), sal, iteraciones)


def proteger(clave):
    validar_clave(clave)
    sal = secrets.token_bytes(16)
    return derivar(clave, sal), sal, ITERACIONES


def verificar(clave, derivado, sal, iteraciones):
    if not isinstance(clave, str) or not 1 <= len(clave) <= LONGITUD_MAXIMA:
        return False
    calculado = derivar(clave, sal, iteraciones)
    return hmac.compare_digest(calculado, derivado)


def nueva_sesion():
    return secrets.token_urlsafe(32)


def resumen_sesion(token):
    # La base guarda el resumen del token, no el token que usa la interfaz.
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
