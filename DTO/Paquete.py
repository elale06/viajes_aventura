from datetime import date
from decimal import Decimal
from validaciones import fecha, entero_positivo


class Paquete:
    def __init__(self, id, fechaInicio, fechaTermino, cuposTotales, detalles, reservasConfirmadas=0):
        inicio, termino = fecha(fechaInicio), fecha(fechaTermino)
        if termino <= inicio:
            raise ValueError("La fecha de término debe ser posterior a la de inicio.")
        detalles = tuple(detalles)
        ids = [d.destinoId for d in detalles]
        ordenes = [d.orden for d in detalles]
        if len(ids) < 2 or len(ids) != len(set(ids)) or len(ordenes) != len(set(ordenes)):
            raise ValueError("El paquete necesita al menos dos destinos distintos, sin repetir orden.")
        cupos = entero_positivo(cuposTotales, "Cupos totales")
        if type(reservasConfirmadas) is not int or not 0 <= reservasConfirmadas <= cupos:
            raise ValueError("La cantidad de reservas no es coherente con los cupos.")
        self.__id = id
        self.__fechaInicio = inicio
        self.__fechaTermino = termino
        self.__cuposTotales = cupos
        self.__detalles = tuple(sorted(detalles, key=lambda d: d.orden))
        self.__reservasConfirmadas = reservasConfirmadas

    @property
    def id(self):
        return self.__id

    @property
    def fechaInicio(self):
        return self.__fechaInicio

    @property
    def fechaTermino(self):
        return self.__fechaTermino

    @property
    def cuposTotales(self):
        return self.__cuposTotales

    @property
    def detalles(self):
        return self.__detalles

    @property
    def cuposDisponibles(self):
        return self.__cuposTotales - self.__reservasConfirmadas

    @property
    def precioActual(self):
        return self.calcularPrecio()

    def calcularPrecio(self):
        return sum((d.obtenerCosto() for d in self.__detalles), Decimal("0.00"))

    def validarFechas(self):
        return self.__fechaTermino > self.__fechaInicio

    def estaDisponible(self, hoy=None):
        hoy = date.today() if hoy is None else fecha(hoy)
        return self.__fechaInicio > hoy and self.cuposDisponibles > 0

    def tieneReservas(self):
        return self.__reservasConfirmadas > 0

    def aumentarCupos(self, cantidad):
        cantidad = entero_positivo(cantidad, "Aumento de cupos")
        self.__cuposTotales = entero_positivo(self.__cuposTotales + cantidad, "Cupos totales")
