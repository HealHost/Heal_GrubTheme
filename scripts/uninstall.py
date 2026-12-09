import shutil
import sys
import tempfile

from pathlib import Path

from common import (
    THEME_DESTINATION,
    GRUB_DEFAULT,
    GRUB_CONFIG,
    GRUB_ENV,
    BACKUP_DIR,
    run_command,
    validate_system,
    build_grub_configuration,
    restore_menu_auto_hide,
    build_grub_configuration,
    restore_menu_auto_hide,
    operation_lock,
    operation_lock,
    atomic_copy
)


def validate_environment():
    print("[INFO] Validating environment...")

    validate_system()

    if not THEME_DESTINATION.is_dir():
        raise RuntimeError("Heal_GrubTheme is not installed.")

    print("[OK] Environment validated.")


def validate_backup():
    print("[INFO] Validating original backup...")

    for filename in ("grub", "grub.cfg", "grubenv"):
        path = BACKUP_DIR / filename

        if not path.is_file():
            raise FileNotFoundError(path)

        if path.stat().st_size == 0:
            raise RuntimeError(f"Empty backup file: {path}")

    run_command(
        "grub2-script-check",
        str(BACKUP_DIR / "grub.cfg")
    )

    run_command(
        "grub2-editenv",
        str(BACKUP_DIR / "grubenv"),
        "list",
        capture=True
    )

    print("[OK] Original backup validated.")


def validate_configuration():
    print("[INFO] Checking configuration changes...")

    original = (BACKUP_DIR / "grub").read_text()

    expected = build_grub_configuration(original)

    if GRUB_DEFAULT.read_text() != expected:
        raise RuntimeError(
            "GRUB configuration was modified after installation. "
            "Manual review is required."
        )

    print("[OK] Configuration changes validated.")

def create_current_backup():
    print("[INFO] Backing up current configuration...")

    backup = Path(
        tempfile.mkdtemp(
            prefix="uninstall-",
            dir=BACKUP_DIR.parent
        )
    )

    for path in (GRUB_DEFAULT, GRUB_CONFIG, GRUB_ENV):
        shutil.copy2(path, backup / path.name)

    shutil.copytree(
        THEME_DESTINATION,
        backup / "theme"
    )

    print("[OK] Current configuration backed up.")
    print(f"[INFO] Location: {backup}")

    return backup


def restore_original_configuration():
    print("[INFO] Restoring original configuration...")

    atomic_copy(
        BACKUP_DIR / "grub",
        GRUB_DEFAULT
    )

    restore_menu_auto_hide(BACKUP_DIR)

    print("[OK] Original configuration restored.")


def regenerate_grub():
    print("[INFO] Regenerating GRUB configuration...")

    run_command(
        "grub2-mkconfig", "-o", str(GRUB_CONFIG)
    )

    run_command(
        "grub2-script-check", str(GRUB_CONFIG)
    )

    if THEME_DESTINATION.name in GRUB_CONFIG.read_text():
        raise RuntimeError("Theme reference still exists.")

    if GRUB_DEFAULT.read_bytes() != (
        BACKUP_DIR / "grub"
    ).read_bytes():
        raise RuntimeError("Original configuration was not restored.")

    print("[OK] GRUB configuration validated.")


def remove_theme():
    print("[INFO] Removing theme files...")

    shutil.rmtree(THEME_DESTINATION)

    print("[OK] Theme files removed.")


def archive_backup(current_backup):
    print("[INFO] Archiving original backup...")

    destination = current_backup / "original-backup"

    BACKUP_DIR.rename(destination)

    print("[OK] Original backup archived.")


def rollback(current_backup):
    print("[INFO] Recovering previous configuration...")

    shutil.copytree(
        current_backup / "theme",
        THEME_DESTINATION,
        dirs_exist_ok=True
    )

    atomic_copy(
        current_backup / "grub",
        GRUB_DEFAULT
    )

    atomic_copy(
        current_backup / "grub.cfg",
        GRUB_CONFIG
    )

    restore_menu_auto_hide(current_backup)

    archived_backup = current_backup / "original-backup"

    if archived_backup.exists() and not BACKUP_DIR.exists():
        archived_backup.rename(BACKUP_DIR)

    run_command(
        "grub2-script-check",
        str(GRUB_CONFIG)
    )

    print("[OK] Previous configuration recovered.")


def execute():
    print("==============================")
    print("   Heal_GrubTheme Uninstaller")
    print("==============================")

    current_backup = None

    try:
        validate_environment()
        validate_backup()
        validate_configuration()

        current_backup = create_current_backup()

        restore_original_configuration()
        regenerate_grub()
        remove_theme()
        archive_backup(current_backup)

    except (Exception, KeyboardInterrupt) as error:
        print(f"[ERROR] {error}")

        if current_backup is not None:
            try:
                rollback(current_backup)

            except Exception as restore_error:
                print(f"[CRITICAL] {restore_error}")
                print("[WARNING] Do not reboot the system.")

                return 2

        print("[ERROR] Uninstallation cancelled.")

        return 1

    print("[SUCCESS] Heal_GrubTheme uninstalled.")
    print("[INFO] Original GRUB configuration restored.")
    print(f"[INFO] Backups preserved at: {current_backup}")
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