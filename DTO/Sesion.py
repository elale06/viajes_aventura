import time


class Sesion:
    def __init__(self, id, usuario, vence, activa=True):
        self.__id = id
        self.__usuario = usuario
        self.__vence = vence
        self.__activa = activa

    @property
    def id(self):
        return self.__id

    @property
    def usuario(self):
        return self.__usuario

    def cerrar(self):
        self.__activa = False

    def esValida(self):
        return self.__activa and self.__vence > time.time()
