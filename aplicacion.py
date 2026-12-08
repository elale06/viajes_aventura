"""Une las partes. No contiene menús ni consultas SQL."""
from DAO.Conexion import Conexion
from servicios.ServicioAcceso import ServicioAcceso
from servicios.ServicioDestinos import ServicioDestinos
from servicios.ServicioPaquetes import ServicioPaquetes
from servicios.ServicioReservas import ServicioReservas


class Aplicacion:
    def __init__(self, ruta):
        self.ruta = ruta
        Conexion.inicializar(ruta)
        self.acceso = ServicioAcceso(ruta)
        self.destinos = ServicioDestinos(ruta, self.acceso)
        self.paquetes = ServicioPaquetes(ruta, self.acceso)
        self.reservas = ServicioReservas(ruta, self.acceso)
