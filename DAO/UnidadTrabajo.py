from DAO.Conexion import Conexion
from DAO.IUnidadTrabajo import IUnidadTrabajo
from DAO.CRUDUsuario import CRUDUsuario
from DAO.CRUDSesion import CRUDSesion
from DAO.CRUDDestino import CRUDDestino
from DAO.CRUDPaquete import CRUDPaquete
from DAO.CRUDReserva import CRUDReserva


class UnidadTrabajo(IUnidadTrabajo):
    """Los DAO comparten la misma conexion y transaccion MySQL."""
    def __init__(self, ruta, escritura=True):
        self.ruta = ruta
        self.escritura = escritura
        self.con = None

    def __enter__(self):
        self.con = Conexion(self.ruta)
        try:
            self.con.iniciar(self.escritura)
            self.usuarios = CRUDUsuario(self.con)
            self.sesiones = CRUDSesion(self.con)
            self.destinos = CRUDDestino(self.con)
            self.paquetes = CRUDPaquete(self.con)
            self.reservas = CRUDReserva(self.con)
            return self
        except Exception:
            self.con.desconectar()
            raise

    def __exit__(self, tipoError, error, traza):
        try:
            if tipoError is None:
                self.con.commit()
            else:
                self.con.rollback()
        finally:
            self.con.desconectar()
        return False

    def ejecutarAtomico(self, operacion):
        with self as unidad:
            return operacion(unidad)

    def bloquearPaquete(self, id):
        if not self.escritura:
            raise RuntimeError("El control de cupos exige una transaccion de escritura.")
        # El bloqueo dura hasta COMMIT o ROLLBACK.
        self.con.ejecuta_query("SELECT id FROM paquete WHERE id=%s FOR UPDATE", (id,)).fetchone()
        return self.paquetes.obtener(id)
