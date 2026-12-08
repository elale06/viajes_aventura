from DTO.Usuario import Usuario
from DTO.Rol import Rol


class Administrador(Usuario):
    def obtenerRol(self):
        return Rol.ADMINISTRADOR

    def puedeGestionarCatalogo(self):
        return True
