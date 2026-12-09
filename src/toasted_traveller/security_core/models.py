"""Validated, serialisable domain models used by Toast assessments."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any
import hashlib, ipaddress, re, uuid

class SecurityModelError(ValueError):
    """Raised when a security-domain record is malformed."""

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()

def _name(value: str, label: str) -> str:
    value = str(value).strip()
    if not value or len(value) > 128:
        raise SecurityModelError(f"{label} must contain between 1 and 128 characters")
    if any(ord(c) < 32 for c in value):
        raise SecurityModelError(f"{label} contains control characters")
    return value

@dataclass(frozen=True)
class Target:
    name: str
    address: str
    description: str = ""
    tags: tuple[str, ...] = ()
    kind: str = field(default="Target", init=False)
    network: str = field(init=False)
    def __post_init__(self):
        object.__setattr__(self, "name", _name(self.name, "Target name"))
        try: net = ipaddress.ip_network(str(self.address).strip(), strict=False)
        except ValueError as exc: raise SecurityModelError(f"Target address must be an IP address or CIDR: {exc}") from exc
        object.__setattr__(self, "address", str(self.address).strip())
        object.__setattr__(self, "network", str(net))
        object.__setattr__(self, "description", str(self.description))
        object.__setattr__(self, "tags", tuple(map(str, self.tags)))
    def to_dict(self): return asdict(self)

@dataclass(frozen=True)
class Scope:
    name: str
    allowed: tuple[str, ...]
    denied: tuple[str, ...] = ()
    authorised: bool = False
    notes: str = ""
    kind: str = field(default="Scope", init=False)
    def __post_init__(self):
        object.__setattr__(self, "name", _name(self.name, "Scope name"))
        if not self.allowed: raise SecurityModelError("Scope requires at least one allow-list entry")
        def normalise(items, label):
            result=[]
            for item in items:
                try: net=ipaddress.ip_network(str(item), strict=False)
                except ValueError as exc: raise SecurityModelError(f"Invalid {label} entry {item!r}: {exc}") from exc
                # Broad ranges are intentionally disallowed in the initial live adapter policy.
                if net.version == 4 and net.prefixlen < 24: raise SecurityModelError(f"{label} IPv4 entries broader than /24 are refused")
                if net.version == 6 and net.prefixlen < 120: raise SecurityModelError(f"{label} IPv6 entries broader than /120 are refused")
                result.append(str(net))
            return tuple(result)
        object.__setattr__(self, "allowed", normalise(self.allowed, "Scope"))
        object.__setattr__(self, "denied", normalise(self.denied, "Deny-list"))
        if type(self.authorised) is not bool: raise SecurityModelError("authorised must be a boolean")
        object.__setattr__(self, "authorised", self.authorised)
        object.__setattr__(self, "notes", str(self.notes))
    def to_dict(self): return asdict(self)

@dataclass
class Finding:
    title: str
    severity: str
    category: str
    description: str
    evidence: Any = None
    remediation: str = ""
    confidence: str = "unknown"
    status: str = "open"
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: str = field(default_factory=utc_now)
    kind: str = field(default="Finding", init=False)
    def __post_init__(self):
        self.title=_name(self.title,"Finding title")
        self.severity=str(self.severity).lower()
        if self.severity not in {"info","low","medium","high","critical"}: raise SecurityModelError("Invalid finding severity")
        self.confidence=str(self.confidence).lower()
        if self.confidence not in {"unknown","tentative","firm","certain"}: raise SecurityModelError("Confidence must be unknown, tentative, firm or certain")
        self.status=str(self.status).lower()
        if self.status not in {"open","accepted","remediated","false_positive"}: raise SecurityModelError("Invalid finding status")
        self.category=str(self.category); self.description=str(self.description); self.remediation=str(self.remediation)
    def to_dict(self): return asdict(self)

@dataclass
class Evidence:
    source: str
    content: str
    observed_at: str = field(default_factory=utc_now)
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    sha256: str = field(init=False)
    size: int = field(init=False)
    kind: str = field(default="Evidence", init=False)
    def __post_init__(self):
        self.source=str(self.source); self.content=str(self.content)
        raw=self.content.encode("utf-8"); self.sha256=hashlib.sha256(raw).hexdigest(); self.size=len(raw)
    def to_dict(self): return asdict(self)

@dataclass
class Assessment:
    name: str
    target: dict
    scope: dict
    notes: str = ""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: str = "planned"
    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)
    findings: list[dict] = field(default_factory=list)
    evidence: list[dict] = field(default_factory=list)
    kind: str = field(default="Assessment", init=False)
    def __post_init__(self):
        self.name=_name(self.name,"Assessment name")
        if self.status not in {"planned","in_progress","completed","archived"}:
            raise SecurityModelError("Invalid assessment status")
        if not isinstance(self.target, dict) or self.target.get("kind") != "Target":
            raise SecurityModelError("Assessment target must be a validated Target record")
        if not isinstance(self.scope, dict) or self.scope.get("kind") != "Scope":
            raise SecurityModelError("Assessment scope must be a validated Scope record")
        try:
            target_net = ipaddress.ip_network(self.target["network"], strict=False)
            allowed = [ipaddress.ip_network(item, strict=False) for item in self.scope["allowed"]]
            denied = [ipaddress.ip_network(item, strict=False) for item in self.scope.get("denied", ())]
        except (KeyError, TypeError, ValueError) as exc:
            raise SecurityModelError(f"Assessment contains malformed target/scope data: {exc}") from exc
        if not any(target_net.subnet_of(net) for net in allowed):
            raise SecurityModelError("Assessment target is outside the declared scope")
        if any(target_net.overlaps(net) for net in denied):
            raise SecurityModelError("Assessment target overlaps an explicitly denied range")
        self.notes = str(self.notes)
        self.findings = list(self.findings)
        self.evidence = list(self.evidence)
    def to_dict(self): return asdict(self)
