"""Medición local reproducible. Ejecutar desde el directorio principal como módulo."""
from datetime import date
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from agencia import Agencia
from base import BaseDatos
from modelos import Cliente


def medir():
    with TemporaryDirectory() as carpeta:
        base = BaseDatos(Path(carpeta) / "carga.sqlite3")
        hoy = date.today().isoformat()
        with base.transaccion(True) as db:
            db.executemany("INSERT INTO destino VALUES(?,?,?,?)",
                           [(1,"Costa","costa",30000),(2,"Valle","valle",15000)])
            db.execute("INSERT INTO usuario VALUES(1,?,?,?,?,?,0,0)", (b"prueba",bytes(16),bytes(32),600000,"cliente"))
            db.executemany("INSERT INTO paquete VALUES(?,?,?,?,?)", ((i,f"Ruta {i}",hoy,hoy,10) for i in range(1,1001)))
            db.executemany("INSERT INTO etapa VALUES(?,?,?,?)",
                           ((i,d,d,c) for i in range(1,1001) for d,c in [(1,30000),(2,15000)]))
            db.executemany("INSERT INTO reserva(usuario_id,paquete_id,plazas,total,estado) VALUES(1,?,1,45000,'vigente')",
                           ((i,) for i in range(1,1001) for _ in range(5)))
        muestras = []
        for _ in range(5):
            inicio = perf_counter()
            filas = Agencia(base, Cliente(1)).paquetes(True)
            muestras.append((perf_counter() - inicio) * 1000)
            assert len(filas) == 1000 and all(p.libres == 5 and p.precio == 45000 for p in filas)
        print(f"1000 paquetes / 5000 reservas / 5 lecturas: mediana {median(muestras):.1f} ms; máximo {max(muestras):.1f} ms")


if __name__ == "__main__":
    medir()

