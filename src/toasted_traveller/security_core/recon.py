"""Reconnaissance and web-security analysis helpers for Toast 0.5.0.

Static analyzers are offline. DNS and TLS helpers are opt-in and require an
explicit authorised domain allow-list; they never follow redirects or scan ports.
"""
from __future__ import annotations
import ipaddress, json, re, socket, ssl
from urllib.parse import urlsplit

class ReconError(ValueError): pass

def _authorise_domain(host: str, allowed, authorised: bool) -> str:
    if not authorised:
        raise ReconError("Live DNS/TLS activity requires authorised=true and permission from the domain owner")
    name = str(host).strip().rstrip('.').encode('idna').decode('ascii').lower()
    if not name or len(name) > 253 or any(not p or len(p) > 63 for p in name.split('.')):
        raise ReconError("Invalid DNS hostname")
    try: ipaddress.ip_address(name)
    except ValueError: pass
    else: raise ReconError("Expected a DNS hostname, not an IP address")
    entries = [str(x).strip().rstrip('.').encode('idna').decode('ascii').lower() for x in (allowed or [])]
    if not any(name == x or name.endswith('.' + x) for x in entries):
        raise ReconError(f"Hostname {name!r} is outside the declared domain allow-list")
    return name

def dns_lookup(host, allowed_domains, authorised=False):
    """Resolve A/AAAA via the system resolver, bounded to explicitly allowed domains."""
    name = _authorise_domain(host, allowed_domains, authorised)
    try:
        rows = socket.getaddrinfo(name, None, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ReconError(f"DNS resolution failed: {exc}") from exc
    addresses = sorted({row[4][0] for row in rows}, key=lambda x: (ipaddress.ip_address(x).version, ipaddress.ip_address(x)))
    return {"kind":"DNSResult", "hostname":name, "addresses":addresses, "count":len(addresses), "resolver":"system", "note":"A/AAAA address resolution only; no port scan was performed."}

def tls_inspect(host, allowed_domains, authorised=False, port=443, timeout=5, address=None):
    """Fetch and summarise the peer TLS certificate; no HTTP request is sent.

    `address` pins the connection to an address the caller has already checked.
    """
    name = _authorise_domain(host, allowed_domains, authorised)
    port = int(port)
    if not 1 <= port <= 65535: raise ReconError("Port must be between 1 and 65535")
    timeout = max(1.0, min(float(timeout), 10.0))
    context = ssl.create_default_context()
    try:
        with socket.create_connection((address or name, port), timeout=timeout) as raw:
            with context.wrap_socket(raw, server_hostname=name) as conn:
                cert = conn.getpeercert()
                cipher = conn.cipher()
                version = conn.version()
    except (OSError, ssl.SSLError) as exc:
        raise ReconError(f"TLS inspection failed: {exc}") from exc
    def flatten(items):
        return {k: v for group in items for k, v in group}
    subject = flatten(cert.get('subject', ()))
    issuer = flatten(cert.get('issuer', ()))
    return {"kind":"TLSResult", "hostname":name, "port":port, "protocol":version,
            "cipher":cipher[0] if cipher else None, "subject":subject, "issuer":issuer,
            "not_before":cert.get('notBefore'), "not_after":cert.get('notAfter'),
            "subject_alt_names":[v for k,v in cert.get('subjectAltName', ()) if k == 'DNS'],
            "verified_by_system_trust":True}

def url_review(value):
    """Offline URL hygiene review. Does not fetch the URL."""
    raw = str(value).strip()
    try: parts = urlsplit(raw)
    except ValueError as exc: raise ReconError(f"Invalid URL: {exc}") from exc
    issues=[]
    if parts.scheme not in ('https','http'): issues.append({"severity":"high","issue":"Non-web or missing URL scheme"})
    if parts.scheme == 'http': issues.append({"severity":"high","issue":"Cleartext HTTP","remediation":"Use HTTPS and redirect HTTP to HTTPS."})
    if not parts.hostname: issues.append({"severity":"high","issue":"Missing hostname"})
    if parts.username or parts.password: issues.append({"severity":"high","issue":"Credentials embedded in URL"})
    if parts.fragment: issues.append({"severity":"info","issue":"URL contains a fragment; fragments are not sent in HTTP requests"})
    if re.search(r'(?i)(token|secret|password|api[_-]?key)=', parts.query): issues.append({"severity":"medium","issue":"Query string may contain a secret","remediation":"Avoid putting credentials in URLs; URLs commonly enter logs and browser history."})
    try: port=parts.port
    except ValueError: port=None; issues.append({"severity":"high","issue":"Invalid port"})
    return {"kind":"URLReview","url":raw,"scheme":parts.scheme,"hostname":parts.hostname,"port":port or (443 if parts.scheme=='https' else 80 if parts.scheme=='http' else None),"path":parts.path or '/',"query_parameter_names":[k.split('=')[0] for k in parts.query.split('&') if k],"issues":issues,"note":"Static parsing only; no network request was made."}

def cookie_review(set_cookie_headers):
    """Review one or more Set-Cookie header values without storing cookie values."""
    if isinstance(set_cookie_headers, str): set_cookie_headers=[set_cookie_headers]
    if not isinstance(set_cookie_headers,(list,tuple)): raise ReconError("cookie_review expects a string or list of Set-Cookie values")
    results=[]
    for raw in set_cookie_headers:
        text=str(raw); parts=[p.strip() for p in text.split(';')]; name=parts[0].split('=',1)[0].strip() if parts else ''
        attrs={p.split('=',1)[0].strip().lower():p.split('=',1)[1].strip() if '=' in p else True for p in parts[1:]}
        issues=[]
        if 'secure' not in attrs: issues.append('Missing Secure')
        if 'httponly' not in attrs: issues.append('Missing HttpOnly')
        if 'samesite' not in attrs: issues.append('Missing SameSite')
        elif str(attrs['samesite']).lower() not in ('strict','lax','none'): issues.append('Invalid SameSite value')
        if str(attrs.get('samesite','')).lower()=='none' and 'secure' not in attrs: issues.append('SameSite=None requires Secure in modern browsers')
        results.append({"cookie_name":name,"attributes":sorted(attrs),"issues":issues})
    return {"kind":"CookieReview","cookies":results,"count":len(results),"note":"Cookie values are deliberately omitted."}

def openapi_review(document):
    """Offline structural review of OpenAPI JSON (YAML is not parsed)."""
    try: spec=json.loads(document) if isinstance(document,str) else document
    except (ValueError,TypeError) as exc: raise ReconError("OpenAPI input must be a JSON document or parsed map") from exc
    if not isinstance(spec,dict): raise ReconError("OpenAPI document must be an object")
    issues=[]; paths=spec.get('paths',{})
    if not isinstance(paths,dict): raise ReconError("OpenAPI paths must be an object")
    if not spec.get('security') and not any(isinstance(v,dict) and v.get('security') for v in paths.values()):
        issues.append({"severity":"medium","issue":"No global or operation-level security requirement declared"})
    if not spec.get('servers'): issues.append({"severity":"info","issue":"No servers declared"})
    operations=[]; unsecured=[]
    for path,item in paths.items():
        if not isinstance(item,dict): continue
        for method,op in item.items():
            if method.lower() not in ('get','post','put','patch','delete','options','head','trace') or not isinstance(op,dict): continue
            operations.append({"method":method.upper(),"path":path,"operation_id":op.get('operationId')})
            if not op.get('security', spec.get('security')): unsecured.append({"method":method.upper(),"path":path})
            if method.lower()=='get' and 'requestBody' in op:
                issues.append({"severity":"low","issue":"GET operation declares a request body","path":path})
    if unsecured: issues.append({"severity":"medium","issue":"Operations without declared security requirements","operations":unsecured})
    return {"kind":"OpenAPIReview","version":spec.get('openapi'),"title":spec.get('info',{}).get('title') if isinstance(spec.get('info'),dict) else None,"operation_count":len(operations),"operations":operations,"issues":issues,"note":"Static specification review only; declared security is not proof of effective access control."}
