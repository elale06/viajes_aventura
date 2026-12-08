"""Ejecuta la suite y deja un resultado legible, con fecha y versión de Python."""
import io
import platform
import unittest
from datetime import datetime, timezone
from pathlib import Path


def main():
    salida = io.StringIO()
    carpeta = Path(__file__).resolve().parent
    suite = unittest.defaultTestLoader.discover(str(carpeta), pattern="test_*.py")
    resultado = unittest.TextTestRunner(stream=salida, verbosity=2).run(suite)
    encabezado = ("Verificación de Viajes Aventura con datos ficticios\n"
                  f"Fecha UTC: {datetime.now(timezone.utc).isoformat()}\n"
                  f"Python: {platform.python_version()} | Sistema: {platform.system()}\n\n")
    texto = encabezado + salida.getvalue()
    destino = carpeta.parent / "evidencias" / "pruebas.txt"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(texto, encoding="utf-8")
    print(texto)
    return 0 if resultado.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
