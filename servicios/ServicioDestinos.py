from DAO.UnidadTrabajo import UnidadTrabajo
from DTO.Destino import Destino
from DTO.Rol import Rol
from validaciones import entero_positivo


class ServicioDestinos:
    def __init__(self, ruta, acceso):
        self.ruta = ruta
        self.acceso = acceso

    def registrar(self, sesion, datos):
        with UnidadTrabajo(self.ruta) as unidad:
            self.acceso.usuarioAutorizado(sesion, Rol.ADMINISTRADOR, unidad)
            destino = Destino(None, datos.nombre, datos.ubicacion, datos.costoBase)
            id = unidad.destinos.agregar(destino)
            return unidad.destinos.obtener(id)

    def modificar(self, sesion, id, datos):
        entero_positivo(id, "ID de destino")
        with UnidadTrabajo(self.ruta) as unidad:
            self.acceso.usuarioAutorizado(sesion, Rol.ADMINISTRADOR, unidad)
            destino = unidad.destinos.obtener(id)
            if destino is None:
                raise ValueError("El destino no existe.")
            destino.actualizar(datos.nombre, datos.ubicacion, datos.costoBase)
            unidad.destinos.editar(destino)
            return destino

    def eliminar(self, sesion, id):
        entero_positivo(id, "ID de destino")
        with UnidadTrabajo(self.ruta) as unidad:
            self.acceso.usuarioAutorizado(sesion, Rol.ADMINISTRADOR, unidad)
            if unidad.destinos.obtener(id) is None:
                raise ValueError("El destino no existe.")
            if unidad.destinos.tienePaquetes(id):
                raise ValueError("El destino pertenece a un paquete y debe conservarse.")
            return unidad.destinos.eliminar(id)

    def listar(self, sesion):
        with UnidadTrabajo(self.ruta, escritura=False) as unidad:
            self.acceso.usuarioAutorizado(sesion, Rol.ADMINISTRADOR, unidad)
            return unidad.destinos.mostrarTodos()
