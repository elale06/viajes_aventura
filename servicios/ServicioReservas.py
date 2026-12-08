from datetime import datetime, timezone
from DAO.UnidadTrabajo import UnidadTrabajo
from DTO.Reserva import Reserva
from DTO.Rol import Rol
from validaciones import entero_positivo


class ServicioReservas:
    def __init__(self, ruta, acceso):
        self.ruta = ruta
        self.acceso = acceso

    def reservar(self, sesion, paqueteId, oferta=None):
        entero_positivo(paqueteId, "ID de paquete")
        with UnidadTrabajo(self.ruta) as unidad:
            cliente = self.acceso.usuarioAutorizado(sesion, Rol.CLIENTE, unidad)
            paquete = unidad.bloquearPaquete(paqueteId)
            if paquete is None or not paquete.estaDisponible():
                raise ValueError("El paquete no existe, ya inició o no tiene cupos.")
            if oferta is not None and self._condiciones(oferta) != self._condiciones(paquete):
                raise ValueError("Las condiciones cambiaron. Consulta el paquete antes de confirmar.")
            reserva = Reserva(None, cliente.id, paquete.id,
                              datetime.now(timezone.utc).isoformat(timespec="seconds"),
                              paquete.calcularPrecio(), paquete.fechaInicio, paquete.fechaTermino)
            id = unidad.reservas.agregar(reserva)
            return unidad.reservas.obtener(id)
        # El with confirma todo junto. Ante un error, rollback no consume ningún cupo.

    @staticmethod
    def _condiciones(paquete):
        detalles = tuple((d.destinoId, d.nombreAcordado, d.ubicacionAcordada, d.obtenerCosto())
                         for d in paquete.detalles)
        return paquete.id, paquete.fechaInicio, paquete.fechaTermino, detalles

    def historial(self, sesion):
        with UnidadTrabajo(self.ruta, escritura=False) as unidad:
            cliente = self.acceso.usuarioAutorizado(sesion, Rol.CLIENTE, unidad)
            return unidad.reservas.mostrarPorCliente(cliente.id)
