from DTO.Usuario import Usuario
from DTO.Rol import Rol


class Cliente(Usuario):
    def obtenerRol(self):
        return Rol.CLIENTE

    def esTitular(self, reserva):
        return reserva.clienteId == self.id
