"""Best-effort public port mapping for the host (UPnP IGD + NAT-PMP).

The room server binds a random TCP port, so friends outside the LAN cannot
reach it until the router forwards that port.  This module asks the router do
that automatically:

* **UPnP IGD** -- SSDP discovery on 239.255.255.250:1900, then SOAP
  ``AddPortMapping`` / ``GetExternalIPAddress`` on the gateway's control URL.
* **NAT-PMP** -- the RFC 6886 fallback, a tiny binary protocol on UDP/5351.

Everything runs on a background thread and every failure is swallowed: hosting
must never depend on the router cooperating.  Mappings are renewed while the
room lives and deleted on :meth:`PortMapper.stop`.
"""

from __future__ import annotations

import re
import socket
import struct
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

SSDP_GROUP = ("239.255.255.250", 1900)
SSDP_ST_TARGETS = (
    "urn:schemas-upnp-org:device:InternetGatewayDevice:1",
    "urn:schemas-upnp-org:service:WANIPConnection:1",
    "urn:schemas-upnp-org:service:WANPPPConnection:1",
)
DEVICE_TYPES = (
    "InternetGatewayDevice",
    "WANDevice",
)
SERVICE_TYPES = ("WANIPConnection", "WANPPPConnection")

RENEW_SECONDS = 900.0
MAP_LEASE = 0  # 0 == permanent, which routers without lease support accept

STATE_OFF = "off"
STATE_SEARCHING = "searching"
STATE_MAPPED = "mapped"
STATE_PARTIAL = "partial"  # mapped, but the gateway's WAN address is private
STATE_FAILED = "failed"


# --------------------------------------------------------------------- helpers
def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _find_text(root, name: str) -> str:
    for el in root.iter():
        if _local_name(el.tag) == name and el.text:
            return el.text.strip()
    return ""


def parse_ssdp_response(data: bytes) -> dict:
    """Parse one SSDP search response into a header dict (lower-cased keys)."""
    try:
        text = data.decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return {}
    headers = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip().lower()
        if key:
            headers[key] = value.strip()
    return headers


def build_soap(action: str, service_type: str, args: dict) -> tuple[str, dict]:
    """Return ``(body, headers)`` for a UPnP control request."""
    body_args = "".join(f"<{k}>{v}</{k}>" for k, v in args.items())
    body = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
        's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/">'
        f"<s:Body><u:{action} xmlns:u=\"{service_type}\">{body_args}"
        f"</u:{action}></s:Body></s:Envelope>"
    )
    headers = {
        "Content-Type": 'text/xml; charset="utf-8"',
        "SOAPAction": f'"{service_type}#{action}"',
        "Connection": "close",
    }
    return body, headers


def parse_external_ip(soap_text: str) -> str:
    m = re.search(r"<NewExternalIPAddress>\s*([^<\s]+)\s*</NewExternalIPAddress>", soap_text or "")
    return m.group(1) if m else ""


def is_private(ip: str) -> bool:
    """True for RFC1918 / link-local / loopback addresses."""
    try:
        parts = [int(p) for p in ip.split(".")]
    except ValueError:
        return True
    if len(parts) != 4:
        return True
    a, b = parts[0], parts[1]
    if a in (10, 127, 0) or (a == 192 and b == 168) or (a == 172 and 16 <= b <= 31):
        return True
    if a == 169 and b == 254:
        return True
    if a == 100 and 64 <= b <= 127:  # carrier grade NAT
        return True
    return False


def gateway_candidates(lan_ip: str) -> list[str]:
    """Guess default-gateway addresses, cheapest heuristics first."""
    out: list[str] = []
    if lan_ip and lan_ip.count(".") == 3:
        head = lan_ip.rsplit(".", 1)[0]
        out += [f"{head}.1", f"{head}.254"]
    try:  # Windows route table; the numbers survive any locale
        # Imported lazily: Chaquopy builds have no working subprocess.
        import subprocess

        raw = subprocess.run(
            ["route", "print", "-4"],
            capture_output=True,
            timeout=3,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout.decode("utf-8", "replace")
        for line in raw.splitlines():
            m = re.match(r"\s*0\.0\.0\.0\s+0\.0\.0\.0\s+(\d+\.\d+\.\d+\.\d+)", line)
            if m and m.group(1) not in out:
                out.append(m.group(1))
    except Exception:  # noqa: BLE001 - Android / locked-down hosts
        pass
    return out


# ------------------------------------------------------------------- discovery
def ssdp_discover(timeout: float = 2.5) -> list[str]:
    """Return the LOCATION URLs advertised by UPnP gateways on the LAN."""
    locations: list[str] = []
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
        sock.settimeout(0.35)
        for st in SSDP_ST_TARGETS:
            msg = (
                "M-SEARCH * HTTP/1.1\r\n"
                "HOST: 239.255.255.250:1900\r\n"
                'MAN: "ssdp:discover"\r\n'
                f"MX: 2\r\nST: {st}\r\n\r\n"
            ).encode("ascii")
            try:
                sock.sendto(msg, SSDP_GROUP)
            except OSError:
                pass
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                data, _addr = sock.recvfrom(8192)
            except socket.timeout:
                continue
            except OSError:
                break
            loc = parse_ssdp_response(data).get("location", "")
            if loc and loc not in locations:
                locations.append(loc)
    finally:
        sock.close()
    return locations


def _join_url(base: str, control: str) -> str:
    """Resolve a device-relative control URL against the description URL."""
    return urllib.parse.urljoin(base, control)


def fetch_control_url(location: str) -> tuple[str, str]:
    """Fetch an IGD description and return ``(control_url, service_type)``."""
    with urllib.request.urlopen(location, timeout=4) as resp:  # noqa: S310 - LAN device
        raw = resp.read(256 * 1024)
    root = ET.fromstring(raw)
    base = _find_text(root, "URLBase") or location
    # Walk every service node: its control URL, service type and the parent
    # device type that owns it.
    for service in root.iter():
        if _local_name(service.tag) != "service":
            continue
        stype = _find_text(service, "serviceType")
        control = _find_text(service, "controlURL")
        if not control or not any(t in stype for t in SERVICE_TYPES):
            continue
        return _join_url(base, control), stype
    raise ValueError("no WAN connection service in description")


def soap_call(control_url: str, service_type: str, action: str, args: dict, timeout: float = 4.0) -> str:
    body, headers = build_soap(action, service_type, args)
    req = urllib.request.Request(control_url, data=body.encode("utf-8"), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - LAN device
        return resp.read(64 * 1024).decode("utf-8", "replace")


# ------------------------------------------------------------------- NAT-PMP
def _natpmp_probe(gateway: str, timeout: float = 0.4) -> str:
    """Return the gateway's external IP via NAT-PMP, or '' when unsupported."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.settimeout(timeout)
        sock.sendto(struct.pack("!BB", 0, 0), (gateway, 5351))
        data, _ = sock.recvfrom(64)
    except OSError:
        return ""
    finally:
        sock.close()
    if len(data) < 12 or data[0] != 0 or data[1] != 128 or struct.unpack("!H", data[2:4])[0] != 0:
        return ""
    return socket.inet_ntoa(data[8:12])


def _natpmp_map(gateway: str, internal_port: int, external_port: int, lifetime: int = 7200) -> bool:
    proto = 2  # TCP
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.settimeout(1.2)
        payload = struct.pack("!BBHH", 0, proto, internal_port, external_port) + struct.pack("!I", lifetime)
        sock.sendto(payload, (gateway, 5351))
        data, _ = sock.recvfrom(64)
    except OSError:
        return False
    finally:
        sock.close()
    if len(data) < 8 or data[0] != 0 or data[1] != 128 + proto:
        return False
    return struct.unpack("!H", data[2:4])[0] == 0


def _natpmp_unmap(gateway: str, internal_port: int) -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.settimeout(0.6)
        payload = struct.pack("!BBHH", 0, 2, internal_port, 0) + struct.pack("!I", 0)
        sock.sendto(payload, (gateway, 5351))
        sock.recvfrom(64)
    except OSError:
        pass
    finally:
        sock.close()


# --------------------------------------------------------------------- mapper
class PortMapper:
    """Map the room's TCP ports on the home router, in the background."""

    def __init__(self, lan_ip: str, ports, enabled: bool = True, on_change=None):
        self.lan_ip = lan_ip or "127.0.0.1"
        self.ports = [int(p) for p in ports if p]
        self.enabled = bool(enabled) and bool(self.ports)
        self.on_change = on_change
        self.state = STATE_SEARCHING if self.enabled else STATE_OFF
        self.external_ip = ""
        self.external_port = 0
        self.method = ""
        self.error = ""
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._control_url = ""
        self._service_type = ""
        self._gateway = ""
        self._lock = threading.RLock()

    # ------------------------------------------------------------------ api
    def snapshot(self) -> dict:
        with self._lock:
            return {
                "state": self.state,
                "external_ip": self.external_ip,
                "external_port": self.external_port or (self.ports[0] if self.ports else 0),
                "method": self.method,
                "error": self.error,
                "enabled": self.enabled,
            }

    def start(self) -> None:
        if not self.enabled or self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, daemon=True, name="wolf-nat")
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=2.0)
        self._unmap()

    # ------------------------------------------------------------- internals
    def _set(self, state: str, **fields) -> None:
        with self._lock:
            if self._stop.is_set():
                return
            self.state = state
            for key, value in fields.items():
                setattr(self, key, value)
            snap = {
                "state": self.state,
                "external_ip": self.external_ip,
                "external_port": self.external_port,
                "method": self.method,
                "error": self.error,
                "enabled": self.enabled,
            }
        if self.on_change:
            try:
                self.on_change(snap)
            except Exception:  # noqa: BLE001 - never kill the worker
                pass

    def _run(self) -> None:
        try:
            if not self._try_upnp() and not self._try_natpmp():
                self._set(STATE_FAILED, error=self.error or "no gateway")
                return
            self._renew_loop()
        except Exception as exc:  # noqa: BLE001
            self._set(STATE_FAILED, error=str(exc)[:120])

    def _try_upnp(self) -> bool:
        for location in ssdp_discover():
            if self._stop.is_set():
                return False
            try:
                control, service = fetch_control_url(location)
            except Exception:  # noqa: BLE001
                continue
            try:
                ip_text = soap_call(
                    control, service, "GetExternalIPAddress", {"NewExternalIPAddress": ""}
                )
                external = parse_external_ip(ip_text)
            except Exception:  # noqa: BLE001
                continue
            mapped = self._add_upnp_rules(control, service)
            if mapped:
                self._control_url, self._service_type = control, service
                # A private "external" address means we sit behind a second NAT
                # (fibre modem + router is the usual cause), so the port is only
                # reachable from that upstream network.
                state = STATE_PARTIAL if is_private(external) else STATE_MAPPED
                self._set(
                    state,
                    external_ip=external,
                    external_port=mapped,
                    method="upnp",
                )
                return True
        return False

    def _add_upnp_rules(self, control: str, service: str) -> int:
        """Map every port; return the first external port that worked (0 = none)."""
        first = 0
        for port in self.ports:
            if self._stop.is_set():
                return 0
            args = {
                "NewRemoteHost": "",
                "NewExternalPort": str(port),
                "NewProtocol": "TCP",
                "NewInternalPort": str(port),
                "NewInternalClient": self.lan_ip,
                "NewEnabled": "1",
                "NewPortMappingDescription": "WolfHall",
                "NewLeaseDuration": str(MAP_LEASE),
            }
            try:
                soap_call(control, service, "AddPortMapping", args)
                if not first:
                    first = port
            except urllib.error.HTTPError as exc:  # 718 == conflicting entry
                detail = ""
                try:
                    detail = exc.read().decode("utf-8", "replace")
                except Exception:  # noqa: BLE001
                    pass
                if "718" in detail or exc.code == 500 and "Conflict" in detail:
                    # Someone else owns the port; try the next few numbers.
                    shifted = self._remap_shifted(control, service, port)
                    if shifted and not first:
                        first = shifted
            except Exception:  # noqa: BLE001
                continue
        return first

    def _remap_shifted(self, control: str, service: str, port: int) -> int:
        for offset in range(1, 11):
            candidate = port + offset
            if candidate > 65535:
                return 0
            args = {
                "NewRemoteHost": "",
                "NewExternalPort": str(candidate),
                "NewProtocol": "TCP",
                "NewInternalPort": str(port),
                "NewInternalClient": self.lan_ip,
                "NewEnabled": "1",
                "NewPortMappingDescription": "WolfHall",
                "NewLeaseDuration": str(MAP_LEASE),
            }
            try:
                soap_call(control, service, "AddPortMapping", args)
            except Exception:  # noqa: BLE001
                continue
            with self._lock:
                self.external_port = candidate
            return candidate
        return 0

    def _try_natpmp(self) -> bool:
        for gateway in gateway_candidates(self.lan_ip):
            if self._stop.is_set():
                return False
            external = _natpmp_probe(gateway)
            if not external:
                continue
            ok = all(_natpmp_map(gateway, port, port) for port in self.ports)
            if ok:
                self._gateway = gateway
                state = STATE_PARTIAL if is_private(external) else STATE_MAPPED
                self._set(
                    state,
                    external_ip=external,
                    external_port=self.ports[0],
                    method="natpmp",
                )
                return True
        return False

    def _renew_loop(self) -> None:
        while not self._stop.wait(RENEW_SECONDS):
            try:
                if self._control_url:
                    for port in self.ports:
                        soap_call(
                            self._control_url,
                            self._service_type,
                            "AddPortMapping",
                            {
                                "NewRemoteHost": "",
                                "NewExternalPort": str(port),
                                "NewProtocol": "TCP",
                                "NewInternalPort": str(port),
                                "NewInternalClient": self.lan_ip,
                                "NewEnabled": "1",
                                "NewPortMappingDescription": "WolfHall",
                                "NewLeaseDuration": str(MAP_LEASE),
                            },
                            timeout=3.0,
                        )
                elif self._gateway:
                    for port in self.ports:
                        _natpmp_map(self._gateway, port, port)
            except Exception:  # noqa: BLE001
                pass

    def _unmap(self) -> None:
        control, service = self._control_url, self._service_type
        if control and service:
            for port in self.ports:
                try:
                    soap_call(
                        control,
                        service,
                        "DeletePortMapping",
                        {"NewRemoteHost": "", "NewExternalPort": str(port), "NewProtocol": "TCP"},
                        timeout=1.5,
                    )
                except Exception:  # noqa: BLE001
                    pass
        if self._gateway:
            for port in self.ports:
                _natpmp_unmap(self._gateway, port)
