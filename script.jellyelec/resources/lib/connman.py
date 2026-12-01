"""The box's network connections, through connman (CoreELEC's network manager), using its
command-line tool, connmanctl.

connman calls each connection a service: one for the cable, one for each Wi-Fi network. A
service's address is either automatic (DHCP: the router chooses) or manual (fixed).

Wi-Fi passwords: connmanctl only takes a password at an interactive prompt, so JellyELEC gives
connman a network's name and password in a small settings file instead (a provisioning file,
jellyelec_<network>.config in connman's folder), which connman reads as soon as it's written.
A network joined that way takes its address settings from the same file, so for those,
set_address rewrites the file rather than using connmanctl.
"""

import glob
import ipaddress
import os
import re
import subprocess

from resources.lib.kodi import log

CONNMANCTL = "connmanctl"
COMMAND_SECONDS = 15
# "*AO Wired                ethernet_001122334455_cable": flags, name, service ID.
SERVICE_LINE = re.compile(r"^(?P<flags>[*A-Za-z ]{3})\s?(?P<name>.*?)\s+(?P<id>\S+_\S+)$")
# "  IPv4 = [ Method=dhcp, Address=192.168.1.50, ... ]"
PROPERTY_LINE = re.compile(r"^\s+(?P<key>[\w.]+) = (?P<value>.*)$")
CONNECTED_STATES = ("ready", "online")
CONFIG_DIR = "/storage/.cache/connman"
CONFIG_FILE = "jellyelec_{}.config"
# A network's security, as connman lists it: "psk" (WPA/WPA2) and "sae" (WPA3) take a password
# from a provisioning file, "none" is open, and "wps" only says the router also offers WPS (the
# button on the router), which doesn't stop joining with a password. "wep" and "ieee8021x"
# (enterprise) need CoreELEC's settings.
PASSWORD_SECURITY = ("psk", "sae")
OPEN_SECURITY = "none"


class ConnmanError(Exception):
    """connmanctl failed. The message is connmanctl's own."""


class Address:
    """An IPv4 address setup: method ("dhcp", "manual", "off"), address, netmask, gateway and
    nameservers (a list)."""

    def __init__(self, method="dhcp", address="", netmask="", gateway="", nameservers=()):
        self.method = method
        self.address = address
        self.netmask = netmask
        self.gateway = gateway
        self.nameservers = list(nameservers)

    @property
    def manual(self):
        return self.method == "manual"


class Service:
    """A connection: id, name, type ("ethernet", "wifi"), state, and its address as it is now
    (current, an Address) and as it's set (configured, an Address)."""

    def __init__(self, service_id, name):
        self.id = service_id
        self.name = name
        self.type = service_id.split("_", 1)[0]
        self.saved = False
        self.state = ""
        self.interface = ""
        self.strength = 0
        self.security = []
        self.current = Address()
        self.configured = Address()

    @property
    def connected(self):
        return self.state in CONNECTED_STATES

    @property
    def failed(self):
        return self.state == "failure"

    @property
    def ssid_hex(self):
        """A Wi-Fi network's name, in hex, as in its service ID (wifi_<mac>_<name>_managed_psk)."""
        parts = self.id.split("_")
        return parts[2] if self.type == "wifi" and len(parts) > 2 else ""

    @property
    def open(self):
        """No password needed."""
        return not any(kind in PASSWORD_SECURITY for kind in self.security) and (
            not self.security or OPEN_SECURITY in self.security)

    @property
    def joinable(self):
        """Whether JellyELEC can join it: open, or with a password."""
        return self.open or any(kind in PASSWORD_SECURITY for kind in self.security)


def services():
    """Every connection connman knows about, in its order (connected first)."""
    found = []
    for line in _run("services").splitlines():
        match = SERVICE_LINE.match(line)
        if match:
            service = Service(match.group("id"), match.group("name").strip())
            service.saved = match.group("flags").startswith("*")
            found.append(service)
    return found


def wired_service():
    """The cable's connection, with its details, or None if connman has none (no cable port,
    or connman isn't running)."""
    try:
        wired = next((service for service in services() if service.type == "ethernet"), None)
    except ConnmanError as error:
        log(f"Couldn't list connections: {error}")
        return None
    return details(wired) if wired else None


def details(service):
    """Fill in a service's state and addresses, and return it."""
    properties = {}
    for line in _run("services", service.id).splitlines():
        match = PROPERTY_LINE.match(line)
        if match:
            properties[match.group("key")] = match.group("value").strip()
    service.state = properties.get("State", "")
    try:
        service.strength = int(properties.get("Strength", "0"))
    except ValueError:
        service.strength = 0
    service.security = _list(properties.get("Security", ""))
    service.interface = _fields(properties.get("Ethernet", "")).get("Interface", "")
    service.current = _address(properties.get("IPv4", ""), properties.get("Nameservers", ""))
    service.configured = _address(properties.get("IPv4.Configuration", ""),
                                  properties.get("Nameservers.Configuration", ""))
    return service


def set_address(service, address):
    """Set a connection's address: automatic (DHCP) or manual."""
    if _config_path(service.ssid_hex) and os.path.isfile(_config_path(service.ssid_hex)):
        settings = _read_config(service.ssid_hex)
        settings["IPv4"] = (f"{address.address}/{address.netmask}/{address.gateway}"
                            if address.manual else "dhcp")
        settings.pop("Nameservers", None)
        if address.manual and address.nameservers:
            settings["Nameservers"] = ",".join(address.nameservers)
        _write_config(service.ssid_hex, settings)
        log(f"{service.name}: address set to {_describe(address)} (in its settings file).")
        return
    if address.manual:
        _run("config", service.id, "--ipv4", "manual", address.address, address.netmask, address.gateway)
    else:
        _run("config", service.id, "--ipv4", "dhcp")
    # No nameservers: use the ones the router gives.
    _run("config", service.id, "--nameservers", *(address.nameservers if address.manual else ()))
    log(f"{service.name}: address set to {_describe(address)}.")


def can_reach(host):
    """Whether host answers a ping within a couple of seconds."""
    try:
        result = subprocess.run(["ping", "-c", "1", "-W", "2", host], check=False,
                                capture_output=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0
 

# Wi-Fi ----------------------------------------------------------------------------------

def wifi_state():
    """None if the box has no Wi-Fi, otherwise whether it's turned on."""
    try:
        output = _run("technologies")
    except ConnmanError:
        return None
    for block in output.split("/net/connman/technology/")[1:]:
        if block.startswith("wifi"):
            return re.search(r"^\s+Powered = True$", block, re.MULTILINE) is not None
    return None


def set_wifi(enabled):
    _run("enable" if enabled else "disable", "wifi")
    log(f"Wi-Fi turned {'on' if enabled else 'off'}.")


def scan_wifi():
    """Look for Wi-Fi networks (takes a few seconds). The results are in wifi_networks()."""
    _run("scan", "wifi")


def wifi_networks():
    """The Wi-Fi networks in range, with details: connected first, then saved ones, then the
    rest by signal strength. Hidden networks (no name) are left out."""
    found = [details(service) for service in services() if service.type == "wifi" and service.name]
    return sorted(found, key=lambda service: (not service.connected, not service.saved, -service.strength))


def connected_wifi():
    """The connected Wi-Fi network, with details, or None."""
    try:
        return next((service for service in wifi_networks() if service.connected), None)
    except ConnmanError:
        return None


def connect(service):
    """Start connecting to a network, without waiting: connmanctl waits for the result, which
    can take longer than the screen should freeze. Watch the network's state for the result."""
    try:
        subprocess.Popen([CONNMANCTL, "connect", service.id], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    except OSError as error:
        raise ConnmanError(str(error)) from error


def disconnect(service):
    _run("disconnect", service.id)
    log(f"Disconnected from {service.name}.")


def join(name, passphrase, hidden=False, ssid_hex=""):
    """Write the provisioning file for a network, so connman joins it. ssid_hex: the name as
    in its service ID, when it's known."""
    ssid_hex = ssid_hex or name.encode("utf-8").hex()
    settings = {"Type": "wifi", "SSID": ssid_hex}
    if passphrase:
        settings["Passphrase"] = passphrase
    if hidden:
        settings["Hidden"] = "true"
    _write_config(ssid_hex, settings)
    log(f"Saved {name} for joining{' (hidden)' if hidden else ''}.")


def forget(service):
    """Remove a network's saved password and settings."""
    _remove_config(service.ssid_hex)
    try:
        _run("config", service.id, "--remove")
    except ConnmanError as error:
        log(f"connman couldn't remove {service.name}: {error}")
    log(f"Forgot {service.name}.")


def forget_hidden(name):
    """Remove a hidden network's provisioning file, after joining it failed."""
    _remove_config(name.encode("utf-8").hex())


def wifi_service_named(name):
    """The Wi-Fi network called name, with details, or None."""
    return next((service for service in wifi_networks() if service.name == name), None)


def signal_words(strength):
    if strength >= 70:
        return "Strong"
    if strength >= 50:
        return "Good"
    if strength >= 30:
        return "Fair"
    return "Weak"


# Provisioning files ---------------------------------------------------------------------

def _config_path(ssid_hex):
    return os.path.join(CONFIG_DIR, CONFIG_FILE.format(ssid_hex)) if ssid_hex else ""


def _write_config(ssid_hex, settings):
    lines = ["[global]", "Name = JellyELEC", "Description = A Wi-Fi network joined in JellyELEC", "",
             f"[service_{ssid_hex}]"]
    lines += [f"{key} = {_escape(value)}" for key, value in settings.items()]
    path = _config_path(ssid_hex)
    temporary = path + ".writing"
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")
    # connman only reads files ending in .config, so it sees the finished file in one step.
    os.replace(temporary, path)


def _read_config(ssid_hex):
    settings = {}
    try:
        with open(_config_path(ssid_hex), encoding="utf-8") as file:
            section = ""
            for line in file:
                line = line.rstrip("\n")
                if line.startswith("["):
                    section = line
                elif section.startswith("[service_") and " = " in line:
                    key, value = line.split(" = ", 1)
                    settings[key] = _unescape(value)
    except OSError:
        pass
    return settings


def _remove_config(ssid_hex):
    for path in glob.glob(_config_path(ssid_hex)):
        os.remove(path)


def _escape(value):
    """A value as connman's settings files (GLib key files) need it."""
    value = value.replace("\\", "\\\\").replace("\n", "\\n").replace("\t", "\\t")
    return "\\s" + value[1:] if value.startswith(" ") else value


def _unescape(value):
    replacements = {"\\s": " ", "\\n": "\n", "\\t": "\t", "\\\\": "\\"}
    return re.sub(r"\\[snt\\]", lambda match: replacements[match.group(0)], value)


# Checking typed addresses ---------------------------------------------------------------

def valid_address(text):
    try:
        ipaddress.IPv4Address(text)
    except ValueError:
        return False
    return True


def valid_netmask(text):
    try:
        ipaddress.IPv4Network(f"0.0.0.0/{text}")
    except ValueError:
        return False
    return valid_address(text)


def same_network(address, netmask, gateway):
    """Whether the gateway is on the same network as the address, as it must be."""
    network = ipaddress.IPv4Network(f"{address}/{netmask}", strict=False)
    return ipaddress.IPv4Address(gateway) in network


def split_nameservers(text):
    """The addresses in "1.1.1.1, 8.8.8.8" (commas or spaces), or None if any isn't one."""
    found = [part for part in re.split(r"[,\s]+", text.strip()) if part]
    return found if found and all(valid_address(part) for part in found) else None


# connmanctl -----------------------------------------------------------------------------

def _run(*arguments):
    try:
        result = subprocess.run([CONNMANCTL, *arguments], check=False, capture_output=True,
                                text=True, timeout=COMMAND_SECONDS)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ConnmanError(str(error)) from error
    errors = (result.stderr or "").strip()
    if result.returncode != 0 or errors.startswith("Error") or (result.stdout or "").startswith("Error"):
        raise ConnmanError(errors or (result.stdout or "").strip() or f"connmanctl {arguments[0]} failed")
    return result.stdout or ""


def _fields(value):
    """{"Method": "dhcp", ...} from "[ Method=dhcp, Address=192.168.1.50 ]"."""
    fields = {}
    for part in value.strip("[] ").split(","):
        key, _, field = part.strip().partition("=")
        if key:
            fields[key] = field
    return fields


def _list(value):
    """["psk", "wps"] from "[ psk, wps ]" (or with spaces between)."""
    return [part for part in re.split(r"[,\s]+", value.strip("[] ")) if part]


def _address(ipv4, nameservers):
    fields = _fields(ipv4)
    names = _list(nameservers)
    return Address(fields.get("Method", "dhcp"), fields.get("Address", ""), fields.get("Netmask", ""),
                   fields.get("Gateway", ""), names)


def _describe(address):
    if not address.manual:
        return "automatic"
    return (f"manual {address.address}/{address.netmask} via {address.gateway}, "
            f"DNS {' '.join(address.nameservers) or 'from the router'}")
