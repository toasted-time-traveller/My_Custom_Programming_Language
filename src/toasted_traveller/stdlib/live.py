"""Functions that touch the network.

Each one checks every address it is about to contact against the active scopes, then
connects to that exact address. Results are evidence and are logged in the ledger.
"""
import http.client
import socket
import ssl
from urllib.parse import urlsplit

from ..errors import RuntimeErrorTT
from ..security_core import legacy, recon
from ..values import Sealed

MAX_BODY = 2_000_000


def dns_lookup(vm, host, allowed_domains=None, authorised=None):
    """Resolve a name to its addresses."""
    name = _domain(vm, host, allowed_domains, authorised)
    vm.policy.spend(vm)
    vm.policy.pace(vm)
    return recon.dns_lookup(name, [name], True)


def tls_inspect(vm, host, allowed_domains=None, authorised=None, port=443, timeout=5):
    """Fetch and describe a server's TLS certificate. Sends no HTTP request."""
    name = _domain(vm, host, allowed_domains, authorised)
    name, address = vm.policy.resolve(vm, name, port)
    vm.policy.spend(vm)
    vm.policy.pace(vm)
    return recon.tls_inspect(name, [name], True, port, timeout, address=address)


def _domain(vm, host, allowed, authorised):
    """The scope decides. The 0.5 arguments still work, and can only narrow it."""
    from ..policy import normalise_domain, refuse
    name = normalise_domain(host)
    for scope in vm.scope.chain():
        if not scope.covers_domain(name):
            raise refuse(f"{name} is outside scope '{scope.name}'", f"It allows these domains: {', '.join(scope.domains) or 'none'}")
    if allowed is not None or authorised is not None:
        recon._authorise_domain(name, allowed, authorised)
    return name


def inventory(vm, target, scope=None, timeout=120):
    """Run a bounded Nmap service inventory of a target."""
    if isinstance(target, str):
        target = vm.records.get(("target", str(target))) or legacy.target(target, target)
    if not isinstance(target, dict) or "network" not in target:
        raise RuntimeErrorTT("recon.inventory needs a target", "type")
    network = vm.policy.check_network(vm, target["network"])
    active = vm.scope
    if scope is None:
        scope = legacy.scope(active.name, [str(n) for n in active.allowed], True, "", [str(n) for n in active.denied])
    vm.policy.spend(vm)
    vm.policy.pace(vm)
    return legacy.nmap_inventory(legacy.target(target.get("name", ""), str(network)), scope, timeout)


def ports(vm, host, ports, timeout=1):
    """Try a TCP connection to each listed port, up to 128. Sends no data."""
    wanted = [ports] if isinstance(ports, int) else list(ports)
    if not wanted or len(wanted) > 128 or any(type(p) is not int or not 1 <= p <= 65535 for p in wanted):
        raise ValueError("give 1 to 128 port numbers between 1 and 65535")
    timeout = max(0.1, min(float(timeout), 5))
    name, address = vm.policy.resolve(vm, host)
    results, wanted = [], list(dict.fromkeys(wanted))
    vm.policy.spend(vm, len(wanted))
    for port in wanted:
        vm.policy.pace(vm)
        try:
            socket.create_connection((address, port), timeout=timeout).close()
            state = "open"
        except ConnectionRefusedError:
            state = "closed"
        except socket.timeout:
            state = "filtered"
        except OSError:
            state = "unreachable"
        results.append({"port": port, "state": state})
    return {"kind": "PortCheck", "host": name, "address": address, "ports": results}


def fetch(vm, url, method="GET", headers=None, timeout=10):
    """Make one GET, HEAD or OPTIONS request. Redirects are reported, never followed."""
    method = str(method).upper()
    if method not in ("GET", "HEAD", "OPTIONS"):
        raise ValueError("web.fetch only makes GET, HEAD and OPTIONS requests")
    parts = urlsplit(str(url))
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError("give a full http:// or https:// address")
    if parts.username or parts.password:
        raise ValueError("put credentials in a sealed header, not in the address")
    port = parts.port or (443 if parts.scheme == "https" else 80)
    timeout = max(0.5, min(float(timeout), 30))
    sent = {"User-Agent": "toasted-traveller", "Accept": "*/*", "Connection": "close"}
    for key, value in (headers or {}).items():
        if str(key).lower() == "host":
            raise ValueError("the Host header follows the address, so that it cannot name a site outside the scope")
        sent[str(key)] = str(value.reveal() if isinstance(value, Sealed) else value)
    path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    if any(ord(c) < 33 or ord(c) > 126 for c in path):
        raise ValueError("that address has characters that must be URL-encoded")
    name, address = vm.policy.resolve(vm, parts.hostname, port)
    vm.policy.spend(vm)
    vm.policy.pace(vm)
    shown = f"[{name}]" if ":" in name else name
    sent["Host"] = shown if parts.port in (None, 80 if parts.scheme == "http" else 443) else f"{shown}:{port}"
    connection = http.client.HTTPConnection(name, port, timeout=timeout)
    try:
        connection.sock = socket.create_connection((address, port), timeout=timeout)
        if parts.scheme == "https":
            connection.sock = ssl.create_default_context().wrap_socket(connection.sock, server_hostname=name)
        connection.request(method, path, headers=sent)
        response = connection.getresponse()
        body = response.read(MAX_BODY + 1)
        found, cookies = {}, []
        for key, value in response.getheaders():
            key = key.lower()
            if key == "set-cookie":
                cookies.append(value)
            found[key] = f"{found[key]}, {value}" if key in found else value
    except (OSError, http.client.HTTPException) as error:
        raise RuntimeErrorTT(f"Request to {name} failed: {error or type(error).__name__}", "network") from error
    finally:
        connection.close()
    return {"kind": "HTTPResponse", "url": str(url), "address": address, "status": response.status, "headers": found,
            "cookies": cookies, "body": body[:MAX_BODY].decode("utf-8", "replace"), "truncated": len(body) > MAX_BODY,
            "location": found.get("location")}
