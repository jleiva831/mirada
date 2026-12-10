import json
import urllib.error
import urllib.request

import pytest
from PySide6.QtCore import QCoreApplication

from mirada.remote import RemoteBridge, is_lan, pick_lan_ip

TOKEN = "t" * 22


@pytest.fixture
def bridge():
    b = RemoteBridge()
    url = b.start(0, TOKEN, host="127.0.0.1")
    assert url.startswith("http://"), url
    b.base = f"http://127.0.0.1:{b.port}"
    yield b
    b.stop()


def _req(url, method="GET"):
    return urllib.request.urlopen(urllib.request.Request(url, method=method), timeout=5)


def test_rejects_without_token(bridge):
    for path in ("/", "/?t=malo", "/api/state?t="):
        with pytest.raises(urllib.error.HTTPError) as e:
            _req(bridge.base + path)
        assert e.value.code == 403


def test_page_and_state(bridge):
    assert b"Mirada" in _req(f"{bridge.base}/?t={TOKEN}").read()
    bridge.state["speed"] = 42
    assert json.loads(_req(f"{bridge.base}/api/state?t={TOKEN}").read())["speed"] == 42


def test_page_english(bridge):
    bridge.lang = "en"
    page = _req(f"{bridge.base}/?t={TOKEN}").read().decode()
    assert '<html lang="en">' in page
    assert "Pause / resume" in page
    assert "Prompter closed" in page


def test_command_emits_signal(bridge):
    got = []
    bridge.command.connect(lambda c, i: got.append((c, i)))
    app = QCoreApplication.instance() or QCoreApplication([])
    _req(f"{bridge.base}/api/cmd?t={TOKEN}&c=section&i=2", "POST")
    # La señal viene del hilo del servidor: llega al procesar eventos de Qt.
    app.processEvents()
    assert got == [("section", 2)]


def test_unknown_command_rejected(bridge):
    with pytest.raises(urllib.error.HTTPError) as e:
        _req(f"{bridge.base}/api/cmd?t={TOKEN}&c=rm", "POST")
    assert e.value.code == 400


def test_is_lan():
    assert is_lan("192.168.1.20") and is_lan("10.0.0.5") and is_lan("172.20.1.1")
    assert not is_lan("100.97.55.101")     # Tailscale (CGNAT)
    assert not is_lan("127.0.0.1") and not is_lan("169.254.3.4") and not is_lan("8.8.8.8")


def test_pick_lan_ip_plain_wifi():
    ifaces = [("en0", "192.168.1.20", False)]
    assert pick_lan_ip("192.168.1.20", ifaces) == "192.168.1.20"


def test_pick_lan_ip_tailscale_exit_node():
    # Caso real en un Mac: la ruta por defecto va por el túnel de Tailscale.
    ifaces = [("en0", "10.139.93.162", False), ("utun10", "100.97.55.101", True)]
    assert pick_lan_ip("100.97.55.101", ifaces) == "10.139.93.162"


def test_pick_lan_ip_full_tunnel_vpn_with_private_ip():
    # WireGuard con IP privada: es LAN por rango, pero es un túnel.
    ifaces = [("wg0", "10.8.0.2", True), ("wlan0", "192.168.0.14", False)]
    assert pick_lan_ip("10.8.0.2", ifaces) == "192.168.0.14"


def test_pick_lan_ip_prefers_real_over_docker():
    ifaces = [("docker0", "172.17.0.1", False), ("eth0", "192.168.0.14", False), ("tun0", "100.64.0.9", True)]
    assert pick_lan_ip("100.64.0.9", ifaces) == "192.168.0.14"


def test_pick_lan_ip_no_lan_falls_back():
    assert pick_lan_ip("100.97.55.101", [("utun10", "100.97.55.101", True)]) == "100.97.55.101"
