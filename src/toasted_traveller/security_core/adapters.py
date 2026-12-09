"""Extensible, fail-closed adapter registry for external security tools.

Adapters describe capabilities and dependency state. They never accept arbitrary shell
commands; concrete adapters own their argument construction and execution policy.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from importlib import metadata
import shutil, subprocess

@dataclass(frozen=True)
class AdapterInfo:
    name: str
    description: str
    executable: str
    capabilities: tuple[str, ...] = ()
    installed: bool = False
    version: str | None = None

class Adapter:
    name = "adapter"
    description = "External security tool adapter"
    executable = ""
    capabilities: tuple[str, ...] = ()
    version_args: tuple[str, ...] = ("--version",)
    def info(self):
        path=shutil.which(self.executable) if self.executable else None
        version=None
        if path:
            try:
                result=subprocess.run([path,*self.version_args],capture_output=True,text=True,timeout=3,check=False)
                version=(result.stdout or result.stderr).strip().splitlines()[0][:200] if (result.stdout or result.stderr).strip() else None
            except (OSError,subprocess.TimeoutExpired): pass
        return AdapterInfo(self.name,self.description,self.executable,self.capabilities,bool(path),version)

class NmapAdapter(Adapter):
    name="nmap"; description="Bounded network and service inventory"; executable="nmap"
    capabilities=("host-discovery","port-inventory","service-detection")

class TsharkAdapter(Adapter):
    name="tshark"; description="Offline packet-capture inspection"; executable="tshark"
    capabilities=("pcap-analysis","protocol-hierarchy")

class ZAPAdapter(Adapter):
    name="owasp-zap"; description="OWASP ZAP installation detection (API adapter planned)"; executable="zap.sh"
    capabilities=("web-testing",)

class AdapterRegistry:
    def __init__(self, include_builtins=True):
        self._adapters={}
        if include_builtins:
            for adapter in (NmapAdapter(),TsharkAdapter(),ZAPAdapter()): self.register(adapter)
    def register(self, adapter):
        if not isinstance(adapter,Adapter): raise TypeError("Adapters must subclass security_core.Adapter")
        key=str(adapter.name).strip().lower()
        if not key or key in self._adapters: raise ValueError(f"Adapter name is empty or already registered: {key!r}")
        self._adapters[key]=adapter
        return adapter
    def get(self,name):
        try:return self._adapters[str(name).lower()]
        except KeyError:raise KeyError(f"Unknown adapter: {name}") from None
    def inspect(self): return [self._adapters[k].info() for k in sorted(self._adapters)]
    def load_entry_points(self, group="toasted_traveller.adapters"):
        loaded=[]
        points=metadata.entry_points()
        selected=points.select(group=group) if hasattr(points,"select") else points.get(group,[])
        for point in selected:
            factory=point.load(); adapter=factory() if isinstance(factory,type) else factory
            self.register(adapter); loaded.append(adapter.name)
        return loaded
