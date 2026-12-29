"""net, ioc, jwt and cvss: offline analysis helpers. Nothing here opens a connection."""
import base64
import ipaddress
import json
import math
import re

from .data import _moment


# --- net ----------------------------------------------------------------------
def _network(text):
    try:
        return ipaddress.ip_network(str(text).strip(), strict=False)
    except ValueError:
        raise ValueError(f"'{text}' is not an IP address or CIDR range") from None


def net_info(text):
    """Describe an IP address or CIDR range."""
    net = _network(text)
    return {"network": str(net), "version": net.version, "prefix": net.prefixlen, "addresses": net.num_addresses,
            "first": str(net[0]), "last": str(net[-1]), "netmask": str(net.netmask), "private": net.is_private,
            "loopback": net.is_loopback, "multicast": net.is_multicast, "global": net.is_global}


def net_contains(network, address):
    """Is the whole address or range inside the network?"""
    outer, inner = _network(network), _network(address)
    return outer.version == inner.version and inner.subnet_of(outer)


def net_hosts(network):
    """Every usable address in a range of up to 65,536."""
    net = _network(network)
    if net.num_addresses > 65536:
        raise ValueError("that range has more than 65,536 addresses")
    return [str(ip) for ip in net.hosts()]


def net_is_ip(text):
    """Is this text a single IP address?"""
    try:
        ipaddress.ip_address(str(text).strip())
        return True
    except ValueError:
        return False


# --- ioc ----------------------------------------------------------------------
def defang(text):
    """Make addresses and links safe to paste: hxxps://evil[.]example"""
    text = re.sub(r"(?i)\bhttp(s?)://", lambda m: f"hxxp{m.group(1)}://", str(text))
    text = re.sub(r"(?<=\w)@(?=\w)", "[@]", text)
    return re.sub(r"(?<=\w)\.(?=\w)", "[.]", text)


def refang(text):
    """Undo defanging."""
    text = re.sub(r"(?i)\bhxxp(s?)(?=://|\[:)", lambda m: f"http{m.group(1)}", str(text))
    for safe, real in (("[.]", "."), ("(.)", "."), ("[dot]", "."), ("[@]", "@"), ("[at]", "@"), ("[://]", "://"), ("[:]", ":")):
        text = text.replace(safe, real)
    return text


HASHES = {32: "md5", 40: "sha1", 64: "sha256", 128: "sha512"}
FILE_SUFFIXES = {"exe", "dll", "txt", "log", "php", "html", "js", "json", "xml", "zip", "pdf", "doc", "docx", "xls", "xlsx",
                 "png", "jpg", "gif", "css", "py", "sh", "bat", "ps1", "conf", "bak", "yml", "yaml", "toast", "local", "service"}


def ioc_extract(text):
    """Pull IP addresses, domains, URLs, emails, hashes and CVE ids out of text."""
    text = refang(text)
    unique = lambda items: list(dict.fromkeys(items))
    ips = []
    for word in re.findall(r"(?<![\w.])\d{1,3}(?:\.\d{1,3}){3}(?![\w]|\.\d)|(?<![\w:])[0-9A-Fa-f:]*:[0-9A-Fa-f:]*:[0-9A-Fa-f:]*(?![\w:])", text):
        if net_is_ip(word):
            ips.append(word)
    urls = [u.rstrip(".,;:!?)'\"") for u in re.findall(r"(?i)\bhttps?://[^\s<>\"'\]}]+", text)]
    emails = re.findall(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+", text)
    names = re.findall(r"(?i)(?<![\w.@-])(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,24}(?![\w-])", text)
    domains = [n.lower() for n in names if n.rsplit(".", 1)[1].lower() not in FILE_SUFFIXES]
    domains += [e.split("@", 1)[1].lower() for e in emails]
    hashes = [{"type": HASHES[len(h)], "value": h.lower()} for h in unique(re.findall(r"(?<!\w)[0-9A-Fa-f]{32,128}(?!\w)", text)) if len(h) in HASHES]
    return {"ips": unique(ips), "domains": unique(domains), "urls": unique(urls), "emails": unique(emails),
            "hashes": hashes, "cves": unique(c.upper() for c in re.findall(r"(?i)\bCVE-\d{4}-\d{4,7}\b", text))}


# --- jwt ----------------------------------------------------------------------
def _segment(part, label):
    try:
        value = json.loads(base64.b64decode(part + "=" * (-len(part) % 4), altchars=b"-_", validate=True))
    except (ValueError, UnicodeDecodeError):
        raise ValueError(f"the {label} is not valid base64url JSON") from None
    if not isinstance(value, dict):
        raise ValueError(f"the {label} is not a JSON object")
    return value


def jwt_inspect(token, now=None):
    """Decode a JWT and point out risky settings. The signature is NOT verified."""
    parts = str(token).strip().removeprefix("Bearer ").split(".")
    if len(parts) != 3:
        raise ValueError("a signed JWT has three parts separated by dots")
    header, claims, issues = _segment(parts[0], "header"), _segment(parts[1], "payload"), []

    def issue(severity, text):
        issues.append({"severity": severity, "issue": text})

    algorithm = str(header.get("alg", ""))
    if algorithm.lower() in ("none", ""):
        issue("critical", "The token declares no signature algorithm (alg: none)")
    elif algorithm.upper().startswith("HS"):
        issue("info", "Signed with a shared secret; a weak secret can be guessed offline")
    if not parts[2]:
        issue("critical", "The signature is empty")
    for name in ("jku", "x5u", "jwk"):
        if name in header:
            issue("medium", f"The header carries '{name}'; the server must not trust keys supplied by the token")
    moment = _moment(now).timestamp() if now is not None else _moment(__import__("time").time()).timestamp()
    expiry = claims.get("exp")
    if not isinstance(expiry, (int, float)) or isinstance(expiry, bool):
        issue("medium", "The token never expires (no exp claim)")
    elif expiry < moment:
        issue("info", "The token has expired")
    elif isinstance(claims.get("iat"), (int, float)) and expiry - claims["iat"] > 30 * 86400:
        issue("low", "The token is valid for more than 30 days")
    for name in ("iss", "aud"):
        if name not in claims:
            issue("low", f"No {name} claim")
    secrets = [k for k in claims if re.search(r"(?i)passw|secret|api_?key|card", k)]
    if secrets:
        issue("high", f"The payload is readable by anyone and holds: {', '.join(secrets)}")
    return {"kind": "JWTReview", "header": header, "claims": claims, "issues": issues,
            "note": "Decoded only. The signature was not verified."}


# --- cvss ---------------------------------------------------------------------
WEIGHTS = {
    "AV": {"N": .85, "A": .62, "L": .55, "P": .2}, "AC": {"L": .77, "H": .44},
    "PR": {"N": .85, "L": .62, "H": .27}, "UI": {"N": .85, "R": .62}, "S": {"U": 0, "C": 1},
    "C": {"H": .56, "L": .22, "N": 0}, "I": {"H": .56, "L": .22, "N": 0}, "A": {"H": .56, "L": .22, "N": 0},
}


def _round_up(value):
    """The specification's round-up, which avoids floating-point surprises."""
    scaled = round(value * 100000)
    return scaled / 100000 if scaled % 10000 == 0 else (math.floor(scaled / 10000) + 1) / 10


def cvss_score(vector):
    """Score a CVSS 3.0 or 3.1 base vector, such as CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"""
    head, *parts = str(vector).strip().split("/")
    if head not in ("CVSS:3.0", "CVSS:3.1"):
        raise ValueError("the vector must start with CVSS:3.0/ or CVSS:3.1/")
    values = {}
    for part in parts:
        name, _, choice = part.partition(":")
        if name in values:
            raise ValueError(f"{name} appears twice")
        if name not in WEIGHTS:
            raise ValueError(f"'{name}' is not a base metric; only base scores are supported")
        if choice not in WEIGHTS[name]:
            raise ValueError(f"{name} cannot be '{choice}'; use one of {', '.join(WEIGHTS[name])}")
        values[name] = choice
    missing = [n for n in WEIGHTS if n not in values]
    if missing:
        raise ValueError(f"missing metrics: {', '.join(missing)}")
    w = {name: WEIGHTS[name][choice] for name, choice in values.items()}
    changed = values["S"] == "C"
    if changed:
        w["PR"] = {"N": .85, "L": .68, "H": .5}[values["PR"]]
    base = 1 - (1 - w["C"]) * (1 - w["I"]) * (1 - w["A"])
    impact = 7.52 * (base - .029) - 3.25 * (base - .02) ** 15 if changed else 6.42 * base
    ease = 8.22 * w["AV"] * w["AC"] * w["PR"] * w["UI"]
    score = 0.0 if impact <= 0 else _round_up(min((1.08 if changed else 1) * (impact + ease), 10))
    severity = "info" if score == 0 else "low" if score < 4 else "medium" if score < 7 else "high" if score < 9 else "critical"
    return {"score": score, "severity": severity, "vector": str(vector).strip()}
