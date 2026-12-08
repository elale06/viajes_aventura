from abc import ABC, abstractmethod


class IUnidadTrabajo(ABC):
    @abstractmethod
    def ejecutarAtomico(self, operacion):
        pass

    @abstractmethod
    def bloquearPaquete(self, id):
        pass
