import shutil
import sys
import tempfile

from pathlib import Path

from common import (
    PROJECT_ROOT,
    THEME_SOURCE,
    THEME_DESTINATION,
    GRUB_DEFAULT,
    GRUB_CONFIG,
    GRUB_ENV,
    GRUB_SETTINGS,
    BACKUP_DIR,
    run_command,
    validate_system,
    build_grub_configuration,
    restore_menu_auto_hide,
    build_grub_configuration,
    restore_menu_auto_hide,
    operation_lock,
    operation_lock,
    atomic_write,
    atomic_copy
)


def validate_environment():
    print("[INFO] Validating environment...")

    validate_system()

    if THEME_DESTINATION.exists():
        raise RuntimeError("The theme is already installed.")

    if BACKUP_DIR.exists():
        raise RuntimeError("An existing backup was found.")

    print("[OK] Environment validated.")


def validate_theme():
    print("[INFO] Validating theme files...")

    required_files = [
        "theme.txt",
        "background.jpg",
        "menu_box.png",
        "NotoSansMono18.pf2",
        "icons/fedora.png",
        "icons/windows.png",
        "icons/generic.png",
        "selection/normal_w.png",
        "selection/selected_w.png"
    ]

    for filename in required_files:
        path = THEME_SOURCE / filename

        if not path.is_file():
            raise FileNotFoundError(path)

    print("[OK] Theme files validated.")


def create_backup():
    print("[INFO] Creating backup...")

    BACKUP_DIR.mkdir(
        mode=0o700,
        parents=True,
        exist_ok=False
    )

    for path in (GRUB_DEFAULT, GRUB_CONFIG, GRUB_ENV):
        shutil.copy2(path, BACKUP_DIR / path.name)

    print("[OK] Backup created.")
    print(f"[INFO] Location: {BACKUP_DIR}")


def install_theme():
    print("[INFO] Copying theme files...")

    THEME_DESTINATION.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    shutil.copytree(THEME_SOURCE, THEME_DESTINATION)

    print("[OK] Theme files copied.")


def configure_grub():
    print("[INFO] Configuring GRUB...")

    original = GRUB_DEFAULT.read_text()

    configuration = build_grub_configuration(original)

    atomic_write(
        GRUB_DEFAULT,
        configuration.encode("utf-8")
    )

    run_command(
        "grub2-editenv", "-", "unset", "menu_auto_hide"
    )

    print("[OK] GRUB configured.")

def regenerate_grub():
    print("[INFO] Regenerating GRUB configuration...")

    run_command(
        "grub2-mkconfig", "-o", str(GRUB_CONFIG)
    )

    run_command(
        "grub2-script-check", str(GRUB_CONFIG)
    )

    if str(THEME_DESTINATION.name) not in GRUB_CONFIG.read_text():
        raise RuntimeError("Theme reference was not generated.")

    print("[OK] GRUB configuration validated.")


def restore_backup():
    print("[INFO] Restoring original configuration...")

    atomic_copy(
        BACKUP_DIR / "grub",
        GRUB_DEFAULT
    )

    atomic_copy(
        BACKUP_DIR / "grub.cfg",
        GRUB_CONFIG
    )

    restore_menu_auto_hide(BACKUP_DIR)

    run_command(
        "grub2-script-check", str(GRUB_CONFIG)
    )

    if THEME_DESTINATION.exists():
        shutil.rmtree(THEME_DESTINATION)

    print("[OK] Original configuration restored.")


def archive_failed_backup():
    print("[INFO] Archiving backup after rollback...")

    archive = Path(
        tempfile.mkdtemp(
            prefix="failed-install-",
            dir=BACKUP_DIR.parent
        )
    )

    BACKUP_DIR.rename(archive / "backup")

    print(f"[OK] Backup archived at: {archive}")


def execute():
    print("==============================")
    print("     Heal_GrubTheme v0.1.0")
    print("==============================")

    backup_created = False

    try:
        validate_environment()
        validate_theme()
        create_backup()

        backup_created = True

        install_theme()
        configure_grub()
        regenerate_grub()

    except (Exception, KeyboardInterrupt) as error:
        print(f"[ERROR] {error}")

        if backup_created:
            try:
                restore_backup()

            except Exception as restore_error:
                print(f"[CRITICAL] {restore_error}")
                print("[WARNING] Do not reboot the system.")
                return 2

            try:
                archive_failed_backup()

            except Exception as archive_error:
                print(f"[WARNING] {archive_error}")
                print("[WARNING] Backup requires manual review.")

        print("[ERROR] Installation cancelled.")
        return 1

    print("[SUCCESS] Heal_GrubTheme installed.")
    print("[INFO] You can now reboot your system.")

    return 0


def main():
    try:
        with operation_lock():
            return execute()

    except (OSError, RuntimeError) as error:
        print(f"[ERROR] {error}")
        return 1


if __name__ == "__main__":
    sys.exit(main())