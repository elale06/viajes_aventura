from DAO.IRepositorio import IRepositorio
from DTO.Paquete import Paquete
from DTO.DetallePaquete import DetallePaquete
from validaciones import a_centavos, desde_centavos


class CRUDPaquete(IRepositorio):
    def __init__(self, conexion):
        self.con = conexion

    def _guardarDetalles(self, paqueteId, detalles):
        sql = """INSERT INTO detalle_paquete
                 (paquete_id,destino_id,orden,nombre_acordado,ubicacion_acordada,costo_centavos)
                 VALUES(%s,%s,%s,%s,%s,%s)"""
        for d in detalles:
            valores = (paqueteId, d.destinoId, d.orden, d.nombreAcordado,
                       d.ubicacionAcordada, a_centavos(d.obtenerCosto()))
            self.con.ejecuta_query(sql, valores)

    def agregar(self, paquete):
        sql = "INSERT INTO paquete(fecha_inicio,fecha_termino,cupos_totales) VALUES(%s,%s,%s)"
        valores = (paquete.fechaInicio.isoformat(), paquete.fechaTermino.isoformat(), paquete.cuposTotales)
        id = self.con.ejecuta_query(sql, valores).lastrowid
        self._guardarDetalles(id, paquete.detalles)
        return id

    def editar(self, paquete):
        self.con.ejecuta_query("UPDATE paquete SET fecha_inicio=%s,fecha_termino=%s,cupos_totales=%s WHERE id=%s",
                              (paquete.fechaInicio.isoformat(), paquete.fechaTermino.isoformat(),
                               paquete.cuposTotales, paquete.id))
        self.con.ejecuta_query("DELETE FROM detalle_paquete WHERE paquete_id=%s", (paquete.id,))
        self._guardarDetalles(paquete.id, paquete.detalles)

    def actualizarCupos(self, paquete):
        self.con.ejecuta_query("UPDATE paquete SET cupos_totales=%s WHERE id=%s",
                              (paquete.cuposTotales, paquete.id))

    def eliminar(self, id):
        return self.con.ejecuta_query("DELETE FROM paquete WHERE id=%s", (id,)).rowcount > 0

    def _convertir(self, fila):
        if fila is None:
            return None
        filas = self.con.ejecuta_query("SELECT * FROM detalle_paquete WHERE paquete_id=%s ORDER BY orden",
                                      (fila["id"],)).fetchall()
        detalles = [DetallePaquete(d["destino_id"], d["orden"], d["nombre_acordado"],
                                   d["ubicacion_acordada"], desde_centavos(d["costo_centavos"])) for d in filas]
        return Paquete(fila["id"], fila["fecha_inicio"], fila["fecha_termino"],
                       fila["cupos_totales"], detalles, fila["reservas_confirmadas"])

    def mostrarTodos(self):
        sql = """SELECT p.*,COUNT(r.id) AS reservas_confirmadas FROM paquete p
                 LEFT JOIN reserva r ON r.paquete_id=p.id GROUP BY p.id ORDER BY p.fecha_inicio,p.id"""
        return [self._convertir(f) for f in self.con.ejecuta_query(sql).fetchall()]

    def consultaParticular(self, id):
        sql = """SELECT p.*,COUNT(r.id) AS reservas_confirmadas FROM paquete p
                 LEFT JOIN reserva r ON r.paquete_id=p.id WHERE p.id=%s GROUP BY p.id"""
        return self._convertir(self.con.ejecuta_query(sql, (id,)).fetchone())

    def guardar(self, entidad):
        return self.agregar(entidad) if entidad.id is None else self.editar(entidad)

    def obtener(self, id):
        return self.consultaParticular(id)

    def listar(self):
        return self.mostrarTodos()
