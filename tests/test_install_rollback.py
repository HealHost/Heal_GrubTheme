import sys
import socket

from pathlib import Path
from unittest.mock import patch


PROJECT_ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import install


def simulate_failure():
    install_original_regenerate()

    raise RuntimeError("Simulated installation failure.")


install_original_regenerate = install.regenerate_grub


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


def main():
    print("[TEST] Installation rollback")

    # Only run on our test virtual machine
    if socket.gethostname() != "fedora-test":
        raise RuntimeError("This test must run on the test VM.")

    install.validate_environment()
    install.validate_theme()

    # Save original state
    original_default = install.GRUB_DEFAULT.read_bytes()
    original_config = install.GRUB_CONFIG.read_bytes()
    original_auto_hide = get_menu_auto_hide()

    previous_archives = set(
        install.BACKUP_DIR.parent.glob("failed-install-*")
    )

    # Simulate installation failure
    with patch.object(
        install,
        "regenerate_grub",
        side_effect=simulate_failure
    ):
        result = install.main()

    new_archives = set(
        install.BACKUP_DIR.parent.glob("failed-install-*")
    ) - previous_archives

    # Validate rollback
    checks = {
        "Expected exit code": result == 1,

        "GRUB defaults restored":
            install.GRUB_DEFAULT.read_bytes() == original_default,

        "GRUB configuration restored":
            install.GRUB_CONFIG.read_bytes() == original_config,

        "Menu auto hide restored":
            get_menu_auto_hide() == original_auto_hide,

        "Theme directory removed":
            not install.THEME_DESTINATION.exists(),

        "Backup preserved":
            any(
                all(
                    (archive / "backup" / filename).is_file()
                    for filename in ("grub", "grub.cfg", "grubenv")
                )
                for archive in new_archives
            ),

        "Reinstallation available":
            not install.BACKUP_DIR.exists()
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