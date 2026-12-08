"""Casos de uso del catálogo, la disponibilidad y las reservas."""
import sqlite3
from datetime import date

from modelos import Destino, Paquete, Reserva


def nombre_valido(valor):
    if not valor.isprintable():
        raise ValueError("El nombre contiene caracteres de control.")
    valor = " ".join(valor.split())
    if not 2 <= len(valor) <= 80:
        raise ValueError("El nombre debe tener entre 2 y 80 caracteres.")
    return valor


def entero(valor, maximo, campo):
    if type(valor) is not int or not 1 <= valor <= maximo:
        raise ValueError(f"{campo} debe ser un entero entre 1 y {maximo}.")
    return valor


class Agencia:
    def __init__(self, base, usuario):
        self.base = base
        self.usuario = usuario

    def _administrar(self):
        if not self.usuario.puede_administrar():
            raise PermissionError("Esta operación requiere una cuenta de administración.")

    def destinos(self):
        with self.base.transaccion() as db:
            return [Destino(*fila) for fila in db.execute(
                "SELECT id,nombre,costo FROM destino ORDER BY clave")]

    def guardar_destino(self, nombre, costo, destino_id=None):
        self._administrar()
        nombre = nombre_valido(nombre)
        datos = (nombre, nombre.casefold(), entero(costo, 100_000_000, "El costo en CLP"))
        try:
            with self.base.transaccion(True) as db:
                if destino_id is None:
                    return db.execute("INSERT INTO destino(nombre,clave,costo) VALUES(?,?,?)", datos).lastrowid
                cursor = db.execute("UPDATE destino SET nombre=?,clave=?,costo=? WHERE id=?", (*datos, destino_id))
                if not cursor.rowcount:
                    raise ValueError("Destino inexistente.")
                return destino_id
        except sqlite3.IntegrityError:
            raise ValueError("Ya existe un destino con ese nombre.") from None

    def eliminar_destino(self, destino_id):
        self._administrar()
        try:
            with self.base.transaccion(True) as db:
                if not db.execute("DELETE FROM destino WHERE id=?", (destino_id,)).rowcount:
                    raise ValueError("Destino inexistente.")
        except sqlite3.IntegrityError:
            raise ValueError("El destino pertenece a un itinerario y debe conservarse.") from None

    @staticmethod
    def _editable(db, paquete_id):
        if not db.execute("SELECT 1 FROM paquete WHERE id=?", (paquete_id,)).fetchone():
            raise ValueError("Paquete inexistente.")
        if db.execute("SELECT 1 FROM reserva WHERE paquete_id=? LIMIT 1", (paquete_id,)).fetchone():
            raise ValueError("El paquete tiene historial de reservas y debe conservarse.")

    def guardar_paquete(self, nombre, inicio, fin, capacidad, destinos, paquete_id=None):
        self._administrar()
        nombre = nombre_valido(nombre)
        try:
            salida, regreso = date.fromisoformat(inicio), date.fromisoformat(fin)
        except ValueError:
            raise ValueError("Ingresa fechas válidas en formato AAAA-MM-DD.") from None
        if salida < date.today() or regreso < salida:
            raise ValueError("La salida debe ser hoy o después y el regreso debe ser igual o posterior.")
        entero(capacidad, 10000, "La capacidad")
        if not 2 <= len(destinos) <= 50 or len(set(destinos)) != len(destinos):
            raise ValueError("Elige entre 2 y 50 destinos distintos, en orden de visita.")
        datos = (nombre, salida.isoformat(), regreso.isoformat(), capacidad)
        with self.base.transaccion(True) as db:
            if paquete_id is None:
                paquete_id = db.execute(
                    "INSERT INTO paquete(nombre,inicio,fin,capacidad) VALUES(?,?,?,?)", datos).lastrowid
            else:
                self._editable(db, paquete_id)
                db.execute("UPDATE paquete SET nombre=?,inicio=?,fin=?,capacidad=? WHERE id=?", (*datos, paquete_id))
                db.execute("DELETE FROM etapa WHERE paquete_id=?", (paquete_id,))
            for orden, destino_id in enumerate(destinos, 1):
                cursor = db.execute("""
                    INSERT INTO etapa(paquete_id,destino_id,orden,costo)
                    SELECT ?,id,?,costo FROM destino WHERE id=?
                """, (paquete_id, orden, destino_id))
                if not cursor.rowcount:
                    raise ValueError("Uno de los destinos seleccionados no existe.")
            return paquete_id

    def eliminar_paquete(self, paquete_id):
        self._administrar()
        with self.base.transaccion(True) as db:
            self._editable(db, paquete_id)
            db.execute("DELETE FROM paquete WHERE id=?", (paquete_id,))

    def paquetes(self, disponibles=False):
        with self.base.transaccion() as db:
            filas = db.execute("""
                WITH itinerario AS (
                    SELECT e.paquete_id,e.costo,d.nombre
                    FROM etapa e JOIN destino d ON d.id=e.destino_id
                    ORDER BY e.paquete_id,e.orden
                ), ruta AS (
                    SELECT paquete_id,SUM(costo) precio,GROUP_CONCAT(nombre,' → ') recorrido
                    FROM itinerario GROUP BY paquete_id
                ), ventas AS (
                    SELECT paquete_id,SUM(plazas) vendidas FROM reserva
                    WHERE estado='vigente' GROUP BY paquete_id
                )
                SELECT p.id,p.nombre,p.inicio,p.fin,p.capacidad,p.capacidad-COALESCE(v.vendidas,0) libres,
                       r.precio,r.recorrido FROM paquete p JOIN ruta r ON r.paquete_id=p.id
                LEFT JOIN ventas v ON v.paquete_id=p.id
                WHERE ?=0 OR (p.inicio>=? AND p.capacidad>COALESCE(v.vendidas,0))
                ORDER BY p.inicio,p.id
            """, (int(disponibles), date.today().isoformat()))
            return [Paquete(*fila) for fila in filas]

    def historial(self):
        with self.base.transaccion() as db:
            return [Reserva(*fila) for fila in db.execute("""
                SELECT r.id,p.nombre,p.inicio,r.plazas,r.total,r.estado
                FROM reserva r JOIN paquete p ON p.id=r.paquete_id
                WHERE r.usuario_id=? ORDER BY r.id DESC
            """, (self.usuario.id,))]

    def _reserva_propia(self, db, reserva_id):
        fila = db.execute("""
            SELECT r.paquete_id,p.inicio,r.estado FROM reserva r JOIN paquete p ON p.id=r.paquete_id
            WHERE r.id=? AND r.usuario_id=?
        """, (reserva_id, self.usuario.id)).fetchone()
        if not fila:
            raise ValueError("Reserva inexistente en tu historial.")
        if fila["estado"] != "vigente" or fila["inicio"] < date.today().isoformat():
            raise ValueError("Solo puedes cambiar reservas vigentes hasta el día de salida.")
        return fila["paquete_id"]

    def _asignar(self, db, paquete_id, plazas, reserva_id=None):
        entero(plazas, 10000, "Las plazas")
        paquete = db.execute("SELECT inicio,capacidad FROM paquete WHERE id=?", (paquete_id,)).fetchone()
        if not paquete or paquete["inicio"] < date.today().isoformat():
            raise ValueError("Paquete inexistente o fuera de fecha.")
        usadas = db.execute("""
            SELECT COALESCE(SUM(plazas),0) FROM reserva
            WHERE paquete_id=? AND estado='vigente' AND id!=?
        """, (paquete_id, reserva_id or 0)).fetchone()[0]
        if plazas > paquete["capacidad"] - usadas:
            raise ValueError("No hay suficientes plazas disponibles.")
        precio = db.execute("SELECT SUM(costo) FROM etapa WHERE paquete_id=?", (paquete_id,)).fetchone()[0]
        return plazas * precio

    def reservar(self, paquete_id, plazas, oferta=None):
        with self.base.transaccion(True) as db:
            total = self._asignar(db, paquete_id, plazas)
            if oferta is not None:
                ficha = db.execute("SELECT nombre,inicio,fin FROM paquete WHERE id=?", (paquete_id,)).fetchone()
                etapas = db.execute("""
                    SELECT d.nombre FROM etapa e JOIN destino d ON d.id=e.destino_id
                    WHERE e.paquete_id=? ORDER BY e.orden
                """, (paquete_id,))
                recorrido = " → ".join(fila[0] for fila in etapas)
                if (tuple(ficha) != (oferta.nombre, oferta.inicio, oferta.fin)
                        or recorrido != oferta.recorrido or total != plazas * oferta.precio):
                    raise ValueError("La oferta cambió. Revisa el paquete antes de confirmar.")
            return db.execute("""
                INSERT INTO reserva(usuario_id,paquete_id,plazas,total,estado) VALUES(?,?,?,?,'vigente')
            """, (self.usuario.id, paquete_id, plazas, total)).lastrowid

    def cambiar_plazas(self, reserva_id, plazas):
        with self.base.transaccion(True) as db:
            paquete_id = self._reserva_propia(db, reserva_id)
            total = self._asignar(db, paquete_id, plazas, reserva_id)
            db.execute("UPDATE reserva SET plazas=?,total=? WHERE id=?", (plazas, total, reserva_id))

    def cancelar(self, reserva_id):
        with self.base.transaccion(True) as db:
            self._reserva_propia(db, reserva_id)
            db.execute("UPDATE reserva SET estado='cancelada' WHERE id=?", (reserva_id,))

