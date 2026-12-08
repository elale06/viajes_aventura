# Viajes Aventura - Evaluacion 4

Aplicacion de consola Python con MySQL, organizada en DAO, DTO, servicios y menus. phpMyAdmin permite importar y consultar la base. El programa se inicia desde main.py.

## Preparacion de la conexion

1. Inicia el servidor MySQL de AppServ.
2. Importa viajes_aventura.sql en phpMyAdmin. Crea la base viajes_aventura y sus seis tablas sin eliminar datos existentes.
3. Si falta la dependencia, instala con: python -m pip install -r requerimientos.txt.
4. Configura la clave MySQL una sola vez en conexion.local.ini, seccion [mysql], campo password. Sustituye el texto de ejemplo por la clave, sin comillas. Este archivo esta excluido de Git y no se debe compartir ni incluir en la entrega.
5. Abre main.py en VS Code y ejecutalo, o utiliza python main.py.

La conexion utiliza por defecto 127.0.0.1:3306, usuario root y base viajes_aventura. Se puede cambiar con --host, --puerto, --usuario y --base. Tambien se admiten MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_DATABASE y MYSQL_PASSWORD. MYSQL_PASSWORD tiene prioridad sobre conexion.local.ini. Esta configuracion es independiente de las cuentas de la aplicacion; el login habitual no pide claves de Windows ni de MySQL.

## Primer inicio y acceso por rol

Si no existe administrador, el sistema solicita crear la primera cuenta administradora con nombre, correo y contrasena de 12 a 128 caracteres. Si ya existe, conserva esa cuenta y muestra directamente las opciones de acceso.

El menu principal permite:

- 1 Ingresar como administrador.
- 2 Ingresar como usuario.
- 3 Registrar usuario sin privilegios de administrador.
- 0 Salir.

Despues de seleccionar el tipo de cuenta, ingresa el correo y la contrasena de Viajes Aventura. El servicio consulta el rol real en la base y rechaza las credenciales si no corresponden al tipo seleccionado. La base permite un solo administrador.

Para crear un usuario desde administracion: ingresa como administrador y elige 9 Crear usuario normal. Ingresa nombre, correo y contrasena, y repitela para confirmar. La operacion verifica la sesion y el rol del administrador y siempre asigna el rol cliente a la nueva cuenta. Cierra sesion con 0 y elige 2 Ingresar como usuario para probarla.

La opcion --crear-admin permite preparar la primera cuenta sin entrar al menu. Si ya existe un administrador, no lo reemplaza ni crea otro.

## Demostracion del negocio

1. Como administrador, registra dos destinos, por ejemplo Valparaiso por 27000 CLP y Olmue por 18000 CLP.
2. Crea un paquete con ambos destinos, fechas futuras y dos cupos. El precio sera 45000 CLP.
3. Crea un usuario normal con la opcion 9 y cierra sesion.
4. Ingresa como usuario, consulta paquetes, confirma una reserva y revisa Mi historial. Quedara un cupo disponible.

Los costos se ingresan sin separadores de miles y con punto para decimales. Se utiliza Decimal y se almacenan centavos enteros. Una reserva consume un cupo y conserva importe y fechas.

## Donde buscar en la interrogacion

| Archivo o carpeta | Responsabilidad |
| --- | --- |
| main.py | Conexion e inicializacion del primer administrador |
| menus.py | Login por rol, opcion 9 y formularios |
| servicios/ServicioAcceso.py | Autenticacion, permisos y creacion de cuentas |
| DTO/ | Clases Usuario, Cliente, Administrador, Destino, Paquete y Reserva |
| DAO/Conexion.py | Conexion PyMySQL y consultas parametrizadas |
| DAO/CRUD*.py | Consultas SQL con parametros %s |
| DAO/UnidadTrabajo.py | Commit, rollback y bloqueo FOR UPDATE del paquete |
| servicios/ | Reglas de destinos, paquetes y reservas |
| seguridad.py | Hash de contrasenas con sal y sesiones |
| viajes_aventura.sql | Tablas y relaciones para phpMyAdmin |

Las reservas y los cambios administrativos comparten una transaccion. Antes de reservar se bloquea el paquete y se consulta la cantidad de reservas con aislamiento READ COMMITTED. Los intentos de autenticacion bloquean la cuenta mientras actualizan el contador de fallos. Seleccionar un rol en el menu nunca cambia el rol almacenado de la cuenta.

## Versiones anteriores y verificacion

agencia.py y base.py pertenecen a la implementacion anterior con SQLite. main.py utiliza aplicacion.py y los DAO de MySQL. Las pruebas, mediciones, documentos y evidencias que mencionan SQLite corresponden a esa version anterior; sus resultados no prueban esta adaptacion a MySQL.

Las verificaciones aisladas del login no sustituyen las pruebas contra la base real. Antes de exponer, comprobar primer inicio, creacion de usuario por administrador, acceso por cada rol, rechazo del rol incorrecto, permisos, CRUD, reservas e historial en MySQL.
