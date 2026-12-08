import io
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from aplicacion import Aplicacion
from DAO.UnidadTrabajo import UnidadTrabajo
from DTO.Usuario import Usuario
from DTO.Cliente import Cliente
from DTO.Administrador import Administrador
from DTO.DatosDestino import DatosDestino
from DTO.DatosPaquete import DatosPaquete
from DTO.DetallePaquete import DetallePaquete
from DTO.Paquete import Paquete
from DTO.Rol import Rol
from DTO.Sesion import Sesion
from menus import menu_principal
from servicios.ServicioAcceso import ERROR_ACCESO

CLAVE = "PruebaFicticia2026!"


class PruebasSistema(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.carpeta = tempfile.TemporaryDirectory()
        cls.plantilla = Path(cls.carpeta.name) / "plantilla.sqlite3"
        app = Aplicacion(cls.plantilla)
        app.acceso.crearAdministrador("Administrador ficticio", "admin@ejemplo.cl", CLAVE)
        app.acceso.registrar("Cliente Uno", "uno@ejemplo.cl", CLAVE)
        app.acceso.registrar("Cliente Dos", "dos@ejemplo.cl", CLAVE)
        cls.sesiones = [app.acceso.iniciar(correo, CLAVE) for correo in
                        ("admin@ejemplo.cl", "uno@ejemplo.cl", "dos@ejemplo.cl")]

    @classmethod
    def tearDownClass(cls):
        cls.carpeta.cleanup()

    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.ruta = Path(self.temporal.name) / "prueba.sqlite3"
        shutil.copyfile(self.plantilla, self.ruta)
        self.app = Aplicacion(self.ruta)
        self.admin, self.uno, self.dos = [Sesion(s.id, s.usuario, int(time.time()) + 7200)
                                         for s in self.sesiones]
        self.inicio = date.today() + timedelta(days=20)
        self.termino = self.inicio + timedelta(days=3)

    def tearDown(self):
        self.temporal.cleanup()

    def preparar(self, cupos=2):
        a = self.app.destinos.registrar(self.admin, DatosDestino("Valparaíso", "Región de Valparaíso", "27000"))
        b = self.app.destinos.registrar(self.admin, DatosDestino("Olmué", "Región de Valparaíso", "18000.10"))
        datos = DatosPaquete([a.id, b.id], self.inicio, self.termino, cupos)
        return self.app.paquetes.crear(self.admin, datos)

    def test_registro_normaliza_correo_y_asigna_cliente(self):
        u = self.app.acceso.registrar("Cliente Nuevo", "  NUEVO@Ejemplo.CL ", CLAVE)
        self.assertIsInstance(u, Cliente)
        self.assertEqual(u.correo, "nuevo@ejemplo.cl")
        self.assertIsInstance(self.app.acceso.iniciar("NUEVO@EJEMPLO.CL", CLAVE).usuario, Cliente)

    def test_correo_duplicado_no_crea_otra_cuenta(self):
        with self.assertRaises(ValueError):
            self.app.acceso.registrar("Repetido", " UNO@EJEMPLO.CL ", CLAVE)
        with UnidadTrabajo(self.ruta, False) as u:
            self.assertEqual(len(u.usuarios.listar()), 3)

    def test_registro_rechaza_datos_invalidos(self):
        for nombre, correo, clave in (("", "nuevo@ejemplo.cl", CLAVE),
                                     ("Nuevo", "invalido", CLAVE),
                                     ("Nuevo", "nuevo@ejemplo.cl", "corta"),
                                     ("Nuevo", "nuevo@ejemplo.cl", " " * 12)):
            with self.subTest(nombre=nombre, correo=correo):
                with self.assertRaises(ValueError):
                    self.app.acceso.registrar(nombre, correo, clave)

    def test_un_solo_administrador_por_base(self):
        with self.assertRaises(ValueError):
            self.app.acceso.crearAdministrador("Otro", "otro@ejemplo.cl", CLAVE)

    def test_credenciales_incorrectas_y_desconocidas_error_generico(self):
        for correo in ("uno@ejemplo.cl", "nadie@ejemplo.cl", "correo inválido"):
            with self.assertRaisesRegex(ValueError, "Acceso denegado"):
                self.app.acceso.iniciar(correo, "Incorrecta2026!")

    def test_bloqueo_tras_cinco_fallos_y_recuperacion(self):
        for _ in range(5):
            with self.assertRaises(ValueError):
                self.app.acceso.iniciar("uno@ejemplo.cl", "Incorrecta2026!")
        with self.assertRaises(ValueError):
            self.app.acceso.iniciar("uno@ejemplo.cl", CLAVE)
        with patch("servicios.ServicioAcceso.time.time", return_value=time.time() + 301):
            s = self.app.acceso.iniciar("uno@ejemplo.cl", CLAVE)
            self.assertEqual(s.usuario.correo, "uno@ejemplo.cl")

    def test_credenciales_protegidas_y_sal_independiente(self):
        with UnidadTrabajo(self.ruta, False) as u:
            filas = u.con.ejecuta_query("SELECT * FROM usuario").fetchall()
        self.assertEqual(len({f["sal"] for f in filas}), 3)
        self.assertEqual(len({f["hash_clave"] for f in filas}), 3)
        for fila in filas:
            self.assertNotEqual(fila["hash_clave"], CLAVE.encode())
            self.assertGreaterEqual(fila["iteraciones"], 600000)
            self.assertGreaterEqual(len(fila["sal"]), 16)
        self.assertNotIn(CLAVE.encode(), self.ruta.read_bytes())

    def test_sesion_no_se_guarda_en_claro(self):
        with UnidadTrabajo(self.ruta, False) as u:
            ids = [f[0] for f in u.con.ejecuta_query("SELECT id FROM sesion")]
        self.assertNotIn(self.uno.id, ids)

    def test_cerrar_sesion_invalida_incluso_una_copia(self):
        copia = Sesion(self.uno.id, self.uno.usuario, int(time.time()) + 7200)
        self.app.acceso.cerrar(self.uno)
        for sesion in (self.uno, copia):
            with self.assertRaises(PermissionError):
                self.app.paquetes.consultar(sesion)

    def test_sesion_inexistente_y_expirada(self):
        falsa = Sesion("token-inventado", self.admin.usuario, int(time.time()) + 7200)
        expirada = Sesion(self.uno.id, self.uno.usuario, int(time.time()) - 1)
        for sesion in (None, falsa, expirada):
            with self.assertRaises(PermissionError):
                self.app.acceso.autorizar(sesion)

    def test_no_confia_en_rol_enviado_por_interfaz(self):
        falsa = Sesion(self.uno.id, self.admin.usuario, int(time.time()) + 7200)
        with self.assertRaises(PermissionError):
            self.app.destinos.registrar(falsa, DatosDestino("Destino", "Chile", "100"))

    def test_administrador_no_puede_reservar_como_cliente(self):
        p = self.preparar()
        with self.assertRaises(PermissionError):
            self.app.reservas.reservar(self.admin, p.id)

    def test_cliente_no_puede_gestionar_ni_listar_catalogo_administrativo(self):
        acciones = [lambda: self.app.destinos.listar(self.uno),
                    lambda: self.app.destinos.registrar(self.uno, DatosDestino("A", "Chile", "1")),
                    lambda: self.app.destinos.eliminar(self.uno, 1),
                    lambda: self.app.paquetes.listarAdministracion(self.uno)]
        for accion in acciones:
            with self.assertRaises(PermissionError):
                accion()

    def test_crud_destino_sin_asociaciones(self):
        d = self.app.destinos.registrar(self.admin, DatosDestino("Destino", "Chile", "0"))
        self.assertEqual(self.app.destinos.listar(self.admin)[0].costoBase, Decimal("0"))
        self.app.destinos.modificar(self.admin, d.id, DatosDestino("Otro", "Sur", "10.25"))
        self.assertEqual(self.app.destinos.listar(self.admin)[0].nombre, "Otro")
        self.app.destinos.eliminar(self.admin, d.id)
        self.assertEqual(self.app.destinos.listar(self.admin), [])

    def test_rechazo_destino_invalido_conserva_datos(self):
        d = self.app.destinos.registrar(self.admin, DatosDestino("Destino", "Chile", "20"))
        for costo in ("-1", "NaN", "Infinity", "abc", "1.001", True, 1.1):
            with self.assertRaises(ValueError):
                self.app.destinos.modificar(self.admin, d.id, DatosDestino("Cambio", "Sur", costo))
        self.assertEqual(self.app.destinos.listar(self.admin)[0].nombre, "Destino")

    def test_sql_parametrizado_con_texto_que_parece_sql(self):
        nombre = "Olmué'); DROP TABLE destino; --"
        self.app.destinos.registrar(self.admin, DatosDestino(nombre, "Chile", "10"))
        self.assertEqual(self.app.destinos.listar(self.admin)[0].nombre, nombre)

    def test_destino_inexistente_y_asociado(self):
        p = self.preparar()
        for id in (9999, p.detalles[0].destinoId):
            with self.assertRaises(ValueError):
                self.app.destinos.eliminar(self.admin, id)

    def test_paquete_precio_decimal_y_dos_destinos(self):
        p = self.preparar()
        self.assertEqual(p.calcularPrecio(), Decimal("45000.10"))
        self.assertEqual(len(p.detalles), 2)
        self.assertEqual(p.cuposDisponibles, 2)
        self.assertTrue(p.estaDisponible())

    def test_validaciones_paquete_no_dejan_registros_parciales(self):
        p = self.preparar()
        ids = [d.destinoId for d in p.detalles]
        casos = [DatosPaquete([ids[0]], self.inicio, self.termino, 2),
                 DatosPaquete([ids[0], ids[0]], self.inicio, self.termino, 2),
                 DatosPaquete([ids[0], 999], self.inicio, self.termino, 2),
                 DatosPaquete(ids, self.inicio, self.inicio, 2),
                 DatosPaquete(ids, "2026-02-30", self.termino, 2),
                 DatosPaquete(ids, self.inicio, self.termino, 0),
                 DatosPaquete(ids, self.inicio, self.termino, 1.5),
                 DatosPaquete(ids, self.inicio, self.termino, True)]
        for datos in casos:
            with self.assertRaises(ValueError):
                self.app.paquetes.crear(self.admin, datos)
        self.assertEqual(len(self.app.paquetes.listarAdministracion(self.admin)), 1)

    def test_modificar_catalogo_no_altera_condiciones_acordadas(self):
        p = self.preparar()
        d = p.detalles[0]
        self.app.destinos.modificar(self.admin, d.destinoId, DatosDestino("Nombre nuevo", "Sur", "1"))
        actual = self.app.paquetes.consultar(self.uno)[0]
        self.assertEqual(actual.precioActual, p.precioActual)
        self.assertEqual(actual.detalles[0].nombreAcordado, d.nombreAcordado)
        self.assertEqual(actual.detalles[0].ubicacionAcordada, d.ubicacionAcordada)

    def test_editar_y_eliminar_paquete_sin_reservas(self):
        p = self.preparar()
        ids = [d.destinoId for d in p.detalles]
        datos = DatosPaquete(ids, self.inicio + timedelta(days=1), self.termino + timedelta(days=1), 4)
        actual = self.app.paquetes.modificar(self.admin, p.id, datos)
        self.assertEqual(actual.cuposTotales, 4)
        self.app.paquetes.eliminar(self.admin, p.id)
        self.assertEqual(self.app.paquetes.consultar(self.uno), [])
        self.assertEqual(len(self.app.destinos.listar(self.admin)), 2)

    def test_cambiar_seleccion_recalcula_y_conserva_decimales(self):
        p = self.preparar()
        c = self.app.destinos.registrar(self.admin, DatosDestino("Quilpué", "Chile", "10.25"))
        datos = DatosPaquete([p.detalles[0].destinoId, c.id], self.inicio, self.termino, 2)
        actual = self.app.paquetes.modificar(self.admin, p.id, datos)
        self.assertEqual(actual.precioActual, Decimal("27010.25"))

    def test_reservar_guarda_importe_fechas_titular_y_consume_un_cupo(self):
        p = self.preparar()
        r = self.app.reservas.reservar(self.uno, p.id)
        self.assertEqual(r.clienteId, self.uno.usuario.id)
        self.assertEqual(r.importeConfirmado, p.precioActual)
        self.assertEqual(r.inicioContratado, p.fechaInicio)
        self.assertEqual(self.app.paquetes.consultar(self.uno)[0].cuposDisponibles, 1)

    def test_historial_exclusivo_y_vacio(self):
        p = self.preparar()
        r = self.app.reservas.reservar(self.uno, p.id)
        self.assertEqual(self.app.reservas.historial(self.dos), [])
        self.assertEqual(self.app.reservas.historial(self.uno)[0].id, r.id)
        self.assertTrue(self.uno.usuario.esTitular(r))

    def test_cupos_agotados_no_registran_mas_reservas(self):
        p = self.preparar(cupos=1)
        self.app.reservas.reservar(self.uno, p.id)
        with self.assertRaises(ValueError):
            self.app.reservas.reservar(self.dos, p.id)
        self.assertEqual(self.app.reservas.historial(self.dos), [])
        self.assertEqual(self.app.paquetes.consultar(self.uno)[0].cuposDisponibles, 0)

    def test_no_reservar_en_dia_de_inicio_ni_viajes_pasados(self):
        p = self.preparar()
        ids = [d.destinoId for d in p.detalles]
        for inicio in (date.today(), date.today() - timedelta(days=1)):
            q = self.app.paquetes.crear(self.admin, DatosPaquete(ids, inicio, inicio + timedelta(days=2), 1))
            with self.assertRaises(ValueError):
                self.app.reservas.reservar(self.uno, q.id)

    def test_reservado_solo_admite_aumentar_cupos(self):
        p = self.preparar()
        r = self.app.reservas.reservar(self.uno, p.id)
        ids = [d.destinoId for d in p.detalles]
        with self.assertRaises(ValueError):
            self.app.paquetes.eliminar(self.admin, p.id)
        for datos in (DatosPaquete(ids, self.inicio, self.termino, 1),
                      DatosPaquete(ids[::-1], self.inicio, self.termino, 3),
                      DatosPaquete(ids, self.inicio + timedelta(days=1), self.termino, 3)):
            with self.assertRaises(ValueError):
                self.app.paquetes.modificar(self.admin, p.id, datos)
        nuevo = self.app.paquetes.modificar(self.admin, p.id, DatosPaquete(ids, self.inicio, self.termino, 3))
        self.assertEqual(nuevo.cuposDisponibles, 2)
        self.assertEqual(self.app.reservas.historial(self.uno)[0].importeConfirmado, r.importeConfirmado)

    def test_oferta_modificada_exige_nueva_confirmacion(self):
        p = self.preparar()
        ids = [d.destinoId for d in p.detalles]
        self.app.paquetes.modificar(self.admin, p.id,
                                    DatosPaquete(ids, self.inicio + timedelta(days=1), self.termino, 2))
        with self.assertRaises(ValueError):
            self.app.reservas.reservar(self.uno, p.id, oferta=p)
        self.assertEqual(self.app.reservas.historial(self.uno), [])

    def test_dos_conexiones_disputan_el_ultimo_cupo(self):
        p = self.preparar(cupos=1)
        barrera = threading.Barrier(2)

        def intentar(sesion):
            barrera.wait(timeout=5)
            try:
                self.app.reservas.reservar(sesion, p.id)
                return "confirmada"
            except ValueError:
                return "rechazada"

        with ThreadPoolExecutor(max_workers=2) as ejecutor:
            resultados = list(ejecutor.map(intentar, (self.uno, self.dos)))
        self.assertCountEqual(resultados, ["confirmada", "rechazada"])
        self.assertEqual(self.app.paquetes.consultar(self.uno)[0].cuposDisponibles, 0)

    def test_fallo_real_de_guardado_revierte_y_no_consume_cupo(self):
        p = self.preparar(cupos=1)
        with UnidadTrabajo(self.ruta) as u:
            u.con.ejecuta_query("""CREATE TRIGGER fallo_prueba AFTER INSERT ON reserva
                                BEGIN SELECT RAISE(ABORT,'fallo simulado'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.app.reservas.reservar(self.uno, p.id)
        self.assertEqual(self.app.reservas.historial(self.uno), [])
        self.assertEqual(self.app.paquetes.consultar(self.uno)[0].cuposDisponibles, 1)

    def test_reinicio_conserva_datos_y_condiciones(self):
        p = self.preparar()
        r = self.app.reservas.reservar(self.uno, p.id)
        nueva = Aplicacion(self.ruta)
        self.assertEqual(nueva.reservas.historial(self.uno)[0].id, r.id)
        self.assertEqual(nueva.paquetes.consultar(self.uno)[0].cuposDisponibles, 1)

    def test_abstraccion_herencia_y_polimorfismo(self):
        with self.assertRaises(TypeError):
            Usuario(1, "Prueba", "prueba@ejemplo.cl")
        roles = [u.obtenerRol() for u in (self.uno.usuario, self.admin.usuario)]
        self.assertEqual(roles, [Rol.CLIENTE, Rol.ADMINISTRADOR])
        with self.assertRaises(AttributeError):
            self.uno.usuario.correo = "ajeno@ejemplo.cl"

    def test_reglas_de_paquete_sin_interfaz_ni_base(self):
        detalles = [DetallePaquete(1, 1, "Destino A", "Norte", "0.10"),
                    DetallePaquete(2, 2, "Destino B", "Sur", "0.20")]
        p = Paquete(None, self.inicio, self.termino, 1, detalles)
        self.assertEqual(p.calcularPrecio(), Decimal("0.30"))
        self.assertTrue(p.estaDisponible())
        agotado = Paquete(None, self.inicio, self.termino, 1, detalles, 1)
        self.assertFalse(agotado.estaDisponible())

    def test_menu_cliente_y_cierre(self):
        salida = io.StringIO()
        with patch("builtins.input", side_effect=["1", "uno@ejemplo.cl", "1", "3", "0", "0"]), \
                patch("menus.getpass", return_value=CLAVE), redirect_stdout(salida):
            menu_principal(self.app)
        self.assertIn("No hay paquetes", salida.getvalue())
        self.assertIn("Todavía no tienes reservas", salida.getvalue())
        self.assertIn("Sesión finalizada", salida.getvalue())
        self.assertNotIn(CLAVE, salida.getvalue())

    def test_menu_descartar_reserva_no_modifica_datos(self):
        p = self.preparar()
        salida = io.StringIO()
        with patch("builtins.input", side_effect=["1", "uno@ejemplo.cl", "2", str(p.id), "n", "0", "0"]), \
                patch("menus.getpass", return_value=CLAVE), redirect_stdout(salida):
            menu_principal(self.app)
        self.assertIn("Solicitud descartada", salida.getvalue())
        self.assertEqual(self.app.reservas.historial(self.uno), [])

    def test_menu_cliente_confirma_y_muestra_historial(self):
        p = self.preparar()
        salida = io.StringIO()
        entradas = ["1", "uno@ejemplo.cl", "2", str(p.id), "s", "3", "0", "0"]
        with patch("builtins.input", side_effect=entradas), patch("menus.getpass", return_value=CLAVE), \
                redirect_stdout(salida):
            menu_principal(self.app)
        self.assertIn("Reserva confirmada", salida.getvalue())
        self.assertEqual(len(self.app.reservas.historial(self.uno)), 1)

    def test_menu_administrador_crea_destinos_y_paquete(self):
        salida = io.StringIO()
        entradas = ["1", "admin@ejemplo.cl", "2", "Valparaíso", "Chile", "27000",
                    "2", "Olmué", "Chile", "18000", "6", "1,2", self.inicio.isoformat(),
                    self.termino.isoformat(), "3", "5", "0", "0"]
        with patch("builtins.input", side_effect=entradas), patch("menus.getpass", return_value=CLAVE), \
                redirect_stdout(salida):
            menu_principal(self.app)
        self.assertIn("Paquete 1 creado", salida.getvalue())
        self.assertIn("Disponible", salida.getvalue())
        self.assertEqual(len(self.app.paquetes.listarAdministracion(self.admin)), 1)

    def test_vencimiento_guardado_prevalece_sobre_objeto_local(self):
        with UnidadTrabajo(self.ruta) as unidad:
            unidad.con.ejecuta_query("UPDATE sesion SET vence=0")
        with self.assertRaises(PermissionError):
            self.app.paquetes.consultar(self.uno)

    def test_titular_del_historial_sale_del_token_no_del_objeto(self):
        p = self.preparar()
        reserva = self.app.reservas.reservar(self.uno, p.id)
        falso = Sesion(self.uno.id, self.dos.usuario, int(time.time()) + 7200)
        self.assertEqual(self.app.reservas.historial(falso)[0].id, reserva.id)
        self.assertEqual(self.app.reservas.historial(self.dos), [])

    def test_cambio_de_fechas_sin_cambio_de_destinos_no_recalcula_catalogo(self):
        p = self.preparar()
        self.app.destinos.modificar(self.admin, p.detalles[0].destinoId,
                                    DatosDestino("Cambio", "Otra ubicación", "1"))
        datos = DatosPaquete([d.destinoId for d in p.detalles],
                             self.inicio + timedelta(days=1), self.termino, 3)
        actual = self.app.paquetes.modificar(self.admin, p.id, datos)
        self.assertEqual(actual.precioActual, p.precioActual)
        self.assertEqual(actual.detalles[0].nombreAcordado, "Valparaíso")

    def test_punto_de_entrada_real_sin_cuentas_predeterminadas(self):
        base = Path(self.temporal.name) / "entrada.sqlite3"
        resultado = subprocess.run([sys.executable, "main.py", "--base", str(base)],
                                   input="0\n", capture_output=True, text=True, timeout=10,
                                   cwd=Path(__file__).resolve().parents[1])
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("VIAJES AVENTURA", resultado.stdout)
        with UnidadTrabajo(base, False) as unidad:
            self.assertEqual(unidad.usuarios.listar(), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
