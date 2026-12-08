"""Menús de consola: acceso por rol y operaciones de cada cuenta."""
import os
import sys
from getpass import getpass
from shutil import get_terminal_size
from textwrap import fill, wrap
from pymysql import MySQLError
from DTO.DatosDestino import DatosDestino
from DTO.DatosPaquete import DatosPaquete
from DTO.Rol import Rol
from seguridad import validar_clave
from validaciones import texto, nombre_usuario, correo_valido, dinero, fecha, entero_positivo


class OperacionCancelada(Exception):
    """El usuario pidió volver sin completar la operación."""


def entrada_formulario(mensaje, ocultar=False):
    if "0 para volver" not in mensaje:
        mensaje = mensaje.rstrip(": ") + " (0 para volver): "
    valor = getpass(mensaje) if ocultar else input(mensaje)
    if valor.strip().lower() in ("0", "volver"):
        raise OperacionCancelada()
    return valor


def limpiar_pantalla():
    if sys.stdout.isatty():
        if os.environ.get("TERM_PROGRAM") == "vscode" or os.environ.get("WT_SESSION"):
            print("\033[2J\033[H", end="", flush=True)
        else:
            os.system("cls" if os.name == "nt" else "clear")


def titulo(nombre, detalle=""):
    print("\n" + "─" * min(90, max(40, get_terminal_size((90, 24)).columns)))
    print(nombre)
    if detalle:
        print(detalle)
    print("─" * min(90, max(40, get_terminal_size((90, 24)).columns)))


def pesos(valor):
    importe = f"{valor:,.2f}".translate(str.maketrans(".,", ",."))
    return "$ " + (importe[:-3] if importe.endswith(",00") else importe)


def tabla(campos, filas, vacio):
    filas = [tuple(str(v) for v in fila) for fila in filas]
    if not filas:
        print(vacio)
        return
    ancho = min(100, max(40, get_terminal_size((90, 24)).columns))
    if ancho < 78:
        for indice, fila in enumerate(filas, 1):
            print(f"\nRegistro {indice}")
            for campo, valor in zip(campos, fila):
                print(fill(f"{campo}: {valor}", width=ancho, subsequent_indent="  "))
    else:
        limite = max(8, (ancho - 3 * (len(campos) - 1)) // len(campos))
        anchos = [min(max(len(campo), *(len(fila[i]) for fila in filas)), limite)
                  for i, campo in enumerate(campos)]
        def imprimir_fila(valores):
            columnas = [wrap(v, width=a) or [""] for v, a in zip(valores, anchos)]
            for indice in range(max(len(columna) for columna in columnas)):
                print("   ".join((columna[indice] if indice < len(columna) else "").ljust(a)
                                 for columna, a in zip(columnas, anchos)))
        imprimir_fila(campos)
        print("─" * (sum(anchos) + 3 * (len(anchos) - 1)))
        for fila in filas:
            imprimir_fila(fila)
            print()
    print(f"\nTotal: {len(filas)} registro(s).")


def leer(mensaje, actual=None, validar=None):
    detalle = f" [{actual}]" if actual is not None else ""
    while True:
        valor = entrada_formulario(f"{mensaje}{detalle} (0 para volver): ").strip()
        if valor == "" and actual is not None:
            valor = str(actual)
        if not valor:
            print("Este campo es obligatorio. Vuelve a ingresarlo.")
            continue
        try:
            return validar(valor) if validar else valor
        except ValueError as error:
            print(error)


def numero(mensaje):
    while True:
        valor = entrada_formulario(mensaje.rstrip(": ") + " (0 para volver): ").strip()
        if valor.isascii() and valor.isdigit() and len(valor) <= 7:
            numero_ingresado = int(valor)
            if numero_ingresado <= 1_000_000:
                return numero_ingresado
        print("Ingresa un número entero entre 0 y 1000000.")


def seleccionar(registros, nombre):
    if not registros:
        return None
    while True:
        id = numero(f"ID del {nombre}: ")
        if id == 0:
            print("Operación cancelada.")
            return None
        elegido = next((r for r in registros if r.id == id), None)
        if elegido is not None:
            return elegido
        print(f"No existe un {nombre} con ese ID en el listado.")


def pedir_clave(registro=False):
    if registro:
        print("Contraseña: 8 a 128 caracteres, una mayúscula, una minúscula,")
        print("un número y un carácter especial (ej. @, # o !), sin espacios.")
    while True:
        clave = entrada_formulario("Contraseña (0 para volver): ", ocultar=True)
        try:
            if registro:
                validar_clave(clave)
            elif not clave or not clave.strip():
                raise ValueError("La contraseña es obligatoria.")
            elif len(clave) > 128:
                raise ValueError("La contraseña admite un máximo de 128 caracteres.")
        except ValueError as error:
            print(error)
            continue
        # El acceso conserva la compatibilidad con cuentas ya registradas.
        if not registro or clave == entrada_formulario("Repite la contraseña (0 para volver): ", ocultar=True):
            return clave
        print("Las contraseñas no coinciden. Ingresa y confirma la contraseña nuevamente.")


def pedir_cuenta():
    nombre = leer("Nombre", validar=nombre_usuario)
    correo = leer("Correo electrónico", validar=correo_valido)
    clave = pedir_clave(registro=True)
    return nombre, correo, clave


def pedir_destino(actual=None):
    if actual:
        print("Presiona Enter para conservar el valor entre corchetes.")
    nombre = leer("Nombre del destino", actual.nombre if actual else None,
                  lambda valor: texto(valor, "Nombre del destino", 2))
    ubicacion = leer("Ubicación", actual.ubicacion if actual else None,
                     lambda valor: texto(valor, "Ubicación", 2))
    costo = leer("Costo en CLP, sin separadores de miles (0.00 si es gratis)", actual.costoBase if actual else None, dinero)
    return DatosDestino(nombre, ubicacion, costo)


def pedir_paquete():
    while True:
        entrada = leer("IDs de destinos en orden, separados por coma (ej. 1,2)")
        try:
            partes = [valor.strip() for valor in entrada.split(",")]
            if not all(valor.isascii() and valor.isdigit() and len(valor) <= 7 for valor in partes):
                raise ValueError("Ingresa solo IDs enteros positivos separados por coma.")
            ids = [entero_positivo(int(valor), "ID de destino") for valor in partes]
            if not 2 <= len(ids) <= 50 or len(set(ids)) != len(ids):
                raise ValueError("Selecciona entre 2 y 50 destinos distintos, sin repetir IDs.")
            break
        except ValueError as error:
            print(error)
    inicio = leer("Inicio (AAAA-MM-DD)", validar=fecha)
    while True:
        termino = leer("Término (AAAA-MM-DD)", validar=fecha)
        if termino > inicio:
            break
        print("La fecha de término debe ser posterior al inicio.")
    while True:
        cupos = numero("Cupos totales: ")
        if cupos > 0:
            break
        print("Los cupos deben ser mayores que cero.")
    return DatosPaquete(ids, inicio, termino, cupos)


def mostrar_destinos(destinos):
    titulo("DESTINOS TURÍSTICOS", "Importes en pesos chilenos (CLP).")
    tabla(("ID", "Destino", "Ubicación", "Costo"),
          [(d.id, d.nombre, d.ubicacion, pesos(d.costoBase)) for d in destinos],
          "Todavía no hay destinos registrados.")


def mostrar_paquetes(paquetes):
    titulo("PAQUETES TURÍSTICOS", "Cupos: disponibles / totales.")
    tabla(("ID", "Recorrido", "Fechas", "Precio", "Cupos", "Estado"),
          [(p.id, " → ".join(d.nombreAcordado for d in p.detalles),
            f"{p.fechaInicio:%d/%m/%Y} al {p.fechaTermino:%d/%m/%Y}",
            pesos(p.precioActual), f"{p.cuposDisponibles}/{p.cuposTotales}",
            "Disponible" if p.estaDisponible() else "No disponible") for p in paquetes],
          "No hay paquetes para mostrar.")


def mostrar_historial(historial):
    titulo("MIS RESERVAS", "Solo se muestran las reservas de tu cuenta.")
    tabla(("Reserva", "Paquete", "Fechas", "Importe", "Registro"),
          [(r.id, r.paqueteId,
            f"{r.inicioContratado:%d/%m/%Y} al {r.terminoContratado:%d/%m/%Y}",
            pesos(r.importeConfirmado), r.fechaRegistro.strftime("%d/%m/%Y %H:%M UTC"))
           for r in historial], "Todavía no tienes reservas.")


def mostrar_usuarios(usuarios):
    titulo("USUARIOS NORMALES", "Cuentas sin privilegios de administración.")
    tabla(("ID", "Nombre", "Correo"), [(u.id, u.nombre, u.correo) for u in usuarios],
          "Todavía no hay usuarios normales registrados.")


def accion_administrador(app, sesion, opcion):
    if opcion == "1":
        mostrar_destinos(app.destinos.listar(sesion))
    elif opcion == "2":
        destino = app.destinos.registrar(sesion, pedir_destino())
        print(f"Destino {destino.id} registrado.")
    elif opcion in ("3", "4"):
        destinos = app.destinos.listar(sesion)
        mostrar_destinos(destinos)
        actual = seleccionar(destinos, "destino")
        if actual is None:
            return
        if opcion == "3":
            titulo("MODIFICAR DESTINO", f"Seleccionado: #{actual.id} · {actual.nombre}")
            app.destinos.modificar(sesion, actual.id, pedir_destino(actual))
            print("Destino actualizado correctamente.")
        elif entrada_formulario(f"¿Eliminar el destino #{actual.id}: {actual.nombre}? [s/N]: ").strip().lower() == "s":
            app.destinos.eliminar(sesion, actual.id)
            print("Destino eliminado correctamente.")
        else:
            print("Operación cancelada. El destino se conserva.")
    elif opcion == "5":
        mostrar_paquetes(app.paquetes.listarAdministracion(sesion))
    elif opcion == "6":
        mostrar_destinos(app.destinos.listar(sesion))
        paquete = app.paquetes.crear(sesion, pedir_paquete())
        print(f"Paquete {paquete.id} creado. Precio: CLP {paquete.precioActual:,.2f}.")
    elif opcion == "7":
        mostrar_paquetes(app.paquetes.listarAdministracion(sesion))
        id = numero("ID del paquete: ")
        print("Si tiene reservas, conserva destinos y fechas e ingresa una cantidad mayor de cupos.")
        app.paquetes.modificar(sesion, id, pedir_paquete())
        print("Paquete actualizado.")
    elif opcion == "8":
        id = numero("ID del paquete: ")
        if entrada_formulario("Confirmas eliminarlo? [s/N]: ").strip().lower() == "s":
            app.paquetes.eliminar(sesion, id)
            print("Paquete eliminado.")
    elif opcion == "9":
        print("CREAR USUARIO NORMAL (SIN PRIVILEGIOS DE ADMINISTRADOR)")
        nombre, correo, clave = pedir_cuenta()
        usuario = app.acceso.crearCliente(sesion, nombre, correo, clave)
        print(f"Usuario {usuario.nombre} creado. Puede ingresar con su correo: {usuario.correo}.")
    elif opcion == "10":
        mostrar_usuarios(app.acceso.listarClientes(sesion))
    else:
        raise ValueError("Selecciona una opción del menú.")


def accion_cliente(app, sesion, opcion):
    if opcion == "1":
        mostrar_paquetes(app.paquetes.consultar(sesion))
    elif opcion == "2":
        paquetes = app.paquetes.consultar(sesion)
        mostrar_paquetes(paquetes)
        id = numero("ID del paquete que deseas reservar: ")
        oferta = next((p for p in paquetes if p.id == id), None)
        if oferta is None or not oferta.estaDisponible():
            raise ValueError("Selecciona un paquete disponible.")
        print(f"Reservaras UN cupo por CLP {oferta.precioActual:,.2f}.")
        if entrada_formulario("Confirmas la reserva? [s/N]: ").strip().lower() == "s":
            reserva = app.reservas.reservar(sesion, id, oferta)
            print("Reserva confirmada. " + reserva.obtenerResumen())
        else:
            print("Solicitud descartada. No se registro ninguna reserva.")
    elif opcion == "3":
        mostrar_historial(app.reservas.historial(sesion))
    else:
        print("Opción inválida.")


def mostrar_error(error):
    if isinstance(error, MySQLError):
        print("\nNo se pudo completar la operación en la base de datos. Vuelve a intentarlo.")
    else:
        print(f"\nNo se completó la operación: {error}")


def mostrar_menu_sesion(usuario):
    # El formato de dos columnas cabe en el panel pequeño de VS Code.
    ancho = max(24, min(90, get_terminal_size((90, 24)).columns - 1))
    es_admin = usuario.obtenerRol() == Rol.ADMINISTRADOR
    perfil = "ADMINISTRACIÓN" if es_admin else "MI CUENTA"
    print(f"VIAJES AVENTURA | {perfil}"[:ancho])
    cuenta = f"{usuario.nombre} | {usuario.correo}"
    print(cuenta if len(cuenta) <= ancho else cuenta[:ancho - 3] + "...")
    print("─" * ancho)
    if es_admin:
        destinos = ("DESTINOS", " [1] Ver destinos", " [2] Registrar destino",
                    " [3] Modificar destino", " [4] Eliminar destino")
        paquetes = ("PAQUETES", " [5] Ver paquetes", " [6] Crear paquete",
                    " [7] Modificar paquete", " [8] Eliminar paquete")
        if ancho >= 56:
            columna = ancho // 2
            for izquierda, derecha in zip(destinos, paquetes):
                print(f"{izquierda:<{columna}}{derecha}")
            print("USUARIOS")
            print(f"{' [9] Crear usuario':<{columna}} [0] Cerrar sesión")
            print(" [10] Ver usuarios")
        else:
            print("\n".join(destinos))
            print("\n".join(paquetes))
            print("USUARIOS\n [9] Crear usuario\n [10] Ver usuarios")
    else:
        print(" [1] Consultar paquetes\n [2] Reservar un paquete\n [3] Ver mis reservas")
    if not es_admin or ancho < 56:
        print(" [0] Cerrar sesión")
    return es_admin


def menu_sesion(app, sesion):
    try:
        while True:
            limpiar_pantalla()
            app.acceso.autorizar(sesion)
            es_admin = mostrar_menu_sesion(sesion.usuario)
            opcion = input("Selecciona una opción: ").strip()
            if opcion == "0":
                return
            limpiar_pantalla()
            try:
                if es_admin:
                    accion_administrador(app, sesion, opcion)
                else:
                    accion_cliente(app, sesion, opcion)
            except OperacionCancelada:
                continue
            except (ValueError, PermissionError, MySQLError) as error:
                mostrar_error(error)
            input("\nPresiona Enter para volver al menú...")
    finally:
        try:
            app.acceso.cerrar(sesion)
        except (PermissionError, MySQLError):
            pass
        print("\nSesión finalizada.")


def menu_principal(app):
    while True:
        limpiar_pantalla()
        titulo("VIAJES AVENTURA", "Gestión de destinos, paquetes y reservas")
        print("  [1] Ingresar como administrador\n  [2] Ingresar como usuario\n  [3] Registrar usuario\n\n  [0] Salir")
        opcion = input("\nSelecciona una opción: ").strip()
        try:
            if opcion == "0":
                print("Hasta luego.")
                return
            if opcion in ("1", "2"):
                limpiar_pantalla()
                rol = Rol.ADMINISTRADOR if opcion == "1" else Rol.CLIENTE
                titulo("INICIAR SESIÓN", "Administrador" if opcion == "1" else "Usuario")
                correo = leer("Correo electrónico", validar=correo_valido)
                clave = pedir_clave()
                menu_sesion(app, app.acceso.iniciar(correo, clave, rol))
            elif opcion == "3":
                limpiar_pantalla()
                titulo("REGISTRAR USUARIO", "Cuenta sin privilegios de administración.")
                nombre, correo, clave = pedir_cuenta()
                app.acceso.registrar(nombre, correo, clave)
                print("\nCuenta creada correctamente. Elige Ingresar como usuario.")
                input("Presiona Enter para continuar...")
            else:
                raise ValueError("Selecciona una opción del menú.")
        except OperacionCancelada:
            continue
        except (ValueError, PermissionError, MySQLError) as error:
            mostrar_error(error)
            input("Presiona Enter para continuar...")
