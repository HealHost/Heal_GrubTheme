import sys
import socket

from pathlib import Path
from unittest.mock import patch


PROJECT_ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import install 
import uninstall


original_archive_backup = uninstall.archive_backup


def simulate_failure(current_backup):
    original_archive_backup(current_backup)

    raise RuntimeError("Simulated uninstallation failure.")


def get_menu_auto_hide():
    environment = install.run_command(
        "grub2-editenv", "-", "list", capture=True
    ).stdout

    return next(
        (
            line
            for line in environment.splitlines()
            if line.startswith("menu_auto_hide=")
        ),
        None
    )


def get_directory_contents(directory):
    return {
        str(path.relative_to(directory)): path.read_bytes()
        for path in directory.rglob("*")
        if path.is_file()
    }


def main():
    print("[TEST] Uninstallation rollback")

    # Only run on our test virtual machine
    if socket.gethostname() != "fedora-test":
        raise RuntimeError("This test must run on the test VM.")

    uninstall.validate_environment()
    uninstall.validate_backup()
    uninstall.validate_configuration()

    # Save current state
    original_default = install.GRUB_DEFAULT.read_bytes()
    original_config = install.GRUB_CONFIG.read_bytes()
    original_auto_hide = get_menu_auto_hide()

    original_theme = get_directory_contents(
        install.THEME_DESTINATION
    )

    original_backup = get_directory_contents(
        install.BACKUP_DIR
    )

    # Simulate uninstallation failure
    with patch.object(
        uninstall,
        "archive_backup",
        side_effect=simulate_failure
    ):
        result = uninstall.main()

    # Validate rollback
    checks = {
        "Expected exit code":
            result == 1,

        "GRUB defaults restored":
            install.GRUB_DEFAULT.read_bytes() == original_default,

        "GRUB configuration restored":
            install.GRUB_CONFIG.read_bytes() == original_config,

        "Menu auto hide restored":
            get_menu_auto_hide() == original_auto_hide,

        "Theme directory restored":
            install.THEME_DESTINATION.is_dir(),

        "Theme files restored":
            get_directory_contents(
                install.THEME_DESTINATION
            ) == original_theme,

        "Original backup restored":
            install.BACKUP_DIR.is_dir()
            and get_directory_contents(
                install.BACKUP_DIR
            ) == original_backup
    }

    for name, passed in checks.items():
        status = "PASS" if passed else "FAIL"

        print(f"[{status}] {name}")

    install.run_command(
        "grub2-script-check",
        str(install.GRUB_CONFIG)
    )

    if not all(checks.values()):
        print("[FAIL] Rollback test failed.")
        print("[WARNING] Do not reboot.")
        return 1

    print("[SUCCESS] Rollback test passed.")

    return 0


if __name__ == "__main__":
    sys.exit(main())