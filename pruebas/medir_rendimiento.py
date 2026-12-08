"""RNF-06: 100 paquetes y 500 reservas ficticias, sin tocar datos del usuario."""
import argparse
import json
import platform
import sqlite3
import sys
import tempfile
from datetime import date, timedelta, datetime, timezone
from pathlib import Path
from time import perf_counter

from aplicacion import Aplicacion
from DAO.UnidadTrabajo import UnidadTrabajo
from DTO.DetallePaquete import DetallePaquete
from DTO.Destino import Destino
from DTO.Paquete import Paquete
from DTO.Reserva import Reserva


def medir():
    with tempfile.TemporaryDirectory() as carpeta:
        app = Aplicacion(Path(carpeta) / "medicion.sqlite3")
        clave = "SoloParaMedicion2026!"
        cliente = app.acceso.registrar("Cliente Ficticio", "medicion@ejemplo.cl", clave)
        sesion = app.acceso.iniciar(cliente.correo, clave)
        inicio = date.today() + timedelta(days=30)
        termino = inicio + timedelta(days=3)
        with UnidadTrabajo(app.ruta) as unidad:
            a = unidad.destinos.agregar(Destino(None, "Valparaíso", "Chile", "27000"))
            b = unidad.destinos.agregar(Destino(None, "Olmué", "Chile", "18000"))
            detalles = [DetallePaquete(a, 1, "Valparaíso", "Chile", "27000"),
                        DetallePaquete(b, 2, "Olmué", "Chile", "18000")]
            for _ in range(100):
                paquete = Paquete(None, inicio, termino, 10, detalles)
                id = unidad.paquetes.agregar(paquete)
                for _ in range(5):
                    unidad.reservas.agregar(Reserva(None, cliente.id, id,
                        datetime.now(timezone.utc).isoformat(), paquete.precioActual, inicio, termino))
        muestras = {"consultar_paquetes": [], "consultar_historial": []}
        for _ in range(5):
            t = perf_counter()
            paquetes = app.paquetes.consultar(sesion)
            muestras["consultar_paquetes"].append(perf_counter() - t)
            t = perf_counter()
            historial = app.reservas.historial(sesion)
            muestras["consultar_historial"].append(perf_counter() - t)
        assert len(paquetes) == 100 and len(historial) == 500
        app.acceso.cerrar(sesion)
        return {"fecha_utc": datetime.now(timezone.utc).isoformat(),
                "python": platform.python_version(), "sistema": platform.system(),
                "sqlite": sqlite3.sqlite_version, "paquetes": 100, "reservas": 500,
                "repeticiones": 5, "limite_segundos": 2,
                "muestras_segundos": muestras,
                "maximos_segundos": {nombre: max(valores) for nombre, valores in muestras.items()},
                "cumple_RNF_06_en_este_equipo": all(max(v) <= 2 for v in muestras.values())}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--salida", type=Path)
    args = parser.parse_args()
    resultado = medir()
    contenido = json.dumps(resultado, indent=2, ensure_ascii=False)
    print(contenido)
    if args.salida:
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_text(contenido + "\n", encoding="utf-8")
    return 0 if resultado["cumple_RNF_06_en_este_equipo"] else 1


if __name__ == "__main__":
    sys.exit(main())
