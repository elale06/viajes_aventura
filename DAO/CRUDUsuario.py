from DAO.IRepositorio import IRepositorio
from DTO.Administrador import Administrador
from DTO.Cliente import Cliente


class CRUDUsuario(IRepositorio):
    def __init__(self, conexion):
        self.con = conexion

    @staticmethod
    def convertir(fila):
        if fila is None:
            return None
        tipo = Administrador if fila["rol"] == "administrador" else Cliente
        return tipo(fila["id"], fila["nombre"], fila["correo"],
                    fila["hash_clave"], fila["sal"], fila["iteraciones"])

    def agregar(self, nombre, correo, derivado, sal, iteraciones, rol):
        sql = """INSERT INTO usuario(nombre,correo,hash_clave,sal,iteraciones,rol)
                 VALUES(%s,%s,%s,%s,%s,%s)"""
        return self.con.ejecuta_query(sql, (nombre, correo, derivado, sal, iteraciones, rol.value)).lastrowid

    def porCorreo(self, correo):
        return self.con.ejecuta_query("SELECT * FROM usuario WHERE correo=%s", (correo,)).fetchone()

    def registrarIntento(self, id, fallos, bloqueo):
        self.con.ejecuta_query("UPDATE usuario SET fallos=%s,bloqueo_hasta=%s WHERE id=%s",
                              (fallos, bloqueo, id))

    def consultaParticular(self, id):
        fila = self.con.ejecuta_query("SELECT * FROM usuario WHERE id=%s", (id,)).fetchone()
        return self.convertir(fila)

    def mostrarTodos(self):
        return [self.convertir(f) for f in self.con.ejecuta_query("SELECT * FROM usuario ORDER BY id")]

    def obtener(self, id):
        return self.consultaParticular(id)

    def listar(self):
        return self.mostrarTodos()

    def guardar(self, entidad):
        if entidad.id is not None:
            raise ValueError("Editar cuentas no forma parte del alcance.")
        derivado, sal, iteraciones = entidad._credenciales()
        return self.agregar(entidad.nombre, entidad.correo, derivado, sal, iteraciones, entidad.obtenerRol())

    def eliminar(self, id):
        raise ValueError("Eliminar cuentas no forma parte del alcance; se conserva su historial.")
