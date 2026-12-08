from DAO.UnidadTrabajo import UnidadTrabajo
from DTO.Paquete import Paquete
from DTO.DetallePaquete import DetallePaquete
from DTO.Rol import Rol
from validaciones import entero_positivo, fecha


class ServicioPaquetes:
    def __init__(self, ruta, acceso):
        self.ruta = ruta
        self.acceso = acceso

    def _detalles(self, unidad, ids):
        if not 2 <= len(ids) <= 50 or len(ids) != len(set(ids)):
            raise ValueError("Selecciona entre 2 y 50 destinos distintos.")
        detalles = []
        for orden, id in enumerate(ids, 1):
            entero_positivo(id, "ID de destino")
            destino = unidad.destinos.obtener(id)
            if destino is None:
                raise ValueError("Uno de los destinos seleccionados no existe.")
            detalles.append(DetallePaquete(id, orden, destino.nombre, destino.ubicacion, destino.costoBase))
        return detalles

    def crear(self, sesion, datos):
        with UnidadTrabajo(self.ruta) as unidad:
            self.acceso.usuarioAutorizado(sesion, Rol.ADMINISTRADOR, unidad)
            detalles = self._detalles(unidad, datos.destinosIds)
            paquete = Paquete(None, datos.fechaInicio, datos.fechaTermino, datos.cuposTotales, detalles)
            id = unidad.paquetes.agregar(paquete)
            return unidad.bloquearPaquete(id)

    def modificar(self, sesion, id, datos):
        entero_positivo(id, "ID de paquete")
        with UnidadTrabajo(self.ruta) as unidad:
            self.acceso.usuarioAutorizado(sesion, Rol.ADMINISTRADOR, unidad)
            anterior = unidad.bloquearPaquete(id)
            if anterior is None:
                raise ValueError("El paquete no existe.")
            idsAnteriores = tuple(d.destinoId for d in anterior.detalles)
            inicio, termino = fecha(datos.fechaInicio), fecha(datos.fechaTermino)
            entero_positivo(datos.cuposTotales, "Cupos totales")
            if anterior.tieneReservas():
                if (datos.destinosIds != idsAnteriores or inicio != anterior.fechaInicio
                        or termino != anterior.fechaTermino):
                    raise ValueError("El paquete tiene reservas: solo se pueden aumentar sus cupos.")
                anterior.aumentarCupos(datos.cuposTotales - anterior.cuposTotales)
                unidad.paquetes.actualizarCupos(anterior)
            else:
                # Sin cambiar los destinos se conservan sus costos y condiciones acordadas.
                detalles = (anterior.detalles if datos.destinosIds == idsAnteriores
                            else self._detalles(unidad, datos.destinosIds))
                nuevo = Paquete(id, inicio, termino, datos.cuposTotales, detalles)
                unidad.paquetes.editar(nuevo)
            return unidad.bloquearPaquete(id)

    def eliminar(self, sesion, id):
        entero_positivo(id, "ID de paquete")
        with UnidadTrabajo(self.ruta) as unidad:
            self.acceso.usuarioAutorizado(sesion, Rol.ADMINISTRADOR, unidad)
            paquete = unidad.bloquearPaquete(id)
            if paquete is None:
                raise ValueError("El paquete no existe.")
            if paquete.tieneReservas():
                raise ValueError("El paquete tiene reservas y no se puede eliminar.")
            # ON DELETE CASCADE elimina sus detalles, pero conserva los destinos.
            return unidad.paquetes.eliminar(id)

    def consultar(self, sesion):
        with UnidadTrabajo(self.ruta, escritura=False) as unidad:
            self.acceso.usuarioAutorizado(sesion, Rol.CLIENTE, unidad)
            return unidad.paquetes.mostrarTodos()

    def listarAdministracion(self, sesion):
        with UnidadTrabajo(self.ruta, escritura=False) as unidad:
            self.acceso.usuarioAutorizado(sesion, Rol.ADMINISTRADOR, unidad)
            return unidad.paquetes.mostrarTodos()
