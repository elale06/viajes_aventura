import pymysql
import time
from DAO.UnidadTrabajo import UnidadTrabajo
from DTO.Cliente import Cliente
from DTO.Administrador import Administrador
from DTO.Sesion import Sesion
from DTO.Rol import Rol
from seguridad import proteger, verificar, nueva_sesion
from validaciones import nombre_usuario, correo_valido

ERROR_ACCESO = "Acceso denegado. Revisa tus credenciales y el tipo de cuenta."


class ServicioAcceso:
    def __init__(self, ruta):
        self.ruta = ruta

    def hayAdministrador(self):
        with UnidadTrabajo(self.ruta, escritura=False) as unidad:
            sql = "SELECT id FROM usuario WHERE rol=%s LIMIT 1"
            return unidad.con.ejecuta_query(sql, (Rol.ADMINISTRADOR.value,)).fetchone() is not None

    def registrar(self, nombre, correo, clave):
        return self._crearCuenta(nombre, correo, clave, Rol.CLIENTE)

    def crearAdministrador(self, nombre, correo, clave):
        # La base impide crear un segundo administrador.
        return self._crearCuenta(nombre, correo, clave, Rol.ADMINISTRADOR)

    def crearCliente(self, sesion, nombre, correo, clave):
        # Crear usuarios desde este menu exige una sesion de administrador vigente.
        with UnidadTrabajo(self.ruta) as unidad:
            self.usuarioAutorizado(sesion, Rol.ADMINISTRADOR, unidad)
            return self._guardarCuenta(unidad, nombre, correo, clave, Rol.CLIENTE)

    def listarClientes(self, sesion):
        with UnidadTrabajo(self.ruta, escritura=False) as unidad:
            self.usuarioAutorizado(sesion, Rol.ADMINISTRADOR, unidad)
            return [usuario for usuario in unidad.usuarios.listar()
                    if usuario.obtenerRol() == Rol.CLIENTE]

    def _crearCuenta(self, nombre, correo, clave, rol):
        with UnidadTrabajo(self.ruta) as unidad:
            return self._guardarCuenta(unidad, nombre, correo, clave, rol)

    def _guardarCuenta(self, unidad, nombre, correo, clave, rol):
        nombre = nombre_usuario(nombre)
        correo = correo_valido(correo)
        derivado, sal, iteraciones = proteger(clave)
        tipo = Cliente if rol == Rol.CLIENTE else Administrador
        usuario = tipo(None, nombre, correo, derivado, sal, iteraciones)
        try:
            id = unidad.usuarios.guardar(usuario)
            return unidad.usuarios.obtener(id)
        except pymysql.IntegrityError:
            raise ValueError("La cuenta ya existe o el administrador ya fue creado.") from None

    def iniciar(self, correo, clave, rol=None):
        if rol not in (None, Rol.ADMINISTRADOR, Rol.CLIENTE):
            raise ValueError(ERROR_ACCESO)
        try:
            correo = correo_valido(correo)
        except ValueError:
            raise ValueError(ERROR_ACCESO) from None
        if not isinstance(clave, str) or not 1 <= len(clave) <= 128:
            raise ValueError(ERROR_ACCESO)
        with UnidadTrabajo(self.ruta, escritura=False) as unidad:
            fila = unidad.usuarios.porCorreo(correo)
        sal = fila["sal"] if fila else bytes(16)
        derivado = fila["hash_clave"] if fila else bytes(32)
        iteraciones = fila["iteraciones"] if fila else 600_000
        coincide = verificar(clave, derivado, sal, iteraciones)
        if fila is None:
            raise ValueError(ERROR_ACCESO)
        sesion = None
        with UnidadTrabajo(self.ruta) as unidad:
            # Serializa los intentos de acceso sobre esta cuenta.
            unidad.con.ejecuta_query("SELECT id FROM usuario WHERE id=%s FOR UPDATE", (fila["id"],)).fetchone()
            actual = unidad.usuarios.porCorreo(correo)
            ahora = int(time.time())
            if actual is not None and actual["bloqueo_hasta"] <= ahora:
                rol_correcto = rol is None or actual["rol"] == rol.value
                if coincide and rol_correcto:
                    unidad.usuarios.registrarIntento(actual["id"], 0, 0)
                    usuario = unidad.usuarios.obtener(actual["id"])
                    token = nueva_sesion()
                    vence = ahora + 8 * 60 * 60
                    unidad.sesiones.agregar(token, usuario.id, vence)
                    sesion = Sesion(token, usuario, vence)
                else:
                    fallos = (0 if actual["bloqueo_hasta"] else actual["fallos"]) + 1
                    bloqueo = ahora + 300 if fallos >= 5 else 0
                    unidad.usuarios.registrarIntento(actual["id"], fallos, bloqueo)
        # Rechazar fuera del with permite confirmar el contador de intentos fallidos.
        if sesion is None:
            raise ValueError(ERROR_ACCESO)
        return sesion

    def usuarioAutorizado(self, sesion, rol, unidad):
        # La identidad y el rol se consultan en la base de datos.
        if not isinstance(sesion, Sesion) or not sesion.esValida():
            raise PermissionError("Inicia sesion para realizar esta operacion.")
        registro = unidad.sesiones.consultaParticular(sesion.id)
        if not registro or not registro["activa"] or registro["vence"] <= time.time():
            raise PermissionError("La sesion termino o expiro. Vuelve a ingresar.")
        usuario = unidad.usuarios.obtener(registro["usuario_id"])
        if usuario is None or (rol is not None and usuario.obtenerRol() != rol):
            raise PermissionError("Tu cuenta no tiene permiso para realizar esta operacion.")
        return usuario

    def autorizar(self, sesion, rol=None):
        with UnidadTrabajo(self.ruta, escritura=False) as unidad:
            self.usuarioAutorizado(sesion, rol, unidad)
        return True

    def cerrar(self, sesion):
        with UnidadTrabajo(self.ruta) as unidad:
            self.usuarioAutorizado(sesion, None, unidad)
            unidad.sesiones.cerrar(sesion.id)
        sesion.cerrar()
