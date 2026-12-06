"""Turning CoreELEC's system services on and off: SSH, Samba (file sharing) and Bluetooth.

This works the same way as CoreELEC's own settings add-on (oe.set_service in
service.coreelec.settings). A service runs while /storage/.cache/services/<name>.conf
exists; its options are written there as KEY="value" lines. Turning it off renames that
file to <name>.disabled, so the options are kept for next time. Either way, the service's
units are then restarted, and they start or stay stopped according to those files.

Samba and Bluetooth are on in a new box, SSH is off.
"""

import os
import shutil
import subprocess
import threading
import time
import warnings

from resources.lib.kodi import log

SERVICES_DIR = "/storage/.cache/services"

# Where the root password is kept, and the image's original copy of that file.
SHADOW_FILE = "/storage/.cache/shadow"
DEFAULT_SHADOW_FILE = "/usr/cache/shadow"
PASSWD_TIMEOUT_SECONDS = 10

SSH = "sshd"
SAMBA = "samba"
BLUETOOTH = "bluez"

# Each service's systemd units, and whether it's on in a new box.
UNITS = {
    SSH: ("sshd.service",),
    SAMBA: ("nmbd.service", "smbd.service"),
    BLUETOOTH: ("bluetooth.service",),
}
ON_BY_DEFAULT = {SSH: False, SAMBA: True, BLUETOOTH: True}

# The options CoreELEC's settings add-on writes when it turns each service on (its defaults).
DEFAULT_OPTIONS = {
    SSH: {"SSH_ARGS": "", "SSHD_DISABLE_PW_AUTH": "false"},
    SAMBA: {
        "SAMBA_WORKGROUP": "WORKGROUP",
        "SAMBA_SECURE": "false",
        "SAMBA_USERNAME": "coreelec",
        "SAMBA_PASSWORD": "coreelec",
        "SAMBA_MINPROTOCOL": "SMB2",
        "SAMBA_MAXPROTOCOL": "SMB3",
        "SAMBA_AUTOSHARE": "true",
    },
    BLUETOOTH: {},
}


def is_enabled(service):
    if os.path.exists(_path(service, "conf")):
        return True
    return ON_BY_DEFAULT[service] and not os.path.exists(_path(service, "disabled"))


def set_enabled(service, enabled):
    """Turn a service on or off. Its earlier options are kept, or CoreELEC's defaults used."""
    conf, disabled = _path(service, "conf"), _path(service, "disabled")
    os.makedirs(SERVICES_DIR, exist_ok=True)
    if enabled:
        options = _read_options(conf) or _read_options(disabled) or DEFAULT_OPTIONS[service]
        with open(conf, "w", encoding="utf-8") as file:
            file.writelines(f'{key}="{value}"\n' for key, value in options.items())
        if os.path.exists(disabled):
            os.remove(disabled)
    elif os.path.exists(conf):
        os.replace(conf, disabled)
    else:
        open(disabled, "w", encoding="utf-8").close()

    for unit in UNITS[service]:
        subprocess.run(["systemctl", "restart", unit], check=False, capture_output=True)
    log(f"{service} turned {'on' if enabled else 'off'}.")


def set_root_password(password):
    """Set the root password, used to sign in over SSH. Returns None if it was set, or else
    the reason it wasn't.

    Any password is taken, however simple: it's the owner's box. So rather than run passwd,
    which turns down passwords it thinks are weak, JellyELEC writes root's line in the
    password file itself, with the password hashed (SHA-512) as passwd would. The file is
    /storage/.cache/shadow, which /etc/shadow points to, so the password survives updates; if
    it doesn't exist yet, it starts from the image's copy. passwd is only the fallback for a
    system that can't hash the password otherwise.
    """
    if not os.path.exists(SHADOW_FILE):
        shutil.copy2(DEFAULT_SHADOW_FILE, SHADOW_FILE)

    hashed = _sha512_hash(password)
    if hashed is None:
        return _set_root_password_with_passwd(password)
    try:
        with open(SHADOW_FILE, encoding="utf-8") as file:
            lines = file.read().splitlines()
        for number, line in enumerate(lines):
            fields = line.split(":")
            if fields[0] == "root" and len(fields) > 2:
                fields[1] = hashed
                fields[2] = str(int(time.time() // 86400))  # last changed, in days since 1970
                lines[number] = ":".join(fields)
                break
        else:
            return "the password file has no root user"
        temporary = SHADOW_FILE + ".new"
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            file.write("\n".join(lines) + "\n")
        os.replace(temporary, SHADOW_FILE)
    except OSError as error:
        log(f"Couldn't write the root password: {error}")
        return f"the password file couldn't be written ({error.strerror or error})"
    log("Root password changed.")
    return None


def _sha512_hash(password):
    """The password hashed as in the password file ("$6$salt$hash"), or None if neither
    Python nor openssl can do it here."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            import crypt  # deprecated in Python 3.11, but CoreELEC's Python has it
        hashed = crypt.crypt(password, crypt.mksalt(crypt.METHOD_SHA512))
        if hashed and hashed.startswith("$6$"):
            return hashed
    except (ImportError, OSError, ValueError):
        pass
    try:
        result = subprocess.run(["openssl", "passwd", "-6", "-stdin"], input=password, text=True,
                                capture_output=True, timeout=PASSWD_TIMEOUT_SECONDS, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    hashed = result.stdout.strip()
    return hashed if result.returncode == 0 and hashed.startswith("$6$") else None


def _set_root_password_with_passwd(password):
    """The fallback: passwd, with each of its prompts answered in turn (as CoreELEC's settings
    add-on does). passwd can refuse a password it thinks is weak, and says why."""
    process = subprocess.Popen(
        ["passwd"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=0,
    )
    # Never wait on passwd forever, whatever it does.
    watchdog = threading.Timer(PASSWD_TIMEOUT_SECONDS, process.kill)
    watchdog.start()
    try:
        output = [process.stdout.readline()]
        for _ in range(2):  # the new password, then the same again to confirm
            try:
                process.stdin.write(f"{password}\n")
            except BrokenPipeError:
                break  # passwd refused the first one and has already finished
            output.append(process.stdout.readline())
        try:
            process.stdin.close()
        except BrokenPipeError:
            pass
        output.append(process.stdout.read())
        process.wait()
    finally:
        watchdog.cancel()

    lines = [line.strip() for line in "".join(output).splitlines() if line.strip()]
    changed = process.returncode == 0
    log(f"Root password {'changed' if changed else 'not changed'}. passwd said: {' | '.join(lines)}")
    if changed:
        return None
    # passwd's reason, as in "Bad password: similar to hostname".
    reason = next((line.split(":", 1)[1].strip() for line in lines if line.startswith("Bad password:")), "")
    return reason or "passwd didn't accept it"


# Helpers ----------------------------------------------------------------------------

def _path(service, kind):
    return os.path.join(SERVICES_DIR, f"{service}.{kind}")


def _read_options(path):
    """The KEY="value" options in a service file, or {} if there's no such file."""
    try:
        with open(path, encoding="utf-8") as file:
            lines = [line.strip() for line in file if "=" in line]
    except OSError:
        return {}
    return {key: value.strip('"') for key, value in (line.split("=", 1) for line in lines)}
