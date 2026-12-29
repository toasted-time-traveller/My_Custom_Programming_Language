"""What a Toast program may touch: the network, files and environment.

Network access needs an authorised `within scope` block. File and environment access
need a command-line permission. A program cannot grant itself either.
"""
from __future__ import annotations

import ipaddress
import os
import socket
import time
from datetime import datetime, timezone
from pathlib import Path

from .errors import RuntimeErrorTT
from .values import describe


def refuse(message, hint=None, kind="scope"):
    return RuntimeErrorTT(message, kind, hint=hint)


def parse_time(text):
    try:
        moment = datetime.fromisoformat(str(text).strip().replace("Z", "+00:00"))
    except ValueError:
        raise refuse(f"Cannot read '{text}' as a date", 'Write expires as "2027-01-31" or "2027-01-31T18:00:00Z".') from None
    if len(str(text).strip()) == 10:                       # a bare date lasts to the end of that day
        moment = moment.replace(hour=23, minute=59, second=59)
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


class ActiveScope:
    """A scope being enforced. Copied from its record on entry, so later edits do nothing."""

    def __init__(self, record, parent):
        self.parent = parent
        self.name = record["name"]
        self.allowed = [ipaddress.ip_network(n) for n in record["allowed"]]
        self.denied = [ipaddress.ip_network(n) for n in record["denied"]]
        self.domains = list(record.get("domains") or [])
        self.expires = parse_time(record["expires"]) if record.get("expires") else None
        self.max_requests = record.get("max_requests")
        self.rate = record.get("rate") or 20

    def chain(self):
        scope = self
        while scope is not None:
            yield scope
            scope = scope.parent

    def covers_network(self, network):
        same = [n for n in self.allowed if n.version == network.version]
        return any(network.subnet_of(n) for n in same)

    def denies(self, network):
        return any(network.overlaps(n) for n in self.denied if n.version == network.version)

    def covers_domain(self, name):
        return any(name == d or name.endswith("." + d) for d in self.domains)


def normalise_domain(name):
    try:
        text = str(name).strip().rstrip(".").encode("idna").decode("ascii").lower()
    except UnicodeError:
        raise refuse(f"'{name}' is not a valid host name", kind="value") from None
    if not text or len(text) > 253 or any(not part or len(part) > 63 for part in text.split(".")):
        raise refuse(f"'{name}' is not a valid host name", kind="value")
    return text


class Policy:
    def __init__(self, network=True, read=(), write=(), env=()):
        self.network = network
        self.read = [Path(p).resolve() for p in read]
        self.write = [Path(p).resolve() for p in write]
        self.env = set(env)
        self.used, self.last = {}, {}        # by scope name, so re-entering a scope resets nothing

    # --- scopes ------------------------------------------------------------
    def enter(self, vm, value, parent):
        from .security_core import legacy
        if isinstance(value, str):
            record = vm.records.get(("scope", str(value)))
            if record is None:
                known = [name for kind, name in vm.records if kind == "scope"]
                raise refuse(f"There is no scope called '{value}'", f"Declared scopes: {', '.join(known) or 'none'}")
        else:
            record = value
        if not isinstance(record, dict) or record.get("kind") != "Scope":
            raise refuse(f"'within scope' needs a scope, got {describe(value)}")
        try:
            record = legacy.scope(record.get("name", ""), record.get("allowed"), record.get("authorised"), record.get("notes", ""),
                                  record.get("denied"), record.get("domains"), record.get("expires"),
                                  record.get("max_requests"), record.get("rate"))
        except ValueError as error:
            raise refuse(str(error)) from error
        if not record["authorised"]:
            raise refuse(f"Scope '{record['name']}' is not authorised",
                         "Set 'authorised: true' once you hold permission to test everything in it.")
        scope = ActiveScope(record, parent)
        self.check_expiry(scope)
        return scope

    @staticmethod
    def check_expiry(scope):
        if scope.expires and datetime.now(timezone.utc) > scope.expires:
            raise refuse(f"Authorisation for scope '{scope.name}' ran out on {scope.expires.isoformat()}")

    def require_live(self, vm, tool):
        """The gate every network function passes through."""
        if not self.network:
            raise refuse(f"{tool} needs the network, which --no-network has switched off")
        if vm.scope is None:
            raise refuse(f"{tool} touches the network, so it must run inside a scope",
                         'Wrap it: within scope "name" { ... }')
        for scope in vm.scope.chain():
            self.check_expiry(scope)

    def spend(self, vm, amount=1):
        """Count requests against every active scope before any of them is sent."""
        for scope in vm.scope.chain():
            if scope.max_requests is not None and self.used.get(scope.name, 0) + amount > scope.max_requests:
                raise refuse(f"Scope '{scope.name}' allows {scope.max_requests} requests, and this would exceed that")
        for scope in vm.scope.chain():
            self.used[scope.name] = self.used.get(scope.name, 0) + amount

    def pace(self, vm):
        """Wait until every active scope's rate allows another request."""
        for scope in vm.scope.chain():
            wait = self.last.get(scope.name, 0) + 1 / scope.rate - time.monotonic()
            if wait > 0:
                time.sleep(min(wait, 60))
            self.last[scope.name] = time.monotonic()

    def check_network(self, vm, address):
        """An IP address or CIDR range must be allowed by every active scope."""
        network = ipaddress.ip_network(str(address), strict=False)
        for scope in vm.scope.chain():
            if scope.denies(network):
                raise refuse(f"{address} is on the deny list of scope '{scope.name}'")
            if not scope.covers_network(network):
                raise refuse(f"{address} is outside scope '{scope.name}'",
                             f"It allows: {', '.join(map(str, scope.allowed)) or 'no addresses'}")
        return network

    def resolve(self, vm, host, port=None):
        """Check a host against every scope and return the exact address to connect to.

        The caller must connect to the returned address rather than looking the name up
        again, or a DNS answer could change between the check and the connection.
        """
        host = str(host).strip("[] ")
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            address = None
        if address is not None:
            self.check_network(vm, address)
            return host, str(address)
        name = normalise_domain(host)
        for scope in vm.scope.chain():
            if not scope.covers_domain(name):
                raise refuse(f"{name} is outside scope '{scope.name}'",
                             f"It allows these domains: {', '.join(scope.domains) or 'none'}")
        try:
            rows = socket.getaddrinfo(name, port, type=socket.SOCK_STREAM)
        except OSError as error:
            raise RuntimeErrorTT(f"Could not look up {name}: {error.strerror or error}", "network") from error
        # A denied address blocks the whole name; carrying on with its other addresses
        # would contact a service its owner has excluded.
        for row in rows:
            found = ipaddress.ip_address(row[4][0].split("%")[0])
            # ::ffff:192.0.2.1 reaches 192.0.2.1, so an IPv4 deny entry must cover it.
            found = ipaddress.ip_network(getattr(found, "ipv4_mapped", None) or found)
            for scope in vm.scope.chain():
                if scope.denies(found):
                    raise refuse(f"{name} resolves to {row[4][0]}, which scope '{scope.name}' denies")
        return name, rows[0][4][0]

    # --- files and environment ---------------------------------------------
    def path(self, text, mode):
        path = Path(str(text)).expanduser().resolve()     # follows links before checking
        roots = self.read if mode == "read" else self.write
        if not any(path == root or root in path.parents for root in roots):
            folder = path if path.is_dir() else path.parent
            raise refuse(f"No permission to {mode} {text}", f"Run with --allow-{mode}={folder}", "permission")
        return path

    def environment(self, name):
        if name not in self.env:
            raise refuse(f"No permission to read environment variable {name}", f"Run with --allow-env={name}", "permission")
        return os.environ.get(name)
