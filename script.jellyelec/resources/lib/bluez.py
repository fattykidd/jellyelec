"""The box's Bluetooth, through BlueZ's command-line tool, bluetoothctl.

Most of it is one command at a time (bluetoothctl power on, bluetoothctl info <address>).
Pairing is different: a keyboard may show a code to type, or ask to confirm one, and only an
interactive bluetoothctl with a pairing agent can answer. pair() runs one, reads what it says,
and answers for it, showing any code to type through the show_code callback.
"""

import os
import queue
import re
import subprocess
import threading
import time

from resources.lib.kodi import log

BLUETOOTHCTL = "bluetoothctl"
COMMAND_SECONDS = 15
SCAN_SECONDS = 8
PAIR_SECONDS = 45
CONNECT_SECONDS = 20
# "Device AA:BB:CC:DD:EE:FF Name"
DEVICE_LINE = re.compile(r"^Device (?P<address>(?:[0-9A-F]{2}:){5}[0-9A-F]{2}) (?P<name>.*)$")
# Unnamed devices are listed under their address, with dashes.
UNNAMED = re.compile(r"^(?:[0-9A-F]{2}-){5}[0-9A-F]{2}$")
# Colours and prompt markers bluetoothctl writes for a terminal.
TERMINAL_CODES = re.compile(r"\x1b\[[0-9;]*[A-Za-z]|[\x01\x02\r]")

KINDS = {
    "input-keyboard": "Keyboard",
    "input-mouse": "Mouse",
    "input-gaming": "Game controller",
    "input-tablet": "Tablet",
    "audio-headset": "Headphones",
    "audio-headphones": "Headphones",
    "audio-card": "Speaker",
    "phone": "Phone",
    "computer": "Computer",
}


class BluetoothError(Exception):
    """bluetoothctl failed, or pairing didn't work. The message says why, for the screen."""


class Device:
    """address, name, kind ("Keyboard", or "" if unknown), and whether it's paired and
    connected."""

    def __init__(self, address, name):
        self.address = address
        self.name = name
        self.kind = ""
        self.paired = False
        self.connected = False
        self.signal = None  # RSSI in dBm, when it was seen in a recent scan


def powered():
    """None if the box has no Bluetooth (or it isn't running), otherwise whether it's on."""
    try:
        output = _run("show")
    except BluetoothError:
        return None
    if "Controller" not in output:
        return None
    return re.search(r"^\s*Powered: yes$", output, re.MULTILINE) is not None


def set_power(on):
    _run("power", "on" if on else "off")
    log(f"Bluetooth radio turned {'on' if on else 'off'}.")


def devices():
    """Every device bluetoothctl knows: paired ones, and any found by a recent scan."""
    found = []
    for line in _run("devices").splitlines():
        match = DEVICE_LINE.match(line.strip())
        if match:
            found.append(info(Device(match.group("address"), match.group("name").strip())))
    return found


def info(device):
    """Fill in a device's details, and return it."""
    try:
        output = _run("info", device.address)
    except BluetoothError:
        return device
    fields = {}
    for line in output.splitlines():
        key, _, value = line.strip().partition(": ")
        if value and key not in fields:
            fields[key] = value.strip()
    device.name = fields.get("Alias") or fields.get("Name") or device.name
    device.kind = KINDS.get(fields.get("Icon", ""), "")
    device.paired = fields.get("Paired") == "yes"
    device.connected = fields.get("Connected") == "yes"
    rssi = re.match(r"-?\d+", fields.get("RSSI", "").split(" ")[-1].strip("()"))
    device.signal = int(rssi.group(0)) if rssi else None
    return device


def paired_devices():
    return sorted((device for device in devices() if device.paired),
                  key=lambda device: (not device.connected, device.name.casefold()))


def nearby_devices():
    """Devices found by scanning that aren't paired, nearest first. Devices with no name
    (usually not something to pair) are left out."""
    found = [device for device in devices()
             if not device.paired and not UNNAMED.match(device.name) and device.name != device.address]
    return sorted(found, key=lambda device: -(device.signal if device.signal is not None else -200))


def scan(seconds=SCAN_SECONDS):
    """Look for devices for a few seconds. The results are in nearby_devices()."""
    _run("--timeout", str(seconds), "scan", "on", timeout=seconds + COMMAND_SECONDS)


def connect(device):
    _run("connect", device.address, timeout=CONNECT_SECONDS + 5)
    log(f"Connected to {device.name}.")


def disconnect(device):
    _run("disconnect", device.address)
    log(f"Disconnected from {device.name}.")


def forget(device):
    _run("remove", device.address)
    log(f"Forgot {device.name}.")


def signal_words(signal):
    if signal is None:
        return ""
    if signal >= -60:
        return "Strong"
    if signal >= -75:
        return "Good"
    return "Weak"


# Pairing ----------------------------------------------------------------------------------

def pair(device, show_code, cancelled):
    """Pair with a device, trust it (so it reconnects on its own) and connect to it.

    show_code(text): called with what to show while pairing, such as a code to type on the
        keyboard.
    cancelled(): whether to give up.
    Raises BluetoothError if pairing fails.
    """
    try:
        process = subprocess.Popen([BLUETOOTHCTL], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT)
    except OSError as error:
        raise BluetoothError(f"Bluetooth couldn't be started ({error}).") from error
    session = _Session(process)
    try:
        session.send("agent KeyboardDisplay", "default-agent", f"pair {device.address}")
        outcome = session.wait_for(
            {"Pairing successful": "paired", "Failed to pair": "failed",
             "not available": "failed", "AlreadyExists": "paired"},
            PAIR_SECONDS, show_code, cancelled)
        if outcome == "cancelled":
            session.send(f"cancel-pairing {device.address}")
            raise BluetoothError("Pairing was cancelled.")
        if outcome != "paired":
            raise BluetoothError(f"{device.name} didn't pair. Make sure it's in pairing mode and "
                                 "close to the box, then try again.")
        log(f"Paired with {device.name}.")
        session.send(f"trust {device.address}", f"connect {device.address}")
        outcome = session.wait_for(
            {"Connection successful": "connected", "Failed to connect": "failed"},
            CONNECT_SECONDS, show_code, cancelled)
        if outcome != "connected":
            log(f"{device.name} paired but didn't connect ({outcome}).")
    finally:
        session.close()


class _Session:
    """An interactive bluetoothctl: what it writes is read on a thread, so prompts without a
    line end (such as "Confirm passkey 123456 (yes/no):") are seen too."""

    def __init__(self, process):
        self._process = process
        self._output = queue.Queue()
        self._seen = ""
        threading.Thread(target=self._read, name="JellyELEC bluetoothctl", daemon=True).start()

    def _read(self):
        descriptor = self._process.stdout.fileno()
        while True:
            try:
                chunk = os.read(descriptor, 1024)
            except OSError:
                break
            if not chunk:
                break
            self._output.put(TERMINAL_CODES.sub("", chunk.decode("utf-8", "replace")))

    def send(self, *commands):
        try:
            for command in commands:
                self._process.stdin.write(f"{command}\n".encode("utf-8"))
            self._process.stdin.flush()
        except OSError as error:
            raise BluetoothError(f"Bluetooth stopped answering ({error}).") from error

    def wait_for(self, outcomes, seconds, show_code, cancelled):
        """Answer the pairing agent until one of outcomes' texts appears: its value, or
        "timeout" or "cancelled"."""
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if cancelled():
                return "cancelled"
            try:
                self._seen += self._output.get(timeout=0.25)
            except queue.Empty:
                continue
            for text, outcome in outcomes.items():
                if text in self._seen:
                    self._seen = self._seen[self._seen.index(text) + len(text):]
                    return outcome
            self._answer_agent(show_code)
        return "timeout"

    def _answer_agent(self, show_code):
        """Answer what the agent asks, once each, keeping only what's after the question."""
        questions = (
            (r"Passkey: (\d{6})", lambda code: show_code(f"Type {code} on the keyboard, then press Enter.")),
            (r"Confirm passkey (\d+)[^:]*:", lambda code: self.send("yes")),
            (r"Enter PIN code:", lambda _code: self.send("0000")),
            (r"(?:Authorize service|Request authorization)[^:]*:", lambda _code: self.send("yes")),
        )
        for pattern, answer in questions:
            match = re.search(pattern, self._seen)
            if match:
                answer(match.group(1) if match.groups() else "")
                self._seen = self._seen[match.end():]

    def close(self):
        try:
            self.send("quit")
            self._process.wait(timeout=3)
        except (BluetoothError, subprocess.TimeoutExpired):
            self._process.kill()


# bluetoothctl -----------------------------------------------------------------------------

def _run(*arguments, timeout=COMMAND_SECONDS):
    try:
        result = subprocess.run([BLUETOOTHCTL, *arguments], check=False, capture_output=True,
                                text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise BluetoothError(str(error)) from error
    output = TERMINAL_CODES.sub("", result.stdout or "")
    if result.returncode != 0 or "No default controller available" in output:
        raise BluetoothError(output.strip() or (result.stderr or "").strip() or "bluetoothctl failed")
    return output
