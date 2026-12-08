from DAO.IRepositorio import IRepositorio
from DTO.Destino import Destino
from validaciones import a_centavos, desde_centavos


class CRUDDestino(IRepositorio):
    def __init__(self, conexion):
        self.con = conexion

    @staticmethod
    def convertir(fila):
        if fila is None:
            return None
        return Destino(fila["id"], fila["nombre"], fila["ubicacion"], desde_centavos(fila["costo_centavos"]))

    def agregar(self, destino):
        sql = "INSERT INTO destino(nombre,ubicacion,costo_centavos) VALUES(%s,%s,%s)"
        valores = (destino.nombre, destino.ubicacion, a_centavos(destino.costoBase))
        return self.con.ejecuta_query(sql, valores).lastrowid

    def editar(self, destino):
        sql = "UPDATE destino SET nombre=%s,ubicacion=%s,costo_centavos=%s WHERE id=%s"
        valores = (destino.nombre, destino.ubicacion, a_centavos(destino.costoBase), destino.id)
        return self.con.ejecuta_query(sql, valores).rowcount > 0

    def eliminar(self, id):
        return self.con.ejecuta_query("DELETE FROM destino WHERE id=%s", (id,)).rowcount > 0

    def tienePaquetes(self, id):
        fila = self.con.ejecuta_query("SELECT 1 FROM detalle_paquete WHERE destino_id=%s LIMIT 1", (id,))
        return fila.fetchone() is not None

    def mostrarTodos(self):
        return [self.convertir(f) for f in self.con.ejecuta_query("SELECT * FROM destino ORDER BY id")]

    def consultaParticular(self, id):
        return self.convertir(self.con.ejecuta_query("SELECT * FROM destino WHERE id=%s", (id,)).fetchone())

    def guardar(self, entidad):
        return self.agregar(entidad) if entidad.id is None else self.editar(entidad)

    def obtener(self, id):
        return self.consultaParticular(id)

    def listar(self):
        return self.mostrarTodos()
