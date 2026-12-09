# Documentación técnica — Heal_GrubTheme v0.1.0

## 1. Arquitectura

El proyecto separa los recursos visuales, la automatización del sistema y las pruebas.

| Archivo | Responsabilidad |
| --- | --- |
| `scripts/common.py` | Constantes, ejecución de comandos, validaciones comunes, construcción de la configuración, gestión de `menu_auto_hide`, bloqueo y escrituras atómicas. |
| `scripts/install.py` | Validación de recursos, respaldo original, instalación, configuración de GRUB y recuperación ante fallos. |
| `scripts/uninstall.py` | Validación de la instalación, respaldo del estado personalizado, restauración, retirada del tema y recuperación ante fallos. |
| `scripts/generate_menu_box.py` | Generación del panel semitransparente mediante Pillow. |
| `scripts/generate_selection.py` | Generación del indicador de selección mediante Pillow. |
| `theme/theme.txt` | Posición, apariencia y comportamiento visual del menú. |

Los dos scripts principales importan las utilidades compartidas desde `common.py`. Su función `main()` adquiere `operation_lock()` y llama a `execute()`, que orquesta la operación correspondiente.

## 2. Rutas del sistema

| Ruta | Uso |
| --- | --- |
| `/etc/default/grub` | Configuración editable de GRUB. |
| `/boot/grub2/grub.cfg` | Configuración generada mediante `grub2-mkconfig`. |
| `/boot/grub2/grubenv` | Variables persistentes de GRUB. |
| `/boot/grub2/themes/Heal_GrubTheme/` | Recursos instalados del tema. |
| `/var/lib/heal-grub-theme/backup/` | Respaldo original activo. |
| `/run/lock/heal-grub-theme.lock` | Archivo de bloqueo compartido. |

El proyecto no ejecuta `grub2-install`, no reinstala el cargador de arranque ni escribe directamente en la partición EFI.

## 3. Instalación

1. Adquirir el bloqueo exclusivo del proyecto.
2. Validar permisos, Fedora, UEFI, comandos y archivos necesarios.
3. Rechazar una instalación duplicada o un respaldo activo existente.
4. Crear un respaldo temporal, comprobarlo y renombrarlo como `backup/`.
5. Copiar los recursos del tema a `/boot/grub2/themes/Heal_GrubTheme/`.
6. Actualizar `/etc/default/grub` mediante escritura atómica y desactivar `menu_auto_hide`.
7. Regenerar `grub.cfg` y validar su sintaxis y la referencia al tema.
8. Finalizar sin reiniciar automáticamente.

Las propiedades modificadas son:

```bash
GRUB_TIMEOUT=10
GRUB_TIMEOUT_STYLE=menu
GRUB_TERMINAL_OUTPUT="gfxterm"
GRUB_GFXMODE=auto
GRUB_THEME="/boot/grub2/themes/Heal_GrubTheme/theme.txt"
```

La función `build_grub_configuration()` conserva las demás líneas de la configuración original y reemplaza las asignaciones simples de estas cinco propiedades. No es un analizador completo de sintaxis de shell.

Si la instalación falla después de crear el respaldo, `restore_backup()` intenta recuperar los archivos originales y el valor original de `menu_auto_hide`. Tras una recuperación satisfactoria, el respaldo se archiva como `failed-install-*/backup/` para permitir una nueva instalación.

## 4. Desinstalación

1. Adquirir el bloqueo y validar el sistema, la instalación y el respaldo original.
2. Comparar `/etc/default/grub` con la configuración que habría generado el instalador. Cancelar si existen cambios posteriores.
3. Crear un respaldo del estado personalizado en `uninstall-*/`, incluyendo los recursos del tema.
4. Restaurar `/etc/default/grub` y el valor original de `menu_auto_hide`.
5. Regenerar `grub.cfg` y comprobar que no contenga referencias al tema.
6. Eliminar el directorio instalado del tema.
7. Archivar el respaldo original en `uninstall-*/original-backup/`.

Ante un fallo después de respaldar el estado personalizado, `rollback()` intenta recuperar los recursos, los archivos de configuración y el respaldo original activo.

Solo se restaura la variable `menu_auto_hide` de `grubenv`; no se sobrescribe indiscriminadamente el archivo de variables con una copia antigua.

## 5. Protecciones implementadas

- `fcntl.flock()` adquiere un bloqueo exclusivo no bloqueante compartido por ambos scripts. No protege frente a otros programas que no respeten ese mismo bloqueo.
- El respaldo original se prepara en un directorio temporal antes de activar `backup/`.
- `atomic_write()` crea un archivo temporal en el mismo directorio del destino, conserva su propietario, permisos y atributos extendidos, sincroniza el contenido y utiliza `os.replace()`.
- `atomic_copy()` aplica ese mecanismo a la restauración de archivos existentes.
- `grub2-script-check` verifica sintaxis; no garantiza por sí solo que el equipo pueda arrancar.

Las escrituras atómicas protegen archivos individuales, no convierten toda la instalación en una transacción. La regeneración de GRUB y la modificación de `grubenv` continúan a cargo de las herramientas de GRUB.

### Códigos de salida

| Código | Significado |
| --- | --- |
| `0` | Operación completada. |
| `1` | Operación rechazada o cancelada; puede incluir una recuperación satisfactoria. Revisar los mensajes. |
| `2` | Fallo crítico durante la recuperación. No reiniciar hasta revisar la configuración. |

## 6. Pruebas realizadas

Entorno: Fedora 45, UEFI, máquina virtual QEMU/KVM `fedora-test`. Resultados comunicados durante el desarrollo de la versión 0.1.0.

| Prueba | Resultado |
| --- | --- |
| Instalación, desinstalación y reinstalación normales | Superada |
| Instalación duplicada | Rechazada correctamente |
| Desinstalación sin tema | Rechazada correctamente |
| Recurso gráfico faltante | Detectado antes de instalar |
| Rollback tras regenerar GRUB durante instalación | Superada |
| Archivado tras rollback y posterior reinstalación | Superada |
| Rollback tras archivar el respaldo durante desinstalación | Superada |
| Bloqueo del instalador y del desinstalador | Superada |
| Escritura atómica y fallo simulado antes del reemplazo | Superada |
| Regresión final y arranque posterior a la restauración | Superada |

### Ejecutar las pruebas unitarias

Desde la raíz del proyecto, sin permisos de administrador:

```bash
python3 tests/test_atomic_write.py
```

### Ejecutar las pruebas de integración

**Solo en la máquina virtual de pruebas `fedora-test`, con un snapshot o medio de recuperación disponible.** No ejecutar estos scripts en el equipo físico. La comprobación del nombre de host de las pruebas no constituye una detección infalible de virtualización.

Comenzar con el tema desinstalado y ejecutar cada comando por separado. Continuar únicamente cuando los resultados sean los esperados:

```bash
sudo python3 tests/test_install_rollback.py
sudo python3 scripts/install.py
sudo python3 tests/test_uninstall_rollback.py
sudo python3 scripts/uninstall.py
```

Los fallos simulados dentro de las pruebas son intencionales. La prueba debe terminar con `[SUCCESS] Rollback test passed.` y las siete comprobaciones `[PASS]`.

Para verificar el bloqueo, ejecutar los siguientes comandos por separado:

```bash
sudo flock /run/lock/heal-grub-theme.lock python3 scripts/install.py
sudo flock /run/lock/heal-grub-theme.lock python3 scripts/uninstall.py
```

Ambos deben rechazar la operación con `Another Heal_GrubTheme operation is running.` y código de salida `1`.

### Verificación de la restauración en la VM

En el entorno utilizado para desarrollar el proyecto existe un respaldo manual previo a la instalación:

```bash
sudo diff -u ~/grub-backup/grub /etc/default/grub
sudo grub2-script-check /boot/grub2/grub.cfg
```

Si no hay diferencias ni errores y las operaciones terminaron correctamente, se puede comprobar el arranque de la VM mediante `sudo reboot`.

## 7. Limitaciones y tareas pendientes

- No se ha validado todavía la instalación en un equipo físico con Fedora y Windows, ni la presentación de todas sus entradas a distintas resoluciones.
- No se garantiza compatibilidad con otras distribuciones, BIOS heredada o configuraciones de Fedora no probadas.
- Se observó de forma intermitente la omisión del menú durante reinicios de la VM. La causa exacta con el tema instalado no fue confirmada. Después de desinstalar se verificó que el menú original seguía disponible mediante `menu_show_once=1`; el ocultamiento automático puede ser normal en Fedora.
- No se han probado todos los posibles fallos de E/S, interrupciones forzadas, cortes de energía, cambios concurrentes de otras herramientas ni fallos del propio rollback. Tampoco se ha inyectado un fallo específico en cada fase de creación de respaldos.
- El archivo de bloqueo no sustituye a un sistema de recuperación externo. Los respaldos permanecen en el mismo equipo y se acumulan; no hay limpieza automática.
- Las licencias del código y de los recursos gráficos deben revisarse antes de distribuir la versión pública.
