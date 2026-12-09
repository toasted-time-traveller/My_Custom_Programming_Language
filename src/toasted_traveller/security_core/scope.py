"""Fail-closed scope policy for all active Toast adapters."""
import ipaddress
from .models import SecurityModelError

def is_address_in_scope(address, scope) -> bool:
    try: ip=ipaddress.ip_address(str(address))
    except ValueError: return False
    allowed=any(ip in ipaddress.ip_network(n) for n in scope.allowed)
    denied=any(ip in ipaddress.ip_network(n) for n in scope.denied)
    return allowed and not denied

def validate_target(target, scope, require_authorised=True) -> str:
    if not getattr(target,"kind",None)=="Target" or not getattr(scope,"kind",None)=="Scope":
        raise SecurityModelError("Expected validated Target and Scope records")
    if require_authorised and not scope.authorised:
        raise SecurityModelError("Live activity requires authorised=true after permission has been obtained")
    net=ipaddress.ip_network(target.network, strict=False)
    # Every address in the target network must be covered by a single allow network.
    if not any(net.subnet_of(ipaddress.ip_network(item)) for item in scope.allowed):
        raise SecurityModelError(f"Target {target.address} is outside the declared allow-list")
    # Any overlap with a deny range blocks the whole target, not just individual hosts.
    if any(net.overlaps(ipaddress.ip_network(item)) for item in scope.denied):
        raise SecurityModelError(f"Target {target.address} overlaps an explicitly denied range")
    return str(net.network_address) if net.prefixlen == net.max_prefixlen else str(net)
