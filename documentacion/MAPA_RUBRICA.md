# Correspondencia con el informe y la rúbrica

Referencia: informe `INFORME_EV4_revisado.docx`, 13 RF y 7 RNF. Se conserva su alcance y el vocabulario de las clases. Este archivo ayuda a localizar evidencia; la nota depende de la revisión docente y de la defensa individual.

## Requerimientos y código

| Requerimiento | Implementación principal | Comprobación |
| --- | --- | --- |
| RF-01 Registro | `ServicioAcceso.registrar`, `CRUDUsuario` | Nombre, correo normalizado único, contraseña válida y rol Cliente |
| RF-02 Acceso y cierre | `ServicioAcceso.iniciar/cerrar/autorizar`, `CRUDSesion` | Rechazo de credenciales, expiración y cierre persistido |
| RF-03 a RF-06 Destinos | `ServicioDestinos`, `CRUDDestino`, DTO `Destino` | Alta, cambio, consulta, eliminación libre y rechazo por asociaciones |
| RF-07 Crear paquete | `ServicioPaquetes.crear`, `Paquete`, `DetallePaquete` | Dos destinos distintos, fechas en orden y cupos enteros positivos |
| RF-08 Precio | `Paquete.calcularPrecio` | Decimal, suma exacta y conservación de condiciones acordadas |
| RF-09 Oferta y cupos | `ServicioPaquetes.consultar`, `Paquete.estaDisponible` | Sesión de cliente, contenido completo y paquetes agotados/iniciados marcados |
| RF-10 Reserva | `ServicioReservas.reservar`, `CRUDReserva`, `UnidadTrabajo` | Un cupo, titular desde sesión, importe/fechas guardados, concurrencia y rollback |
| RF-11 Historial | `ServicioReservas.historial`, `CRUDReserva.mostrarPorCliente` | Reservas propias e historial vacío |
| RF-12 Validaciones | `validaciones.py`, DTO y servicios | Campos, correo, dinero, fechas, IDs y cupos; rechazo sin cambios parciales |
| RF-13 Paquetes | `ServicioPaquetes.modificar/eliminar` | Sin reservas: cambios/eliminación; con reservas: solo aumento de cupos |
| RNF-01 Credenciales | `seguridad.py` y `ServicioAcceso` | Sal independiente, PBKDF2, límites y ausencia de contraseñas en base/salidas |
| RNF-02 Autorización | `ServicioAcceso.usuarioAutorizado` | Rol desde la base, operaciones privadas y rechazo de una sesión inventada |
| RNF-03 Confidencialidad | Servicios y salidas del menú | Historial del titular y ausencia de exposición de secretos; límites del archivo local descritos en README |
| RNF-04 Integridad | SQLite, claves foráneas, transacciones y trigger | Reinicio, último cupo disputado y fallo real de guardado |
| RNF-05 Usabilidad | `menus.py` | Español, confirmaciones, descartes, mensajes de error y catálogos vacíos |
| RNF-06 Rendimiento | `pruebas/medir_rendimiento.py` | 100 paquetes, 500 reservas y cinco muestras por consulta, máximo dos segundos |
| RNF-07 Mantenimiento | DAO, DTO, servicios y menú separados | Cálculo de precio y disponibilidad probados sin interfaz ni base |

## Los 20 criterios

| Ítem | Evidencia y estado |
| --- | --- |
| 1. RF y RNF | Documentados en el informe; implementación localizada en la tabla anterior |
| 2. Clasificación/prioridad | Informe, apartado 2; no se modifica la prioridad al reorganizar carpetas |
| 3. Redacción técnica | Informe, apartados 1 y 3; los identificadores se conservan |
| 4. Problema del cliente | Informe, apartado 4; el integrante debe explicar la relación en la defensa |
| 5. BPMN | Informe, apartado 5; el código sigue permisos, alternativas y transacción de reserva |
| 6. Casos de uso | Informe, apartado 6; menús de cliente/administrador y servicios correspondientes |
| 7. Clases UML | Informe, apartado 7; DTO y servicios mantienen los nombres principales |
| 8. Trazabilidad | Informe, apartado 8, y mapa de este archivo; debe validarse también en la defensa |
| 9. Roles | Informe, apartado 9; Juan coordinador formal, Lucas y Alexander según el reparto acordado |
| 10. Product Backlog | Informe, apartado 10; no se presenta como prueba de aportes individuales ejecutados |
| 11. Sprint Backlogs | Informe, apartado 11; el equipo debe actualizar estados con su avance real |
| 12. Tiempos/entregables | Informe, apartado 12; las estimaciones originales no son horas realmente medidas |
| 13. POO y UML | Usuario abstracta, herencia de Cliente/Administrador, polimorfismo, propiedades y entidades de dominio |
| 14. Persistencia | `DAO/Conexion.py`, SQL, DAO y prueba de reapertura con datos conservados |
| 15. CRUD | Destinos y paquetes completos dentro de las restricciones; reservas se crean/consultan, no se cancelan |
| 16. IA crítica | Registro técnico en `REVISION_IA_SEGURIDAD.md` y pruebas; cada estudiante debe revisarlo y argumentarlo personalmente |
| 17. Librerías de autenticación | hashlib, hmac, secrets y getpass de la biblioteca estándar; parámetros y fuentes oficiales documentados |
| 18. Credenciales | Validaciones, sal/derivación, error genérico, bloqueo y sesión con expiración; pruebas positivas y negativas |
| 19. Protección de datos | Claves derivadas, tokens resumidos, roles y titularidad; no existe cifrado integral del archivo SQLite, por lo que no se promete confidencialidad frente a quien pueda leerlo directamente |
| 20. Evaluación de seguridad | Matriz de riesgos, decisiones contrastadas con fuentes y comprobaciones ejecutadas; defensa y revisión humana pendientes del equipo |

## Ajustes de implementación respecto del dibujo UML

- Se mantienen `Usuario`, `Cliente`, `Administrador`, `Sesion`, `Destino`, `Paquete`, `DetallePaquete`, `Reserva`, `DatosDestino`, `DatosPaquete` y `Rol`.
- Los cuatro servicios conservan los nombres y operaciones principales del informe. Los DAO concretan el almacenamiento detrás de los repositorios.
- Los alias `guardar/obtener/listar` permiten relacionar el contrato `IRepositorio` del UML con los nombres EV3 `agregar/editar/consultaParticular/mostrarTodos`. Las operaciones fuera del alcance, como eliminar cuentas o reservas confirmadas, se rechazan expresamente.
- `UnidadTrabajo` representa `IUnidadTrabajo`. En los servicios se usa `with UnidadTrabajo(...)`: ese bloque es la operación atómica. `ejecutarAtomico` conserva la alternativa del contrato. En SQLite `bloquearPaquete` se apoya en `BEGIN IMMEDIATE`, que reserva la escritura de la base; no simula un `SELECT FOR UPDATE` que SQLite no ofrece.
- `/cuposDisponibles` se calcula al leer: cupos totales menos reservas. No se mantiene un contador adicional. Los importes se manipulan con Decimal y se guardan como centavos enteros para evitar errores binarios.
- Las credenciales tienen un contador de fallos y las sesiones un vencimiento, detalles adicionales del acceso seguro. El rol almacenado reconstruye el subtipo; en el objeto Usuario se obtiene por polimorfismo.
- El identificador de Sesion se concreta como un token aleatorio de texto en vez de un entero predecible. La fecha de registro es un datetime en el DTO y se serializa como ISO 8601 en SQLite; las fechas de viaje son objetos date.
- Se mantienen nombres de campos camelCase del informe en DTO/servicios, y nombres SQL con guion bajo dentro de DAO. Esta diferencia de escritura no crea conceptos nuevos.

Los documentos del informe enviados previamente describían código pendiente. No se cambia retrospectivamente esa planificación ni se atribuyen aportes humanos. Para la entrega final, el equipo debe incorporar los resultados reales de `evidencias/` y explicar las decisiones que haya revisado personalmente.
