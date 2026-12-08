from validaciones import dinero
from datetime import datetime
from validaciones import fecha


class Reserva:
    def __init__(self, id, clienteId, paqueteId, fechaRegistro, importeConfirmado,
                 inicioContratado, terminoContratado):
        self.__id = id
        self.__clienteId = clienteId
        self.__paqueteId = paqueteId
        self.__fechaRegistro = (datetime.fromisoformat(fechaRegistro)
                                if isinstance(fechaRegistro, str) else fechaRegistro)
        self.__importeConfirmado = dinero(importeConfirmado, "50000000000")
        self.__inicioContratado = fecha(inicioContratado)
        self.__terminoContratado = fecha(terminoContratado)

    @property
    def id(self):
        return self.__id

    @property
    def clienteId(self):
        return self.__clienteId

    @property
    def paqueteId(self):
        return self.__paqueteId

    @property
    def fechaRegistro(self):
        return self.__fechaRegistro

    @property
    def importeConfirmado(self):
        return self.__importeConfirmado

    @property
    def inicioContratado(self):
        return self.__inicioContratado

    @property
    def terminoContratado(self):
        return self.__terminoContratado

    def obtenerResumen(self):
        return (f"Reserva {self.id} | Paquete {self.paqueteId} | "
                f"{self.inicioContratado} al {self.terminoContratado} | "
                f"CLP {self.importeConfirmado:,.2f}")
