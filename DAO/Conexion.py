"""Conexion MySQL compartida por los DAO de cada operacion."""
import os
import pymysql
from pymysql.cursors import DictCursor


class Conexion:
    def __init__(self, configuracion):
        if not isinstance(configuracion, dict):
            raise ValueError("La conexion requiere la configuracion MySQL de main.py.")
        self.db = pymysql.connect(
            **configuracion, charset="utf8mb4", cursorclass=DictCursor,
            autocommit=False, connect_timeout=10, read_timeout=15, write_timeout=15
        )
        self.escritura = False

    def ejecuta_query(self, sql, valores=()):
        # Los valores se envian separados del SQL para evitar inyecciones.
        cursor = self.db.cursor()
        try:
            cursor.execute(sql, valores)
            return cursor
        except Exception:
            cursor.close()
            raise

    def iniciar(self, escritura=False):
        self.escritura = escritura
        with self.db.cursor() as cursor:
            cursor.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
        self.db.begin()

    def commit(self):
        self.db.commit()

    def rollback(self):
        self.db.rollback()

    def desconectar(self):
        self.db.close()

    @staticmethod
    def inicializar(configuracion):
        # Importar viajes_aventura.sql en phpMyAdmin antes del primer inicio.
        con = Conexion(configuracion)
        try:
            with con.db.cursor() as cursor:
                cursor.execute("SHOW TABLES")
                existentes = {next(iter(fila.values())) for fila in cursor.fetchall()}
            necesarias = {"usuario", "sesion", "destino", "paquete", "detalle_paquete", "reserva"}
            if not necesarias.issubset(existentes):
                raise ValueError("Faltan tablas. Importa viajes_aventura.sql en phpMyAdmin.")
        finally:
            con.desconectar()
