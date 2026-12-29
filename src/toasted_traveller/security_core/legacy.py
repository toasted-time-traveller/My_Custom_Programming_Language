"""Toast security domain: typed assessment records, offline analyzers and opt-in tool adapters.

Network activity is disabled by default. The Nmap adapter only runs after the caller
supplies an explicit CIDR/IP allow-list and a target inside it. It performs a bounded
service inventory (no NSE scripts, brute force, exploitation or evasion).
"""
from __future__ import annotations
import ipaddress, json, os, re, shutil, subprocess, xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

class SecurityError(ValueError): pass

def target(name, address, description=""):
    address=str(address).strip()
    try: net=ipaddress.ip_network(address, strict=False)
    except ValueError as e: raise SecurityError(f"Target address must be an IP or CIDR: {e}")
    if net.version not in (4,6): raise SecurityError("Unsupported address family")
    return {"kind":"Target","name":str(name),"address":address,"network":str(net),"description":str(description)}

def scope(name, allowed=None, authorised=False, notes="", denied=None, domains=None, expires=None, max_requests=None, rate=None):
    """A record of what may be tested. Give IP ranges, domains or both."""
    from ..policy import normalise_domain, parse_time
    if allowed is not None and not isinstance(allowed,(list,tuple)): raise SecurityError("allow must be a list of IP addresses or CIDR ranges")
    if domains is not None and not isinstance(domains,(list,tuple)): raise SecurityError("domains must be a list of domain names")
    if not allowed and not domains: raise SecurityError("Scope requires at least one IP/CIDR allow-list entry or domain")
    if type(authorised) is not bool: raise SecurityError("authorised must be a boolean")
    def networks(items,label):
        out=[]
        for item in items or []:
            try: n=ipaddress.ip_network(str(item), strict=False)
            except ValueError as e: raise SecurityError(f"Invalid {label} entry {item!r}: {e}")
            if n.version==4 and n.prefixlen<24: raise SecurityError(f"IPv4 {label} entries broader than /24 are refused")
            if n.version==6 and n.prefixlen<120: raise SecurityError(f"IPv6 {label} entries broader than /120 are refused")
            out.append(str(n))
        return out
    names=[]
    for item in domains or []:
        text=normalise_domain(str(item).removeprefix("*."))
        if "." not in text and text!="localhost": raise SecurityError(f"Domain {item!r} is too broad; name a registered domain")
        names.append(text)
    if expires is not None: parse_time(expires); expires=str(expires)
    if max_requests is not None and (type(max_requests) is not int or max_requests<1): raise SecurityError("max_requests must be a whole number above zero")
    if rate is not None and (isinstance(rate,bool) or not isinstance(rate,(int,float)) or not 0<rate<=100): raise SecurityError("rate must be between 0 and 100 requests a second")
    return {"kind":"Scope","name":str(name),"allowed":networks(allowed,"scope"),"denied":networks(denied,"deny-list"),"authorised":authorised,"notes":str(notes),"domains":names,"expires":expires,"max_requests":max_requests,"rate":rate}

def in_scope(address, sc):
    try: ip=ipaddress.ip_address(str(address))
    except ValueError: return False
    return any(ip in ipaddress.ip_network(n) for n in sc.get('allowed',[])) and not any(ip in ipaddress.ip_network(n) for n in sc.get('denied',[]))

def require_scope(t, sc):
    if not isinstance(t,dict) or t.get('kind')!='Target': raise SecurityError("Expected a Target created by security.target()")
    if not isinstance(sc,dict) or sc.get('kind')!='Scope': raise SecurityError("Expected a Scope created by security.scope()")
    if not sc.get('authorised'): raise SecurityError("Live activity requires scope(..., authorised=true) after you have permission")
    # Records are ordinary mutable Toast maps, so re-apply scope()'s own validation
    # (width limits included) rather than trusting what the map says now.
    sc=scope(sc.get('name',''),sc.get('allowed'),sc.get('authorised'),sc.get('notes',''),sc.get('denied'),sc.get('domains'),sc.get('expires'))
    # Require the complete target network to be contained by one declared network.
    tn=ipaddress.ip_network(t['network'],strict=False)
    if not any(tn.subnet_of(ipaddress.ip_network(n)) for n in sc['allowed']):
        raise SecurityError(f"Target {t['address']} is outside the declared scope")
    if any(tn.overlaps(ipaddress.ip_network(n)) for n in sc.get('denied',[])):
        raise SecurityError(f"Target {t['address']} overlaps an explicitly denied range")
    return str(tn.network_address) if tn.prefixlen==tn.max_prefixlen else str(tn)

def finding(title, severity, category, description, evidence=None, remediation=""):
    sev=str(severity).lower()
    if sev not in ('info','low','medium','high','critical'): raise SecurityError("Severity must be info, low, medium, high or critical")
    return {"kind":"Finding","title":str(title),"severity":sev,"category":str(category),"description":str(description),"evidence":evidence if evidence is not None else {},"remediation":str(remediation),"confidence":"unknown","status":"open"}

def evidence(source, content, observed_at=None, sha256=None):
    import hashlib
    raw=content if isinstance(content,bytes) else str(content).encode()
    return {"kind":"Evidence","source":str(source),"observed_at":observed_at or datetime.now(timezone.utc).isoformat(),"sha256":sha256 or hashlib.sha256(raw).hexdigest(),"size":len(raw),"content":content.decode(errors='replace') if isinstance(content,bytes) else str(content)}

def report(title, target_obj=None, findings=None, evidence_items=None, notes=""):
    fs=list(findings or []); ev=list(evidence_items or [])
    counts={s:sum(1 for f in fs if f.get('severity')==s) for s in ('critical','high','medium','low','info')}
    return {"kind":"Report","title":str(title),"target":target_obj,"created_at":datetime.now(timezone.utc).isoformat(),"findings":fs,"evidence":ev,"severity_counts":counts,"notes":str(notes)}

def report_markdown(rep):
    lines=[f"# {rep.get('title','Security assessment')}","",f"- Created: {rep.get('created_at','')}",f"- Target: {(rep.get('target') or {}).get('name','Not specified')}","", "## Findings"]
    if not rep.get('findings'): lines.append("No findings recorded.")
    for i,f in enumerate(rep.get('findings',[]),1):
        lines += [f"### {i}. [{f.get('severity','info').upper()}] {f.get('title','Untitled')}",f"**Category:** {f.get('category','')}","",f.get('description',''),"",f"**Remediation:** {f.get('remediation','Not supplied')}",""]
    lines += ["## Evidence",""]
    for e in rep.get('evidence',[]): lines.append(f"- `{e.get('sha256','')}` — {e.get('source','')} ({e.get('size',0)} bytes)")
    if rep.get('notes'): lines += ["", "## Notes", "", rep['notes']]
    return '\n'.join(lines)

def web_headers(headers):
    if not isinstance(headers,dict): raise SecurityError("web.headers expects a map of response headers")
    h={str(k).lower():str(v) for k,v in headers.items()}; out=[]
    checks=[('strict-transport-security','high','Missing HSTS header','Enable HSTS after confirming HTTPS is correctly deployed.'),('content-security-policy','medium','Missing Content-Security-Policy','Deploy a restrictive CSP and test it before enforcement.'),('x-content-type-options','low','Missing X-Content-Type-Options','Set X-Content-Type-Options: nosniff.'),('referrer-policy','low','Missing Referrer-Policy','Set an explicit policy such as strict-origin-when-cross-origin.'),('permissions-policy','info','Missing Permissions-Policy','Disable browser features the application does not need.')]
    for key,sev,title,fix in checks:
        if key not in h: out.append(finding(title,sev,'web-headers',f"Response did not include {key}.",{"header":key},fix))
    server=h.get('server') or h.get('x-powered-by')
    if server: out.append(finding('Technology banner disclosure','low','information-disclosure',f"Response exposes {server!r}.",{"header_value":server},'Minimise unnecessary version and framework disclosure.'))
    return out

def web_review(request_text, response_text=""):
    req=str(request_text); res=str(response_text); out=[]
    if re.search(r'(?i)(password|token|secret|api[_-]?key)=',req): out.append(finding('Potential secret in request','medium','web-review','Request text appears to contain a credential-like parameter.',{},'Use synthetic data in reports; rotate exposed credentials and avoid logging secrets.'))
    cookies=re.findall(r'(?im)^\s*set-cookie:(.*)$',res)
    if any(not re.search(r'(?i);\s*secure\s*(;|$)',c) for c in cookies): out.append(finding('Cookie Secure attribute not observed','medium','web-review','A Set-Cookie header is present but Secure was not observed.',{},'Set Secure, HttpOnly and an appropriate SameSite policy where applicable.'))
    if re.search(r'(?i)\b(stack trace|traceback|sql syntax|exception at)\b',res): out.append(finding('Verbose error response','medium','information-disclosure','Response appears to expose diagnostic details.',{},'Return generic client errors and keep diagnostics in protected server logs.'))
    return out

def identify_hash(value):
    s=str(value).strip()
    patterns=[('argon2','^\\$argon2(id|i|d)\\$'),('bcrypt','^\\$2[aby]\\$'),('scrypt','^\\$scrypt\\$'),('md5','^[a-fA-F0-9]{32}$'),('sha1','^[a-fA-F0-9]{40}$'),('sha256','^[a-fA-F0-9]{64}$'),('sha512','^[a-fA-F0-9]{128}$')]
    matches=[name for name,pat in patterns if re.search(pat,s)]
    return {"input_length":len(s),"candidates":matches,"confidence":"format-only; not proof of algorithm" if matches else "unknown"}

def password_audit(password):
    p=str(password); classes=sum(bool(re.search(x,p)) for x in (r'[a-z]',r'[A-Z]',r'\d',r'[^A-Za-z0-9]'))
    common={'password','password1','123456','123456789','qwerty','letmein','admin','welcome','iloveyou'}
    entropy=len(p)*(__import__('math').log2(sum((26 if re.search(r'[a-z]',p) else 0,26 if re.search(r'[A-Z]',p) else 0,10 if re.search(r'\d',p) else 0, symbol_pool(p)))) if p else 0)
    issues=[]
    if len(p)<12: issues.append('Shorter than 12 characters')
    if p.lower() in common: issues.append('Matches a commonly used password')
    if re.search(r'(.)\1{3,}',p): issues.append('Contains a run of four or more repeated characters')
    return {"length":len(p),"character_classes":classes,"estimated_entropy_bits":round(entropy,1),"issues":issues,"assessment":"weak" if issues or entropy<50 else "stronger; still use a unique password and MFA","note":"Entropy is a rough upper-bound estimate, not a crack-time prediction."}

def symbol_pool(p): return 32 if re.search(r'[^A-Za-z0-9]',p) else 0

def parse_nmap_xml(xml_text):
    root=ET.fromstring(xml_text); hosts=[]
    for host in root.findall('host'):
        addr=next((a.get('addr') for a in host.findall('address') if a.get('addrtype') in ('ipv4','ipv6')),None)
        ports=[]
        for p in host.findall('./ports/port'):
            state=p.find('state'); svc=p.find('service')
            ports.append({"port":int(p.get('portid')),"protocol":p.get('protocol'),"state":state.get('state') if state is not None else 'unknown',"service":svc.get('name') if svc is not None else None,"product":svc.get('product') if svc is not None else None,"version":svc.get('version') if svc is not None else None})
        hosts.append({"address":addr,"status":(host.find('status').get('state') if host.find('status') is not None else 'unknown'),"ports":ports})
    return {"kind":"NmapInventory","hosts":hosts,"host_count":len(hosts),"port_count":sum(len(h['ports']) for h in hosts),"source":"Nmap XML"}

def nmap_inventory(t, sc, timeout=120):
    host=require_scope(t,sc)
    if not shutil.which('nmap'): raise SecurityError("Nmap is not installed or not on PATH")
    timeout=max(10,min(int(timeout),300))
    # Fixed arguments only: no caller-supplied flags, scripts, shell or arbitrary command execution.
    cmd=['nmap','-sV','-T3','--top-ports','1000','-oX','-',host]
    try: proc=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout,check=False)
    except subprocess.TimeoutExpired: raise SecurityError(f"Nmap exceeded the {timeout}s timeout")
    if proc.returncode not in (0,1): raise SecurityError(f"Nmap failed (exit {proc.returncode}): {proc.stderr[-1000:]}")
    return parse_nmap_xml(proc.stdout)

def tshark_summary(path):
    if not shutil.which('tshark'): raise SecurityError("tshark is not installed or not on PATH")
    p=Path(str(path)).expanduser()
    if not p.is_file(): raise SecurityError("Capture file does not exist")
    if p.stat().st_size>100*1024*1024: raise SecurityError("Capture exceeds the 100 MiB analysis limit")
    cmd=['tshark','-r',str(p),'-q','-z','io,phs']
    try:r=subprocess.run(cmd,capture_output=True,text=True,timeout=60,check=False)
    except subprocess.TimeoutExpired: raise SecurityError("tshark exceeded the 60s timeout")
    if r.returncode: raise SecurityError(f"tshark failed: {r.stderr[-1000:]}")
    return {"kind":"PacketHierarchy","file":p.name,"summary":r.stdout[:30000],"note":"Summary only; inspect the capture and validate conclusions independently."}

def strings_extract(text, minimum=4):
    minimum=max(2,min(int(minimum),64)); return re.findall(rf"[ -~]{{{minimum},}}",str(text))[:5000]

def timeline(events):
    if not isinstance(events,list): raise SecurityError("timeline expects a list of event maps")
    rows=[]
    for e in events:
        if not isinstance(e,dict) or 'timestamp' not in e: raise SecurityError("Each timeline event needs a timestamp")
        rows.append(dict(e))
    return sorted(rows,key=lambda x:str(x['timestamp']))

def opsec_review(events):
    if not isinstance(events,list): raise SecurityError("opsec.review expects a list of log/event maps")
    patterns={'failed-auth':'failed password|authentication failure|login failed','privilege-change':'sudo:|su:|privilege','persistence':'cron|systemd|scheduled task|startup','remote-access':'sshd|rdp|vpn|remote desktop'}
    hits=[]
    for e in events:
        line=str(e.get('message',e))
        for category,pat in patterns.items():
            if re.search(pat,line,re.I): hits.append({"category":category,"event":e})
    return {"events_reviewed":len(events),"indicators":hits,"note":"Heuristic triage only; not proof of compromise."}

def exploit_catalog():
    return [
      {"id":"SQLI-01","name":"SQL injection mechanics","mode":"explanation/simulation","lesson":"Unsafe query construction can alter query structure.","defence":"Parameterized queries, least-privilege DB accounts, safe error handling."},
      {"id":"XSS-01","name":"Cross-site scripting mechanics","mode":"explanation/simulation","lesson":"Untrusted data interpreted as active browser content can execute in a user's origin.","defence":"Context-aware output encoding, safe templating, CSP as defence-in-depth."},
      {"id":"AUTH-01","name":"Broken access control","mode":"case study","lesson":"Authentication does not imply authorisation for every object.","defence":"Server-side object-level authorization and negative tests."},
      {"id":"LPE-01","name":"Privilege escalation review","mode":"local checklist","lesson":"Misconfigured permissions, services and credentials can cross trust boundaries.","defence":"Patch, minimise privileges, audit writable paths and service identities."},
    ]

def linux_checklist():
    return ["Review sudoers and privileged group membership","Inspect SUID/SGID files and file capabilities","Check writable service units and scripts","Review cron/systemd timers and ownership","Inspect exposed secrets and backup files","Verify kernel and package patch levels","Record evidence and validate each observation"]

def standard_security_library():
    return {
      'security':{'target':target,'scope':scope,'in_scope':in_scope,'finding':finding,'evidence':evidence,'report':report,'report_markdown':report_markdown,'require_scope':require_scope,'assessment_create':create_assessment,'assessment_list':list_assessments,'assessment_get':get_assessment,'assessment_add_finding':add_assessment_finding,'assessment_add_evidence':add_assessment_evidence,'assessment_status':set_assessment_status},
      'recon':{'inventory':nmap_inventory,'parse_nmap_xml':parse_nmap_xml,'scope_check':in_scope},
      'web':{'headers':web_headers,'review':web_review,'parse_burp_xml':parse_burp_xml},
      'password':{'identify_hash':identify_hash,'audit':password_audit,'wordlist_check':wordlist_check},
      'exploit':{'catalog':exploit_catalog},
      'privilege':{'linux_checklist':linux_checklist},
      'forensics':{'timeline':timeline,'strings':strings_extract},
      'network':{'tshark_summary':tshark_summary},
      'stego':{'strings':strings_extract,'inspect_text':lambda s:{'length':len(str(s)),'printable_ratio':round(sum(c.isprintable() for c in str(s))/max(1,len(str(s))),3),'strings':strings_extract(s)}},
      'opsec':{'review':opsec_review},
    }

def parse_burp_xml(xml_text):
    """Import a Burp Suite XML issue export; no Burp API connection is made."""
    root=ET.fromstring(str(xml_text)); issues=[]
    for item in root.findall('.//issue'):
        def get(tag):
            node=item.find(tag)
            return ''.join(node.itertext()).strip() if node is not None else ''
        issues.append({"name":get('name'),"severity":get('severity').lower(),"confidence":get('confidence').lower(),"host":get('host'),"path":get('path'),"issue_background":get('issueBackground'),"remediation":get('remediationBackground'),"request_response":get('requestresponse')[:4000]})
    return {"kind":"BurpImport","issues":issues,"count":len(issues),"source":"Burp XML export"}

def wordlist_check(digest, candidates, algorithm='sha256'):
    import hashlib, hmac
    algorithm=str(algorithm).lower()
    if algorithm not in ('md5','sha1','sha256','sha512'): raise SecurityError("Supported unsalted digest algorithms: md5, sha1, sha256, sha512")
    if not isinstance(candidates,list) or len(candidates)>100000: raise SecurityError("Supply a list of at most 100,000 candidate strings")
    wanted=str(digest).lower(); matches=[]
    for candidate in candidates:
        actual=hashlib.new(algorithm,str(candidate).encode()).hexdigest()
        if hmac.compare_digest(actual,wanted): matches.append(str(candidate))
    return {"algorithm":algorithm,"candidates_tested":len(candidates),"matches":matches,"note":"Offline candidate verification only; no account access or network requests."}


def _assessment_store():
    from .store import AssessmentStore
    return AssessmentStore()

def create_assessment(name, target_obj, scope_obj, notes=""):
    from .models import Assessment
    if not isinstance(target_obj,dict) or target_obj.get("kind")!="Target": raise SecurityError("assessment requires a Target")
    if not isinstance(scope_obj,dict) or scope_obj.get("kind")!="Scope": raise SecurityError("assessment requires a Scope")
    # Assessment creation is planning/persistence, not live activity. Still reject targets
    # outside the allow-list or overlapping explicit exclusions.
    tn=ipaddress.ip_network(target_obj['network'],strict=False)
    if not any(tn.subnet_of(ipaddress.ip_network(n)) for n in scope_obj.get('allowed',[])):
        raise SecurityError(f"Target {target_obj['address']} is outside the declared scope")
    if any(tn.overlaps(ipaddress.ip_network(n)) for n in scope_obj.get('denied',[])):
        raise SecurityError(f"Target {target_obj['address']} overlaps an explicitly denied range")
    record=Assessment(str(name),target_obj,scope_obj,str(notes))
    return _assessment_store().create(record)

def list_assessments(limit=100): return _assessment_store().list(limit)
def get_assessment(identifier): return _assessment_store().get(identifier)
def add_assessment_finding(identifier, item): return _assessment_store().add_finding(identifier,item)
def add_assessment_evidence(identifier, item): return _assessment_store().add_evidence(identifier,item)
def set_assessment_status(identifier,status): return _assessment_store().set_status(identifier,status)
