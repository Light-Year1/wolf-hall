"""Offline unit tests for wolfgame.nat, plus an optional live router probe.

Usage:
    python tools/test_nat.py          # offline, no network traffic to routers
    python tools/test_nat.py --live   # also try the real gateway (LAN only)
"""

from __future__ import annotations

import sys

sys.path.insert(0, ".")

from wolfgame import nat  # noqa: E402


def test_ssdp_parse():
    raw = (
        b"HTTP/1.1 200 OK\r\n"
        b"CACHE-CONTROL: max-age=120\r\n"
        b"ST: urn:schemas-upnp-org:device:InternetGatewayDevice:1\r\n"
        b"LOCATION: http://192.168.1.1:5000/rootDesc.xml\r\n"
        b"SERVER: Linux/3.4 UPnP/1.0 MiniUPnPd/2.1\r\n\r\n"
    )
    headers = nat.parse_ssdp_response(raw)
    assert headers["location"] == "http://192.168.1.1:5000/rootDesc.xml"
    assert headers["server"].endswith("MiniUPnPd/2.1")
    assert nat.parse_ssdp_response(b"garbage") == {}


def test_soap_build():
    body, headers = nat.build_soap(
        "AddPortMapping",
        "urn:schemas-upnp-org:service:WANIPConnection:1",
        {"NewExternalPort": "5000", "NewProtocol": "TCP"},
    )
    assert "<u:AddPortMapping" in body
    assert "<NewExternalPort>5000</NewExternalPort>" in body
    assert headers["SOAPAction"] == (
        '"urn:schemas-upnp-org:service:WANIPConnection:1#AddPortMapping"'
    )
    assert headers["Content-Type"].startswith("text/xml")


def test_external_ip():
    xml = (
        "<s:Envelope><s:Body><u:GetExternalIPAddressResponse>"
        "<NewExternalIPAddress>203.0.113.9</NewExternalIPAddress>"
        "</u:GetExternalIPAddressResponse></s:Body></s:Envelope>"
    )
    assert nat.parse_external_ip(xml) == "203.0.113.9"
    assert nat.parse_external_ip("") == ""


def test_private_ranges():
    for ip in ("192.168.1.5", "10.1.2.3", "172.16.4.4", "172.31.0.1", "127.0.0.1", "100.64.0.7", "169.254.3.3"):
        assert nat.is_private(ip), ip
    for ip in ("203.0.113.9", "8.8.8.8", "172.32.0.1"):
        assert not nat.is_private(ip), ip


def test_gateway_candidates():
    cands = nat.gateway_candidates("192.168.31.44")
    assert cands[0] == "192.168.31.1", cands
    assert "192.168.31.254" in cands
    assert nat.gateway_candidates("") or True  # must not raise


def test_mapper_disabled():
    mapper = nat.PortMapper("192.168.1.20", [5000, 5001], enabled=False)
    assert mapper.state == nat.STATE_OFF
    snap = mapper.snapshot()
    assert snap["enabled"] is False and snap["state"] == "off"
    mapper.start()          # no thread should be created
    assert mapper._thread is None


def test_mapper_snapshot_shape():
    seen = []

    def on_change(snap):
        seen.append(snap)

    mapper = nat.PortMapper("192.168.1.20", [5050], on_change=on_change)
    assert mapper.state == nat.STATE_SEARCHING
    mapper._set(nat.STATE_MAPPED, external_ip="203.0.113.7", external_port=5050, method="upnp")
    assert mapper.state == nat.STATE_MAPPED
    assert mapper.external_port == 5050
    assert seen and seen[-1]["external_ip"] == "203.0.113.7"
    assert set(seen[-1]) == {"state", "external_ip", "external_port", "method", "error", "enabled"}


def test_control_url_join():
    """URL joining must not double up or drop slashes."""
    cases = [
        ("http://192.168.1.1:5000/rootDesc.xml", "/ctl/IPConn", "http://192.168.1.1:5000/ctl/IPConn"),
        ("http://192.168.1.1:5000/", "/ctl/IPConn", "http://192.168.1.1:5000/ctl/IPConn"),
        ("http://192.168.1.1:5000", "ctl/IPConn", "http://192.168.1.1:5000/ctl/IPConn"),
        ("http://192.168.1.1:5000/gw/root.xml", "ctl/x", "http://192.168.1.1:5000/gw/ctl/x"),
        ("http://192.168.1.1:5000/", "http://10.0.0.9:1/c", "http://10.0.0.9:1/c"),
    ]
    for base, control, want in cases:
        got = nat._join_url(base, control)
        assert got == want, (base, control, got)


def live_probe():
    ip = "192.168.1.1"
    from wolfgame.net import local_ip

    ip = local_ip()
    print(f"[live] local ip: {ip}")
    locations = nat.ssdp_discover(timeout=2.0)
    print(f"[live] SSDP gateways: {locations or 'none'}")
    for location in locations:
        try:
            control, service = nat.fetch_control_url(location)
        except Exception as exc:  # noqa: BLE001
            print(f"[live] {location}: {exc}")
            continue
        print(f"[live] control: {control} ({service})")
        try:
            xml = nat.soap_call(control, service, "GetExternalIPAddress", {"NewExternalIPAddress": ""})
            print(f"[live] external ip: {nat.parse_external_ip(xml) or 'unknown'}")
        except Exception as exc:  # noqa: BLE001
            print(f"[live] GetExternalIPAddress failed: {exc}")
    for gw in nat.gateway_candidates(ip)[:3]:
        print(f"[live] NAT-PMP {gw}: {nat._natpmp_probe(gw) or 'unsupported'}")


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for test in tests:
        test()
        print("ok", test.__name__)
    if "--live" in sys.argv:
        live_probe()
    print("all nat tests passed")
