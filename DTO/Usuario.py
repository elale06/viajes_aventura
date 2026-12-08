from abc import ABC, abstractmethod
from seguridad import verificar


class Usuario(ABC):
    """Clase abstracta: no se crea un Usuario sin un tipo concreto."""
    def __init__(self, id, nombre, correo, hashClave=b"", sal=b"", iteraciones=600_000):
        self.__id = id
        self.__nombre = nombre
        self.__correo = correo
        self.__hashClave = hashClave
        self.__sal = sal
        self.__iteraciones = iteraciones

    @property
    def id(self):
        return self.__id

    @property
    def nombre(self):
        return self.__nombre

    @property
    def correo(self):
        return self.__correo

    def verificarClave(self, clave):
        return verificar(clave, self.__hashClave, self.__sal, self.__iteraciones)

    def _credenciales(self):
        """Uso interno del DAO al crear la cuenta. Nunca se envía al menú."""
        return self.__hashClave, self.__sal, self.__iteraciones

    @abstractmethod
    def obtenerRol(self):
        """Cada subtipo responde con su propio rol: polimorfismo."""
