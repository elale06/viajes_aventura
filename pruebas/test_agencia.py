"""Pruebas reproducibles sobre bases temporales. Ejecutar desde ViajesAventura."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from datetime import date, timedelta
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
import threading
import unittest
from unittest.mock import patch

import main as cli
from agencia import Agencia
from base import BaseDatos
from modelos import Administrador, Cliente
from seguridad import Autenticacion


class PruebasAgencia(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.ruta = Path(self.temp.name) / "datos.sqlite3"
        self.base = BaseDatos(self.ruta)
        self.auth = Autenticacion(self.base)
        self.clave = "Frase de prueba local"
        # Las sesiones de catálogo usan cuentas sintéticas. Las pruebas de
        # autenticación ejercitan por separado la derivación real de 600 000 vueltas.
        with self.base.transaccion(True) as db:
            for i, rol in enumerate(("administrador","cliente","cliente"), 1):
                db.execute("INSERT INTO usuario(id,alias_hash,sal,derivado,vueltas,rol) VALUES(?,?,?,?,?,?)",
                           (i, bytes([i]), bytes(16), bytes(32), 600000, rol))
        self.admin = Agencia(self.base, Administrador(1))
        self.cliente = Agencia(self.base, Cliente(2))
        self.otro = Agencia(self.base, Cliente(3))
        self.a = self.admin.guardar_destino("Olmué", 18000)
        self.b = self.admin.guardar_destino("Valparaíso", 27000)
        self.fecha = (date.today() + timedelta(days=10)).isoformat()
        self.pkg = self.admin.guardar_paquete("Costa y valle", self.fecha, self.fecha, 3, [self.b, self.a])

    def test_acceso(self):
        self.auth.registrar("viajera", self.clave)
        self.assertIsInstance(self.auth.ingresar(" VIAJERA ", self.clave), Cliente)
        for alias, clave in [("viajera", "incorrecta"), ("desconocido", self.clave), ("!", "x"), ("viajera","")]:
            with self.assertRaisesRegex(ValueError, "Acceso denegado"):
                self.auth.ingresar(alias, clave)

    def test_registro(self):
        for alias, clave in [("a", self.clave), ("normal", "corta"), ("normal", " " * 12), ("normal", "x" * 129)]:
            with self.assertRaises(ValueError):
                self.auth.registrar(alias, clave)
        self.auth.registrar("viajera", self.clave)
        with self.assertRaises(ValueError):
            self.auth.registrar("VIAJERA", self.clave)
        with self.assertRaises(ValueError):
            self.auth.inicializar_admin("otra_admin", self.clave)

    def test_credenciales(self):
        for alias in ("perfiluno", "perfildos"):
            self.auth.registrar(alias, self.clave)
        with self.base.transaccion() as db:
            cuentas = db.execute("SELECT sal,derivado,vueltas FROM usuario WHERE id>3").fetchall()
        self.assertNotEqual(cuentas[0]["sal"], cuentas[1]["sal"])
        self.assertNotEqual(cuentas[0]["derivado"], cuentas[1]["derivado"])
        self.assertEqual(cuentas[0]["vueltas"], 600000)
        self.assertNotIn(self.clave.encode(), self.ruta.read_bytes())
        self.assertNotIn(b"perfiluno", self.ruta.read_bytes())

    def test_bloqueo(self):
        self.auth.registrar("viajera", self.clave)
        with patch("seguridad.time.time", return_value=10000):
            for _ in range(5):
                with self.assertRaises(ValueError):
                    self.auth.ingresar("viajera", "clave incorrecta")
            with self.assertRaises(ValueError):
                self.auth.ingresar("viajera", self.clave)
        with patch("seguridad.time.time", return_value=10301):
            self.assertIsInstance(self.auth.ingresar("viajera", self.clave), Cliente)

    def test_roles(self):
        for operacion in (lambda: self.cliente.guardar_destino("Limache", 5000),
                          lambda: self.cliente.eliminar_destino(self.a),
                          lambda: self.cliente.guardar_paquete("Otro", self.fecha, self.fecha, 2, [self.a,self.b]),
                          lambda: self.cliente.eliminar_paquete(self.pkg)):
            with self.assertRaises(PermissionError):
                operacion()

    def test_destinos(self):
        d = self.admin.guardar_destino("La Ligua", 15000)
        self.admin.guardar_destino("La Ligua centro", 18000, d)
        self.assertTrue(any(x.nombre == "La Ligua centro" and x.costo == 18000 for x in self.admin.destinos()))
        self.admin.eliminar_destino(d)
        self.assertNotIn(d, [x.id for x in self.admin.destinos()])
        for nombre, costo in [("OLMUÉ", 10), ("", 1), ("Otro", -1), ("Otro", 1.5)]:
            with self.assertRaises(ValueError):
                self.admin.guardar_destino(nombre, costo)
        with self.assertRaises(ValueError):
            self.admin.eliminar_destino(self.a)

    def test_paquetes(self):
        p = self.cliente.paquetes(True)[0]
        self.assertEqual((p.precio, p.recorrido), (45000, "Valparaíso → Olmué"))
        self.admin.guardar_destino("Olmué", 30000, self.a)
        self.assertEqual(self.cliente.paquetes()[0].precio, 45000)
        self.admin.guardar_paquete("Ruta revisada", self.fecha, self.fecha, 5, [self.a,self.b], self.pkg)
        p = self.cliente.paquetes()[0]
        self.assertEqual((p.libres,p.precio,p.recorrido), (5,57000,"Olmué → Valparaíso"))
        self.admin.eliminar_paquete(self.pkg)
        self.assertEqual(self.cliente.paquetes(), [])

    def test_validacion_paquete(self):
        ayer = (date.today() - timedelta(days=1)).isoformat()
        for ini, fin, cap, ids in [(ayer,self.fecha,3,[self.a,self.b]), (self.fecha,ayer,3,[self.a,self.b]),
                ("invalida",self.fecha,3,[self.a,self.b]), (self.fecha,self.fecha,0,[self.a,self.b]),
                (self.fecha,self.fecha,1,[self.a]), (self.fecha,self.fecha,1,[self.a,self.a])]:
            with self.assertRaises(ValueError):
                self.admin.guardar_paquete("Ruta", ini, fin, cap, ids)

    def test_rollback(self):
        antes = self.cliente.paquetes()
        with self.assertRaises(ValueError):
            self.admin.guardar_paquete("Cambio", self.fecha, self.fecha, 100, [self.a,999], self.pkg)
        self.assertEqual(antes, self.cliente.paquetes())

    def test_reserva(self):
        r = self.cliente.reservar(self.pkg, 3)
        self.assertEqual(self.cliente.paquetes(True), [])
        self.assertEqual(self.cliente.historial()[0].total, 135000)
        self.cliente.cambiar_plazas(r, 2)
        self.assertEqual(self.cliente.historial()[0].total, 90000)
        with self.assertRaises(ValueError):
            self.otro.reservar(self.pkg, 2)
        self.cliente.cancelar(r)
        self.assertEqual(self.cliente.paquetes(True)[0].libres, 3)
        self.assertEqual(self.cliente.historial()[0].estado, "cancelada")
        with self.assertRaises(ValueError):
            self.cliente.cancelar(r)
        with self.assertRaises(ValueError):
            self.admin.eliminar_paquete(self.pkg)
        with self.assertRaises(ValueError):
            self.admin.guardar_paquete("Cambio", self.fecha,self.fecha,4,[self.a,self.b],self.pkg)

    def test_privacidad(self):
        r = self.cliente.reservar(self.pkg, 1)
        self.assertEqual(self.otro.historial(), [])
        for accion in [lambda: self.otro.cancelar(r), lambda: self.otro.cambiar_plazas(r, 2)]:
            with self.assertRaises(ValueError):
                accion()
        self.assertEqual(self.cliente.historial()[0].plazas, 1)

    def test_oferta_modificada(self):
        oferta = self.cliente.paquetes(True)[0]
        self.admin.guardar_destino("Olmué", 35000, self.a)
        self.admin.guardar_paquete("Costa y valle", self.fecha, self.fecha, 3, [self.b,self.a], self.pkg)
        with self.assertRaisesRegex(ValueError, "oferta cambió"):
            self.cliente.reservar(self.pkg, 1, oferta)
        self.assertEqual(self.cliente.historial(), [])

    def test_viajes_pasados(self):
        r = self.cliente.reservar(self.pkg, 1)
        with patch("agencia.date", wraps=date) as reloj:
            reloj.today.return_value = date.today() + timedelta(days=11)
            self.assertFalse(self.cliente.paquetes(True))
            for accion in (lambda: self.otro.reservar(self.pkg, 1),
                           lambda: self.cliente.cambiar_plazas(r, 2), lambda: self.cliente.cancelar(r)):
                with self.assertRaises(ValueError):
                    accion()

    def test_concurrencia(self):
        barrera = threading.Barrier(2)
        def comprar(cliente):
            barrera.wait(timeout=5)
            try:
                cliente.reservar(self.pkg, 3)
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(max_workers=2) as grupo:
            self.assertEqual(sorted(grupo.map(comprar, (self.cliente,self.otro))), [False,True])
        self.assertEqual(self.cliente.paquetes()[0].libres, 0)

    def test_reapertura(self):
        r = self.cliente.reservar(self.pkg, 2)
        nueva = Agencia(BaseDatos(self.ruta), Cliente(2))
        self.assertEqual((nueva.historial()[0].id,nueva.historial()[0].total), (r,90000))
        with nueva.base.transaccion() as db:
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM paquete WHERE id=?", (self.pkg,))

    def test_consola(self):
        ruta = str(Path(self.temp.name) / "consola.sqlite3")
        def ejecutar(args, entradas, claves):
            salida = StringIO()
            with patch("sys.argv", ["main.py","--base",ruta,*args]), patch("builtins.input", side_effect=entradas), \
                    patch("getpass.getpass", side_effect=claves), redirect_stdout(salida):
                cli.main()
            return salida.getvalue()
        self.assertIn("Cuenta creada", ejecutar(["--crear-admin"], ["operador"], [self.clave]*2))
        admin = ["1","operador","8","Olmué","18000","8","Valparaíso","27000","12",
                 "Costa y valle",self.fecha,self.fecha,"3","2,1","11","0","0"]
        self.assertIn("45.000 CLP", ejecutar([], admin, [self.clave]))
        cliente = ["2","viajera","1","viajera","1","2","1","2","s","3","0","0"]
        salida = ejecutar([], cliente, [self.clave]*3)
        self.assertIn("Reserva 1 confirmada", salida)
        self.assertIn("90.000 CLP", salida)


if __name__ == "__main__":
    unittest.main()

