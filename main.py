"""Inicio del sistema y preparación de la primera cuenta administradora."""
import argparse
import os
from configparser import ConfigParser, Error as ConfigError
from pathlib import Path


def preparar_administrador(app):
    from menus import pedir_cuenta, limpiar_pantalla
    limpiar_pantalla()
    print("Crear administrador de Viajes Aventura.")
    nombre, correo, clave = pedir_cuenta()
    app.acceso.crearAdministrador(nombre, correo, clave)
    print("Administrador creado. Selecciona Ingresar como administrador para acceder.")
    input("Presiona Enter para continuar...")


def configuracion_conexion(args):
    # La configuración del servidor es independiente del login de los clientes.
    clave = os.environ.get("MYSQL_PASSWORD")
    if clave is None:
        archivo = Path(__file__).with_name("conexion.local.ini")
        config = ConfigParser(interpolation=None)
        try:
            config.read(archivo, encoding="utf-8-sig")
            clave = config.get("mysql", "password")
        except (ConfigError, OSError):
            raise ValueError("Completa conexion.local.ini con la clave MySQL para configurar la conexión.") from None
        if clave == "ESCRIBE_AQUI_TU_CLAVE_MYSQL":
            raise ValueError("Reemplaza el texto de ejemplo en conexion.local.ini por tu clave MySQL y guarda el archivo.")
    return {"host": args.host, "port": args.puerto, "user": args.usuario,
            "password": clave, "database": args.base}


def main():
    parser = argparse.ArgumentParser(description="Viajes Aventura")
    parser.add_argument("--base", default=os.getenv("MYSQL_DATABASE", "viajes_aventura"))
    parser.add_argument("--host", default=os.getenv("MYSQL_HOST", "127.0.0.1"))
    parser.add_argument("--puerto", type=int, default=os.getenv("MYSQL_PORT", "3306"))
    parser.add_argument("--usuario", default=os.getenv("MYSQL_USER", "root"))
    parser.add_argument("--crear-admin", action="store_true", help="Preparación inicial del administrador")
    args = parser.parse_args()
    try:
        import pymysql
        from aplicacion import Aplicacion
        from menus import menu_principal, OperacionCancelada
    except ModuleNotFoundError as error:
        print("Falta una dependencia: " + str(error.name))
        print("Revisa los paquetes indicados en requerimientos.txt.")
        return 1
    try:
        app = Aplicacion(configuracion_conexion(args))
        if not app.acceso.hayAdministrador():
            print("Primera configuración: crea la cuenta de administrador de la aplicación.")
            preparar_administrador(app)
        elif args.crear_admin:
            print("Ya existe un administrador. Ingresa con esa cuenta.")
        if not args.crear_admin:
            menu_principal(app)
        return 0
    except OperacionCancelada:
        print("Configuración inicial cancelada. Programa finalizado.")
        return 0
    except (ValueError, PermissionError) as error:
        print(error)
        return 1
    except pymysql.OperationalError as error:
        codigo = error.args[0] if error.args else None
        if codigo == 1045:
            print("No se pudo iniciar el sistema. Revisa la configuración de conexión a MySQL.")
        elif codigo == 1049:
            print("La base no existe. Importa viajes_aventura.sql en phpMyAdmin.")
        else:
            print("No se pudo conectar con la base de datos. Revisa que el servidor esté disponible.")
        return 1
    except pymysql.MySQLError:
        print("La operación no pudo completarse. Vuelve a intentarlo.")
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma finalizado.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
