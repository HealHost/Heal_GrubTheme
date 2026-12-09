import os
import platform
import re
import shutil
import subprocess
import fcntl
import stat
import tempfile

from pathlib import Path
from contextlib import contextmanager


# Operation lock
LOCK_FILE = Path("/run/lock/heal-grub-theme.lock")

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
THEME_SOURCE = PROJECT_ROOT / "theme"

# System paths
THEME_DESTINATION = Path("/boot/grub2/themes/Heal_GrubTheme")
GRUB_DEFAULT = Path("/etc/default/grub")
GRUB_CONFIG = Path("/boot/grub2/grub.cfg")
GRUB_ENV = Path("/boot/grub2/grubenv")

# Backup path
BACKUP_DIR = Path("/var/lib/heal-grub-theme/backup")

# Theme configuration
GRUB_SETTINGS = {
    "GRUB_TIMEOUT": "10",
    "GRUB_TIMEOUT_STYLE": "menu",
    "GRUB_TERMINAL_OUTPUT": '"gfxterm"',
    "GRUB_GFXMODE": "auto",
    "GRUB_THEME": f'"{THEME_DESTINATION}/theme.txt"',
}


def run_command(*args, capture=False):
    return subprocess.run(
        args,
        check=True,
        text=True,
        capture_output=capture
    )


def validate_system():
    if os.geteuid() != 0:
        raise PermissionError("Run this script using sudo.")

    if platform.freedesktop_os_release().get("ID") != "fedora":
        raise RuntimeError("Only Fedora is currently supported.")

    if not Path("/sys/firmware/efi").is_dir():
        raise RuntimeError("UEFI boot is required.")

    commands = [
        "grub2-mkconfig",
        "grub2-script-check",
        "grub2-editenv"
    ]

    for command in commands:
        if shutil.which(command) is None:
            raise RuntimeError(f"Missing command: {command}")

    for path in (GRUB_DEFAULT, GRUB_CONFIG, GRUB_ENV):
        if not path.is_file():
            raise FileNotFoundError(path)


def build_grub_configuration(original):
    lines = []

    for line in original.splitlines():
        match = re.match(
            r"^\s*(?:export\s+)?(GRUB_\w+)\s*=",
            line
        )

        if match and match.group(1) in GRUB_SETTINGS:
            continue

        lines.append(line)

    lines.append("")
    lines.append("# Heal_GrubTheme")

    for key, value in GRUB_SETTINGS.items():
        lines.append(f"{key}={value}")

    return "\n".join(lines) + "\n"


def get_menu_auto_hide(environment_path="-"):
    environment = run_command(
        "grub2-editenv",
        str(environment_path),
        "list",
        capture=True
    ).stdout

    return next(
        (
            line
            for line in environment.splitlines()
            if line.startswith("menu_auto_hide=")
        ),
        None
    )


def restore_menu_auto_hide(backup):
    menu_auto_hide = get_menu_auto_hide(
        backup / "grubenv"
    )

    if menu_auto_hide is None:
        run_command(
            "grub2-editenv", "-", "unset", "menu_auto_hide"
        )
    else:
        run_command(
            "grub2-editenv", "-", "set", menu_auto_hide
        )

@contextmanager
def operation_lock():
    if os.geteuid() != 0:
        raise PermissionError("Run this script using sudo.")

    descriptor = os.open(
        LOCK_FILE,
        os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW,
        0o600
    )

    try:
        try:
            fcntl.flock(
                descriptor,
                fcntl.LOCK_EX | fcntl.LOCK_NB
            )

        except BlockingIOError:
            raise RuntimeError(
                "Another Heal_GrubTheme operation is running."
            ) from None

        yield

    finally:
        os.close(descriptor)

def atomic_write(path, content):
    path = Path(path)

    if path.is_symlink() or not path.is_file():
        raise RuntimeError(f"Invalid destination: {path}")

    metadata = path.stat()
    temporary = None

    try:
        with tempfile.NamedTemporaryFile(
            dir=path.parent,
            prefix=f".{path.name}-",
            delete=False
        ) as file:
            temporary = Path(file.name)

            file.write(content)
            file.flush()

            # Preserve ownership and permissions
            os.fchown(
                file.fileno(),
                metadata.st_uid,
                metadata.st_gid
            )

            os.fchmod(
                file.fileno(),
                stat.S_IMODE(metadata.st_mode)
            )

            # Preserve extended attributes, including SELinux
            for attribute in os.listxattr(path):
                value = os.getxattr(path, attribute)

                if (
                    attribute not in os.listxattr(temporary)
                    or os.getxattr(temporary, attribute) != value
                ):
                    os.setxattr(temporary, attribute, value)

            os.fsync(file.fileno())

        # Atomically replace the original file
        os.replace(temporary, path)

        # Synchronize the parent directory
        descriptor = os.open(
            path.parent,
            os.O_RDONLY | os.O_DIRECTORY
        )

        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def atomic_copy(source, destination):
    atomic_write(
        destination,
        source.read_bytes()
    )