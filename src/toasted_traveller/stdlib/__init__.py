"""Toast's standard library: which module holds which function."""
import math as _math

from . import crypto as _c, cube as _q, data as _d, lab as _l, live as _v, maths as _m, security as _s
from .crypto import *      # noqa: F401,F403  (kept so toasted_traveller.stdlib.<function> still works)
from .cube import *        # noqa: F401,F403
from .lab import *         # noqa: F401,F403
from .maths import *       # noqa: F401,F403
from ..native import Native
from ..security_core import legacy as _legacy, recon as _recon
from ..values import equal, stringify

SAMPLE_CASE = {"case": "TT-TRAINING-01", "mode": "FICTIONAL", "events": [
    {"time": "09:00", "event": "archive created"}, {"time": "09:14", "event": "file modified"},
    {"time": "09:20", "event": "access denied"}]}


def _cube_solved():
    return _q.cube_apply("")["solved"]


def _cube_parse(sequence):
    return [move[2] for move in _q.parse_moves(sequence)]


def standard_library():
    """Module name -> {function name: Python callable or constant}."""
    library = {
        "math": {"sqrt": _math.sqrt, "factorial": _m.safe_factorial, "is_prime": _m.is_prime, "factors": _m.factors,
                 "prime_factors": _m.prime_factors, "gcd": _m.gcd, "lcm": _m.lcm, "fibonacci": _m.fibonacci,
                 "comb": _m.combinations, "perm": _m.permutations, "mod_pow": _m.mod_pow, "pi": _math.pi, "e": _math.e,
                 "matrix_multiply": _m.matrix_multiply, "transpose": _m.matrix_transpose, "matrix_view": _m.matrix_view,
                 "sin": _math.sin, "cos": _math.cos, "tan": _math.tan, "log": _math.log, "log2": _math.log2,
                 "log10": _math.log10, "exp": _math.exp, "hypot": _math.hypot, "infinity": _math.inf},
        "crypto": {"rot": _c.rot, "caesar": _c.caesar, "atbash": _c.atbash, "vigenere": _c.vigenere,
                   "xor_text": _c.xor_text, "xor_hex": _c.xor_hex, "base64_encode": _c.b64encode,
                   "base64_decode": _c.b64decode, "base32_encode": _c.b32encode, "base32_decode": _c.b32decode,
                   "url_encode": _c.url_encode, "url_decode": _c.url_decode, "hex_encode": _c.hex_encode,
                   "hex_decode": _c.hex_decode, "binary_encode": _c.binary_encode, "binary_decode": _c.binary_decode,
                   "frequency": _c.frequency, "sha256": _c.sha256, "sha512": _c.sha512, "hmac_sha256": _c.hmac_sha256,
                   "secure_token": _c.secure_token, "compare": _c.hash_compare, "morse": _c.morse,
                   "morse_decode": _c.morse_decode, "caesar_crack": _c.caesar_crack, "decode_layers": _c.decode_layers},
        "cube": {"apply": _q.cube_apply, "inverse": _q.cube_inverse, "simplify": _q.cube_simplify,
                 "scramble": _q.cube_scramble, "solved": _cube_solved, "parse": _cube_parse,
                 "solve": _q.cube_solve_scramble, "solve_scramble": _q.cube_solve_scramble, "state": _q.cube_apply},
        "pentest": {"scan": _l.lab_scan, "port": _l.lab_port, "findings": _l.lab_findings,
                    "challenges": _l.challenge_list, "challenge": _l.lab_challenge, "hint": _l.lab_challenge_hint,
                    "submit": _l.lab_submit, "report": _l.lab_report},
        "puzzle": {"challenges": _l.challenge_list, "challenge": _l.lab_challenge, "hint": _l.oracle_hint,
                   "scramble": _q.cube_scramble, "cube_solve": _q.cube_solve_scramble},
        "logic": {"truth_table": _m.truth_table},
        "string": {"len": len, "upper": lambda s: str(s).upper(), "lower": lambda s: str(s).lower(),
                   "split": lambda s, sep=None: str(s).split(sep),
                   "join": lambda xs, sep="": str(sep).join(map(stringify, xs)),
                   "contains": lambda a, b: b in a if isinstance(a, str) else any(equal(x, b) for x in a)},
        "binary": {"to_hex": _c.hex_encode, "from_hex": _c.hex_decode, "to_binary": _c.binary_encode,
                   "from_binary": _c.binary_decode},
        "json": {"parse": _d.json_parse, "text": _d.json_text},
        "csv": {"parse": _d.csv_parse, "text": _d.csv_text},
        "re": {"test": _d.re_test, "find": _d.re_find, "find_all": _d.re_find_all, "replace": _d.re_replace,
               "split": _d.re_split},
        "time": {"now": _d.time_now, "stamp": _d.time_stamp, "format": _d.time_format, "add": _d.time_add,
                 "between": _d.time_between, "sleep": _d.time_sleep},
        "fs": _d.fs_functions(),
        "net": {"info": _s.net_info, "contains": _s.net_contains, "hosts": _s.net_hosts, "is_ip": _s.net_is_ip},
        "ioc": {"extract": _s.ioc_extract, "defang": _s.defang, "refang": _s.refang},
        "jwt": {"inspect": _s.jwt_inspect},
        "cvss": {"score": _s.cvss_score},
        "forensics": {"sample_report": lambda: SAMPLE_CASE, "hash": _c.sha256},
    }
    for name, members in _legacy.standard_security_library().items():
        library.setdefault(name, {}).update(members)
    library["recon"].update(inventory=_v.inventory, dns_lookup=_v.dns_lookup, tls_inspect=_v.tls_inspect, ports=_v.ports)
    library["web"].update(url_review=_recon.url_review, cookie_review=_recon.cookie_review,
                          openapi_review=_recon.openapi_review, fetch=_v.fetch)
    return library


LIVE = {"recon.inventory", "recon.dns_lookup", "recon.tls_inspect", "recon.ports", "web.fetch"}
WITH_VM = LIVE | {"fs." + name for name in ("read", "lines", "list", "exists", "write", "append")}
# Results of these are evidence: they are logged, and findings built on them cite them.
SOURCES = LIVE | {
    "fs.read", "fs.lines", "recon.parse_nmap_xml", "web.parse_burp_xml", "web.headers", "web.review", "web.url_review",
    "web.cookie_review", "web.openapi_review", "network.tshark_summary", "forensics.timeline", "forensics.sample_report",
    "opsec.review", "stego.inspect_text", "jwt.inspect", "ioc.extract", "pentest.scan", "pentest.findings",
    "pentest.report", "password.identify_hash", "password.audit"}
DERIVED = {"crypto", "binary", "json", "csv", "re", "string", "ioc", "stego", "forensics"}
TAKES_SEALED = {"password.audit", "password.wordlist_check", "crypto.sha256", "crypto.sha512", "crypto.hmac_sha256", "crypto.compare"}


def natives():
    """The library again, with each function wrapped for the VM."""
    out = {}
    for module, members in standard_library().items():
        out[module] = {}
        for name, value in members.items():
            full = f"{module}.{name}"
            if not callable(value):
                out[module][name] = value
                continue
            sealed = full in TAKES_SEALED
            out[module][name] = Native(full, _unsealing(value) if sealed else value, vm=full in WITH_VM, live=full in LIVE,
                                       source=full in SOURCES, derive=module in DERIVED, sealed=sealed)
    return out


def _unsealing(fn):
    """Let a function use a secret without its Toast caller ever seeing it."""
    import functools
    from ..values import Sealed

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        opened = [a.reveal() if isinstance(a, Sealed) else a for a in args]
        return fn(*opened, **{k: v.reveal() if isinstance(v, Sealed) else v for k, v in kwargs.items()})
    return wrapper
