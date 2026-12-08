# Revisión técnica del código y de la seguridad

Este registro describe cambios y comprobaciones efectuados durante esta adaptación con apoyo de IA. No afirma que Juan, Lucas o Alexander ya hayan revisado personalmente el código, ni sustituye su defensa individual.

## Decisiones de uso, modificación y descarte

| Propuesta/base revisada | Decisión y motivo | Validación concreta |
| --- | --- | --- |
| Organización DAO/DTO de EV3 | Conservar términos conocidos y consultas separadas; agregar servicios para reglas y permisos | SQL de aplicación concentrado en DAO; menús llaman a servicios |
| `agencia.py` mezclaba negocio y SQL | Separar en servicios y CRUD por entidad para localizar cada responsabilidad | Pruebas del flujo integrado y cálculo sin interfaz/base |
| Alias en vez de nombre/correo | Modificar según RF-01: nombre, correo normalizado único y contraseña | Registro válido, correo duplicado y rechazo de formatos |
| Reserva de varias plazas y cancelación | Descartar para mantener el alcance del informe: una reserva consume un cupo | Último cupo, historial, restricciones y menú sin esas funciones |
| Paquetes referenciaban nombres actuales del catálogo | Guardar nombre, ubicación y costo acordados en cada detalle | Cambiar el catálogo no modifica el paquete ni reservas existentes |
| Comparar SQL mediante concatenación | Descartar; utilizar parámetros `?` | Texto con apariencia de inyección se almacena como texto y no ejecuta SQL |
| Commit independiente en cada DAO, como en EV3 | Modificar: compartir una conexión en UnidadTrabajo | Fallo tras INSERT revierte; dos conexiones no venden el mismo último cupo |
| Capturar todo error y retornar `None` | Descartar ese patrón como señal de éxito; propagar el fallo para rollback y mostrar mensaje controlado arriba | Prueba de fallo real, sin reserva parcial ni pérdida de cupo |
| SHA-256 rápido como protección de contraseña | No usarlo para contraseñas. Mantener PBKDF2-HMAC-SHA256 con 600000 iteraciones y sal aleatoria | Bases con misma clave ficticia tienen sales y derivados distintos |
| Rol o ID de cliente recibido del menú | Descartar como autoridad; resolver identidad desde la sesión guardada | Una sesión con token de cliente y objeto Administrador falsificado se rechaza para administrar |
| Mostrar claves, hashes o tokens para depurar | No incluir esos datos en salidas ni registros | Inspección del código y comprobación de salida del menú |

## Riesgos, medidas y límites

| Riesgo | Medida implementada | Evidencia o límite |
| --- | --- | --- |
| Contraseñas expuestas | PBKDF2 con sal de 16 bytes por cuenta; getpass; sin claves predeterminadas | Prueba inspecciona columnas y ausencia de clave legible |
| Intentos reiterados | Cinco fallos provocan bloqueo de cinco minutos; error genérico | Prueba de bloqueo y recuperación con reloj controlado |
| Sesión reutilizada tras salir | Token aleatorio de 32 bytes; resumen del token en base; cierre persistente y vencimiento de ocho horas | Una copia del objeto no reactiva una sesión cerrada |
| Elevación de rol o historial ajeno | Servicios consultan la sesión y usuario guardados; historial sin ID de cliente de entrada | Pruebas de rol falso, sesión falsa e historial exclusivo |
| Inyección SQL | Parámetros separados de las sentencias | Prueba con nombre que contiene SQL aparente |
| Sobreventa y datos parciales | BEGIN IMMEDIATE, transacción única, FK y trigger de cupo | Dos conexiones concurrentes; fallo posterior al INSERT |
| Cambios en lo contratado | Snapshots de detalles y reserva; paquete reservado solo admite aumento de cupos | Precio, fechas y destinos se conservan |
| Lectura directa de SQLite | Ubicación por perfil de usuario, sin bases personales en el ZIP | NO cifra nombres/correos/reservas en el archivo; depende de la protección del equipo. Para datos reales harían falta medidas adicionales de despliegue, permisos y cifrado, validadas aparte |
| Dependencias y ejecución | Biblioteca estándar; no descargas dinámicas ni SQL del usuario | Python oficial 3.10+ con sqlite3/hashlib; comprobar en el equipo de exposición |

PBKDF2 se eligió por estar disponible en la biblioteca estándar de Python y conservar una solución fácil de instalar y explicar. No se presenta como la única opción: OWASP recomienda Argon2id de forma general y publica también un factor de 600000 para PBKDF2-HMAC-SHA256. No se afirma una certificación FIPS por utilizar esa función. Las iteraciones son costo de trabajo, no cifrado reversible.

La comparación usa `hmac.compare_digest`. SHA-256 se utiliza únicamente para resumir el token de sesión, que ya tiene alta entropía aleatoria; no reemplaza la derivación de contraseñas. La revisión descarta ocultar botones como único control de permisos.

## Fuentes técnicas consultadas

- Python Software Foundation, `sqlite3`: parámetros y control de transacciones. https://docs.python.org/3/library/sqlite3.html
- Python Software Foundation, `hashlib`: derivación PBKDF2 y uso de sal. https://docs.python.org/3/library/hashlib.html
- Python Software Foundation, `hmac.compare_digest`: comparación de derivados. https://docs.python.org/3/library/hmac.html
- Python Software Foundation, `secrets`: aleatoriedad para sales y tokens. https://docs.python.org/3/library/secrets.html
- SQLite, transacciones y BEGIN IMMEDIATE. https://www.sqlite.org/lang_transaction.html
- OWASP, Password Storage Cheat Sheet. https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html

## Antes de defender

Cada integrante debe ejecutar las pruebas en su equipo, leer los archivos de su responsabilidad y registrar su aporte real. Debe poder explicar al menos un rechazo, una corrección y la prueba que lo demuestra. Las evidencias incluidas se obtuvieron en el entorno de preparación; no acreditan tiempos ni tareas realizadas previamente por el equipo.
