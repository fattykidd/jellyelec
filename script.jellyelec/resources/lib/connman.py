"""The box's network connections, through connman (CoreELEC's network manager), using its
command-line tool, connmanctl.

connman calls each connection a service: one for the cable, one for each Wi-Fi network. A
service's address is either automatic (DHCP: the router chooses) or manual (fixed).
"""

import ipaddress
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
        self.state = ""
        self.interface = ""
        self.current = Address()
        self.configured = Address()

    @property
    def connected(self):
        return self.state in CONNECTED_STATES


def services():
    """Every connection connman knows about, in its order (connected first)."""
    found = []
    for line in _run("services").splitlines():
        match = SERVICE_LINE.match(line)
        if match:
            found.append(Service(match.group("id"), match.group("name").strip()))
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
    service.interface = _fields(properties.get("Ethernet", "")).get("Interface", "")
    service.current = _address(properties.get("IPv4", ""), properties.get("Nameservers", ""))
    service.configured = _address(properties.get("IPv4.Configuration", ""),
                                  properties.get("Nameservers.Configuration", ""))
    return service


def set_address(service, address):
    """Set a connection's address: automatic (DHCP) or manual."""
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


def _address(ipv4, nameservers):
    fields = _fields(ipv4)
    names = [name for name in re.split(r"[,\s]+", nameservers.strip("[] ")) if name]
    return Address(fields.get("Method", "dhcp"), fields.get("Address", ""), fields.get("Netmask", ""),
                   fields.get("Gateway", ""), names)


def _describe(address):
    if not address.manual:
        return "automatic"
    return (f"manual {address.address}/{address.netmask} via {address.gateway}, "
            f"DNS {' '.join(address.nameservers) or 'from the router'}")
