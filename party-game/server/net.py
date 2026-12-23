"""Ricerca dell'indirizzo IP nella rete di casa."""
import ipaddress
import socket


def lan_ip():
    candidates = []
    # Nessun pacchetto viene inviato: serve solo a sapere quale scheda si userebbe.
    for probe in ("192.168.1.1", "10.255.255.255", "8.8.8.8"):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect((probe, 1))
                candidates.append(s.getsockname()[0])
        except OSError:
            pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            candidates.append(info[4][0])
    except OSError:
        pass
    usable = [ip for ip in candidates if not ipaddress.ip_address(ip).is_loopback]
    for ip in usable:
        if ip.startswith("192.168."):
            return ip
    for ip in usable:
        if ipaddress.ip_address(ip).is_private:
            return ip
    return usable[0] if usable else "127.0.0.1"
