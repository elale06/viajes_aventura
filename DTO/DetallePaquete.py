from validaciones import entero_positivo, texto, dinero


class DetallePaquete:
    """Copia de las condiciones del destino al incorporarlo al paquete."""
    def __init__(self, destinoId, orden, nombreAcordado, ubicacionAcordada, costoAcordado):
        self.__destinoId = entero_positivo(destinoId, "ID de destino")
        self.__orden = entero_positivo(orden, "Orden")
        self.__nombreAcordado = texto(nombreAcordado, "Nombre acordado")
        self.__ubicacionAcordada = texto(ubicacionAcordada, "Ubicación acordada")
        self.__costoAcordado = dinero(costoAcordado)

    @property
    def destinoId(self):
        return self.__destinoId

    @property
    def orden(self):
        return self.__orden

    @property
    def nombreAcordado(self):
        return self.__nombreAcordado

    @property
    def ubicacionAcordada(self):
        return self.__ubicacionAcordada

    def obtenerCosto(self):
        return self.__costoAcordado
