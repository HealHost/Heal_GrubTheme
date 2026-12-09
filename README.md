# Heal_GrubTheme

Tema personalizado para GRUB2 con estética de terminal, diseñado para Fedora Linux con arranque UEFI. Incluye recursos gráficos y scripts en Python para instalar, desinstalar y recuperar la configuración anterior ante determinados errores.

**Versión:** 0.1.0 — experimental.

## Características

- Fondo HEALHOST monocromático, optimizado en JPEG.
- Panel semitransparente, tipografía monoespaciada e iconos pixel art.
- Texto blanco e indicador de selección verde (`#00AA00`).
- Temporizador de 10 segundos con el comportamiento predeterminado de GRUB2: se cancela al interactuar con el menú.
- Instalación y desinstalación mediante Python.
- Respaldos automáticos, recuperación ante errores y bloqueo de operaciones simultáneas del proyecto.
- Escrituras atómicas de los archivos de configuración que modifican directamente los scripts.

## Compatibilidad y requisitos

El proyecto se ha probado en una máquina virtual Fedora 45 con UEFI, utilizando QEMU/KVM y Virt-Manager. La compatibilidad con un equipo físico con dual boot Fedora/Windows todavía no ha sido validada.

- Fedora Linux con GRUB2 y las rutas tradicionales de configuración de Fedora.
- Arranque UEFI.
- Python 3.10 o superior.
- Permisos de administrador (`sudo`).
- Comandos `grub2-mkconfig`, `grub2-script-check` y `grub2-editenv`.

Los scripts de instalación y desinstalación utilizan la biblioteca estándar de Python. Pillow solo es necesario para regenerar los recursos gráficos mediante los scripts de generación.

> **Advertencia:** modificar el cargador de arranque implica riesgos. Realiza un respaldo externo y dispone de un medio de recuperación antes de utilizar este proyecto en un equipo físico. No se garantiza la recuperación ante cortes de energía, terminaciones forzadas o todos los errores posibles. No se recomienda su uso en otras distribuciones o configuraciones no probadas.

## Instalación

Clona el repositorio:

```bash
git clone https://github.com/HealHost/Heal_GrubTheme.git
cd Heal_GrubTheme
```

Ejecuta el instalador:

```bash
sudo python3 scripts/install.py
```

Si la instalación termina con `[SUCCESS]`, reinicia el equipo:

```bash
sudo reboot
```

El instalador copia el tema a `/boot/grub2/themes/Heal_GrubTheme/`, modifica las propiedades necesarias de `/etc/default/grub`, desactiva `menu_auto_hide` y regenera `/boot/grub2/grub.cfg`. Conserva un respaldo de los archivos originales.

Si aparece un error crítico o una advertencia de no reiniciar, revisa el estado de GRUB antes de continuar.

## Desinstalación

Desde la raíz del proyecto:

```bash
sudo python3 scripts/uninstall.py
```

Si termina correctamente, reinicia:

```bash
sudo reboot
```

El desinstalador restaura `/etc/default/grub` y el valor original de `menu_auto_hide`, regenera la configuración de GRUB y retira el tema. Los respaldos se conservan. Si se detectan cambios posteriores en `/etc/default/grub`, la operación se cancela y requiere revisión manual.

Si la configuración original tenía activado el ocultamiento automático, Fedora puede iniciar directamente sin mostrar el menú. Esto no implica necesariamente un fallo de desinstalación.

## Respaldos

Los respaldos se almacenan en `/var/lib/heal-grub-theme/`:

| Directorio | Contenido |
| --- | --- |
| `backup/` | Configuración original de la instalación activa. |
| `failed-install-*/` | Respaldos archivados después de una recuperación de instalación. |
| `uninstall-*/` | Estado previo a una desinstalación y, si se completa, su respaldo original archivado. |

No elimines manualmente `backup/` mientras el tema esté instalado o exista una recuperación pendiente.

## Estructura del proyecto

```text
Heal_GrubTheme/
├── theme/                         # Recursos gráficos y configuración visual
├── scripts/
│   ├── common.py                  # Rutas, utilidades y protecciones compartidas
│   ├── install.py                 # Instalación y recuperación
│   ├── uninstall.py               # Desinstalación y recuperación
│   ├── generate_menu_box.py       # Generador del panel
│   └── generate_selection.py      # Generador del indicador de selección
├── tests/
│   ├── test_atomic_write.py
│   ├── test_install_rollback.py
│   └── test_uninstall_rollback.py
├── design/                        # Recursos de diseño
├── docs/                          # Documentación técnica
├── requirements.txt
└── README.md
```

## Desarrollo y pruebas

Para instalar las dependencias de generación gráfica con `uv`:

```bash
uv venv
uv pip install -r requirements.txt
```

Las pruebas unitarias de escritura atómica utilizan archivos temporales y no necesitan permisos de administrador:

```bash
python3 tests/test_atomic_write.py
```

Las pruebas de rollback son pruebas de integración que modifican archivos reales de GRUB. Están destinadas exclusivamente a la máquina virtual de pruebas `fedora-test`. **No las ejecutes en un equipo físico.** Consulta [la documentación técnica](docs/technical.md) para conocer los requisitos y el orden de ejecución.

## Estado del proyecto

- [x] Diseño visual y recursos gráficos.
- [x] Instalación, desinstalación y reinstalación en máquina virtual.
- [x] Pruebas de recuperación ante fallos simulados.
- [x] Pruebas de bloqueo y escrituras atómicas.
- [ ] Validación en equipo físico con dual boot Fedora/Windows.

## Autoría y recursos gráficos

Proyecto desarrollado por **HealHost (Healiz)**.

La licencia del código y las condiciones de distribución de los recursos gráficos están pendientes de definición. No debe interpretarse la disponibilidad del repositorio como una autorización general para redistribuir recursos de terceros.
