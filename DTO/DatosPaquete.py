class DatosPaquete:
    def __init__(self, destinosIds, fechaInicio, fechaTermino, cuposTotales):
        self.destinosIds = tuple(destinosIds)
        self.fechaInicio = fechaInicio
        self.fechaTermino = fechaTermino
        self.cuposTotales = cuposTotales
