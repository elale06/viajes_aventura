from abc import ABC, abstractmethod


class IRepositorio(ABC):
    """Contrato del UML: cada DAO implementa estas operaciones a su manera."""
    @abstractmethod
    def guardar(self, entidad):
        pass

    @abstractmethod
    def obtener(self, id):
        pass

    @abstractmethod
    def listar(self):
        pass

    @abstractmethod
    def eliminar(self, id):
        pass
