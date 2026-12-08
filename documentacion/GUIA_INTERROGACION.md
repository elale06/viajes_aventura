# Dónde buscar durante la interrogación

Abre la carpeta completa en VS Code. Usa **Ctrl+P** para escribir un nombre de archivo y **Ctrl+Shift+F** para buscar una función en todo el proyecto. Los nombres conservan el estilo trabajado en EV3.

| Si preguntan… | Abre… | Busca… | Explicación breve |
| --- | --- | --- | --- |
| ¿Dónde comienza el programa? | `main.py` | `main` | Prepara la aplicación y abre el menú. |
| ¿Qué hace cada opción? | `menus.py` | `accion_administrador` o `accion_cliente` | Recibe datos, llama al servicio y presenta el resultado. |
| ¿Qué son DAO y DTO aquí? | `DAO/CRUDDestino.py` y `DTO/Destino.py` | `agregar` y `class Destino` | El DAO consulta la base; el DTO representa el objeto y sus reglas propias. |
| ¿Dónde conecta a la base? | `DAO/Conexion.py` | `__init__` | Abre SQLite y activa las claves foráneas. |
| ¿Dónde están las tablas? | `DAO/base_datos.sql` | `CREATE TABLE` | Relaciona usuarios, sesiones, destinos, paquetes, detalles y reservas. |
| ¿Dónde se hace el CRUD? | `DAO/CRUDDestino.py` y `CRUDPaquete.py` | `agregar`, `editar`, `eliminar`, `mostrarTodos` | Son INSERT, UPDATE, DELETE y SELECT, con valores separados del SQL. |
| ¿Por qué no usan MySQL de EV3? | `README.md` | `Qué cambió` | La persistencia del informe se implementó con SQLite, sin un servidor adicional. |
| ¿Dónde está la herencia? | `DTO/Cliente.py` y `Administrador.py` | `class Cliente(Usuario)` | Ambas clases heredan identidad y verificación de contraseña. |
| ¿Dónde está la abstracción? | `DTO/Usuario.py` | `@abstractmethod` | Usuario define un comportamiento común, pero necesita un subtipo concreto. |
| ¿Dónde está el polimorfismo? | Los mismos archivos | `obtenerRol` | El mismo método responde distinto según Cliente o Administrador. |
| ¿Dónde está el encapsulamiento? | `DTO/Usuario.py` o `Destino.py` | `__correo`, `@property`, `actualizar` | Los atributos internos no se asignan desde el menú; los cambios se validan. |
| ¿Cómo se calcula el precio? | `DTO/Paquete.py` | `calcularPrecio` | Suma los costos acordados de los detalles con Decimal. |
| ¿Por qué no cambia un viaje vendido? | `DTO/DetallePaquete.py` y `ServicioPaquetes.py` | `_detalles`, `modificar` | El paquete conserva una copia de las condiciones; con reservas solo aumenta cupos. |
| ¿Cómo se protegen las contraseñas? | `seguridad.py` | `proteger`, `derivar`, `verificar` | No se guarda la clave; se guarda una derivación con una sal independiente. |
| ¿Cómo se inicia o cierra sesión? | `servicios/ServicioAcceso.py` | `iniciar`, `cerrar` | Se comprueba la cuenta y se registra o invalida la sesión en la base. |
| ¿Cómo se comprueban permisos? | `servicios/ServicioAcceso.py` | `usuarioAutorizado` | Obtiene usuario y rol desde la sesión guardada, sin confiar en el menú. |
| ¿Cómo evita ver reservas ajenas? | `ServicioReservas.py` y `CRUDReserva.py` | `historial`, `mostrarPorCliente` | El ID del cliente se obtiene de la sesión, no se pide por pantalla. |
| ¿Cómo evita vender el último cupo dos veces? | `ServicioReservas.py`, `UnidadTrabajo.py`, `Conexion.py` | `reservar`, `bloquearPaquete`, `BEGIN IMMEDIATE` | Bloquea las escrituras, vuelve a contar reservas y confirma todo en una transacción. SQLite no hace un bloqueo exclusivo de una sola fila. |
| ¿Qué ocurre si falla el guardado? | `DAO/UnidadTrabajo.py` | `__exit__`, `rollback` | Se revierten los cambios; el cupo se deriva de reservas confirmadas y no queda consumido. |
| ¿Dónde están las validaciones? | `validaciones.py` y los DTO | `correo_valido`, `dinero`, `fecha`, `entero_positivo` | Se rechazan campos vacíos, formatos inválidos, importes negativos y cupos incorrectos. |
| ¿Qué pruebas ejecutaron? | `pruebas/test_sistema.py` y `evidencias/` | `test_dos_conexiones`, `test_fallo_real` | Hay comprobaciones reales sobre bases temporales, no solo capturas del menú. |
| ¿Dónde está el análisis de IA? | `documentacion/REVISION_IA_SEGURIDAD.md` | Tabla de decisiones | Expone qué se conservó, modificó o descartó y cómo se comprobó. Cada integrante debe explicar su revisión personal real. |

## Explicar una reserva en cuatro pasos

1. `menus.py` muestra el paquete y solicita confirmación de **un cupo**.
2. `ServicioReservas.reservar` verifica la sesión de cliente y la disponibilidad dentro de la transacción.
3. `CRUDReserva.agregar` guarda cliente, paquete, fecha, importe y fechas contratadas.
4. `UnidadTrabajo` hace commit si todo salió bien o rollback si hubo un error. El cupo disponible es total de cupos menos cantidad de reservas.

No memoricen números de línea: los archivos y nombres de método son referencias más estables. No afirmen que revisaron personalmente una parte que todavía no han leído o ejecutado.
