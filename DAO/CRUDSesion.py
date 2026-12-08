from seguridad import resumen_sesion


class CRUDSesion:
    def __init__(self, conexion):
        self.con = conexion

    def agregar(self, token, usuarioId, vence):
        self.con.ejecuta_query("INSERT INTO sesion(id,usuario_id,activa,vence) VALUES(%s,%s,1,%s)",
                              (resumen_sesion(token), usuarioId, vence))

    def consultaParticular(self, token):
        return self.con.ejecuta_query("SELECT * FROM sesion WHERE id=%s",
                                      (resumen_sesion(token),)).fetchone()

    def cerrar(self, token):
        self.con.ejecuta_query("UPDATE sesion SET activa=0 WHERE id=%s", (resumen_sesion(token),))
