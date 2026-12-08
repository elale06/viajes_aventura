from datetime import timezone
from DAO.IRepositorio import IRepositorio
from DTO.Reserva import Reserva
from validaciones import a_centavos, desde_centavos


class CRUDReserva(IRepositorio):
    def __init__(self, conexion):
        self.con = conexion

    @staticmethod
    def convertir(f):
        if f is None:
            return None
        registro = f["fecha_registro"]
        if registro.tzinfo is None:
            registro = registro.replace(tzinfo=timezone.utc)
        return Reserva(f["id"], f["cliente_id"], f["paquete_id"], registro,
                       desde_centavos(f["importe_centavos"]),
                       f["inicio_contratado"], f["termino_contratado"])

    def agregar(self, reserva):
        sql = """INSERT INTO reserva(cliente_id,paquete_id,fecha_registro,importe_centavos,
                 inicio_contratado,termino_contratado) VALUES(%s,%s,%s,%s,%s,%s)"""
        # MySQL DATETIME guarda UTC sin el sufijo de zona horaria.
        registro = reserva.fechaRegistro
        if registro.tzinfo is not None:
            registro = registro.astimezone(timezone.utc).replace(tzinfo=None)
        valores = (reserva.clienteId, reserva.paqueteId, registro,
                   a_centavos(reserva.importeConfirmado), reserva.inicioContratado,
                   reserva.terminoContratado)
        return self.con.ejecuta_query(sql, valores).lastrowid

    def mostrarPorCliente(self, clienteId):
        sql = "SELECT * FROM reserva WHERE cliente_id=%s ORDER BY id DESC"
        return [self.convertir(f) for f in self.con.ejecuta_query(sql, (clienteId,)).fetchall()]

    def consultaParticular(self, id):
        sql = "SELECT * FROM reserva WHERE id=%s"
        return self.convertir(self.con.ejecuta_query(sql, (id,)).fetchone())

    def guardar(self, entidad):
        if entidad.id is not None:
            raise ValueError("Una reserva confirmada conserva sus condiciones.")
        return self.agregar(entidad)

    def obtener(self, id):
        return self.consultaParticular(id)

    def listar(self):
        raise PermissionError("El historial se consulta mediante el cliente de la sesion.")

    def eliminar(self, id):
        raise ValueError("Cancelar o eliminar reservas no forma parte del alcance.")
