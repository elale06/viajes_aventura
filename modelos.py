"""Objetos de dominio y permisos de la sesión."""
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class Usuario(ABC):
    id: int

    @abstractmethod
    def puede_administrar(self) -> bool:
        """Indica si el usuario puede modificar el catálogo."""


class Cliente(Usuario):
    def puede_administrar(self) -> bool:
        return False


class Administrador(Usuario):
    def puede_administrar(self) -> bool:
        return True


@dataclass(frozen=True)
class Destino:
    id: int
    nombre: str
    costo: int


@dataclass(frozen=True)
class Paquete:
    id: int
    nombre: str
    inicio: str
    fin: str
    capacidad: int
    libres: int
    precio: int
    recorrido: str


@dataclass(frozen=True)
class Reserva:
    id: int
    paquete: str
    inicio: str
    plazas: int
    total: int
    estado: str

