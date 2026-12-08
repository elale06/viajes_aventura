from validaciones import texto, dinero


class Destino:
    def __init__(self, id, nombre, ubicacion, costoBase):
        self.__id = id
        self.actualizar(nombre, ubicacion, costoBase)

    @property
    def id(self):
        return self.__id

    @property
    def nombre(self):
        return self.__nombre

    @property
    def ubicacion(self):
        return self.__ubicacion

    @property
    def costoBase(self):
        return self.__costoBase

    def actualizar(self, nombre, ubicacion, costo):
        # Primero se valida todo; un rechazo conserva el estado anterior.
        nombre = texto(nombre, "Nombre del destino")
        ubicacion = texto(ubicacion, "Ubicación")
        costo = dinero(costo)
        self.__nombre = nombre
        self.__ubicacion = ubicacion
        self.__costoBase = costo
