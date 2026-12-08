"""Persistencia SQLite. Cada caso de uso se confirma o revierte como una unidad."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path


class BaseDatos:
    def __init__(self, ruta):
        self.ruta = Path(ruta)
        self.ruta.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self.transaccion() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS usuario(
                    id INTEGER PRIMARY KEY, alias_hash BLOB NOT NULL UNIQUE,
                    sal BLOB NOT NULL, derivado BLOB NOT NULL, vueltas INTEGER NOT NULL,
                    rol TEXT NOT NULL CHECK(rol IN ('cliente','administrador')),
                    fallos INTEGER NOT NULL DEFAULT 0, bloqueo INTEGER NOT NULL DEFAULT 0
                );
                CREATE UNIQUE INDEX IF NOT EXISTS administrador_unico ON usuario(rol)
                    WHERE rol='administrador';
                CREATE TABLE IF NOT EXISTS destino(
                    id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, clave TEXT NOT NULL UNIQUE,
                    costo INTEGER NOT NULL CHECK(costo>0)
                );
                CREATE TABLE IF NOT EXISTS paquete(
                    id INTEGER PRIMARY KEY, nombre TEXT NOT NULL,
                    inicio TEXT NOT NULL, fin TEXT NOT NULL CHECK(fin>=inicio),
                    capacidad INTEGER NOT NULL CHECK(capacidad>0)
                );
                CREATE TABLE IF NOT EXISTS etapa(
                    paquete_id INTEGER NOT NULL REFERENCES paquete ON DELETE CASCADE,
                    destino_id INTEGER NOT NULL REFERENCES destino ON DELETE RESTRICT,
                    orden INTEGER NOT NULL, costo INTEGER NOT NULL CHECK(costo>0),
                    PRIMARY KEY(paquete_id, destino_id), UNIQUE(paquete_id, orden)
                );
                CREATE TABLE IF NOT EXISTS reserva(
                    id INTEGER PRIMARY KEY, usuario_id INTEGER NOT NULL REFERENCES usuario,
                    paquete_id INTEGER NOT NULL REFERENCES paquete,
                    plazas INTEGER NOT NULL CHECK(plazas>0), total INTEGER NOT NULL CHECK(total>0),
                    estado TEXT NOT NULL CHECK(estado IN ('vigente','cancelada'))
                );
                CREATE INDEX IF NOT EXISTS reserva_cupos ON reserva(paquete_id,estado);
                CREATE INDEX IF NOT EXISTS reserva_historial ON reserva(usuario_id,id);
            """)

    @contextmanager
    def transaccion(self, escritura=False):
        db = sqlite3.connect(self.ruta, timeout=8)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE" if escritura else "BEGIN")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

