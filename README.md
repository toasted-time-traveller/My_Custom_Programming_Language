# 🛡️ SENTINEL — Security & DevSecOps Toolkit

**A hybrid offensive/defensive security toolkit that lives in a single HTML file.**
100 tools across 19 categories. Local-first, offline-capable, no server required, no install, no telemetry.

> `dist/SENTINEL-v6_5-Security-Toolkit.html` — just open it in a browser. That's the whole app.

[![Version](https://img.shields.io/badge/version-6.5-00d4aa)](project.json)
[![Modules](https://img.shields.io/badge/modules-100-5b8cff)](src/modules)
[![Build](https://img.shields.io/badge/build-python%203.8%2B%20stdlib-ffcc00)](build.py)
[![Dependencies](https://img.shields.io/badge/runtime%20deps-none-4ade80)](#-dependencies)
[![CSP](https://img.shields.io/badge/CSP-hash--only%2C%20no%20unsafe--inline-ff6b6b)](#-security-model)

---

## 📖 Table of contents

- [What is SENTINEL?](#-what-is-sentinel)
- [Quick start](#-quick-start)
- [Highlights](#-highlights)
- [The 100 modules](#-the-100-modules)
  - [🔐 Cryptography](#-cryptography-3)
  - [🔑 Secrets](#-secrets-2)
  - [🌐 Network](#-network-3)
  - [🔎 Analysis](#-analysis-4)
  - [🧰 Utilities](#-utilities-3)
  - [⚙️ Advanced](#️-advanced-6)
  - [🛠️ Security Ops](#️-security-ops-26)
  - [🥷 Red Team — Recon](#-red-team--recon-4)
  - [🕸️ Red Team — Web App](#️-red-team--web-app-8)
  - [📡 Red Team — Network](#-red-team--network-7)
  - [🏰 Red Team — Active Directory](#-red-team--active-directory-6)
  - [💣 Red Team — Payloads](#-red-team--payloads-5)
  - [🪜 Red Team — Post-Exploitation](#-red-team--post-exploitation-6)
  - [🎣 Red Team — Phishing](#-red-team--phishing-5)
  - [🦠 Red Team — Malware](#-red-team--malware-6)
  - [☁️ Red Team — Cloud](#️-red-team--cloud-2)
  - [📝 Red Team — Passwords](#-red-team--passwords-2)
  - [📚 Reference](#-reference-1)
  - [❓ Help](#-help-1)
- [Global features](#-global-features)
- [Security model](#-security-model)
- [Project layout](#-project-layout)
- [Build system](#️-build-system)
- [Testing](#-testing)
- [Releasing a new version](#-releasing-a-new-version)
- [Verification status & limitations](#️-verification-status--limitations)
- [Dependencies](#-dependencies)
- [Disclaimer](#️-disclaimer)

---

## 🧭 What is SENTINEL?

SENTINEL is a self-contained security workbench for defenders, red-teamers, incident responders, and learners. Everything runs in your browser from one `.html` file — paste something in, press a button, read the result. Crypto and analysis happen **locally on your device**; the handful of network-capable tools are clearly badged `NETWORK` and only ever contact public, CORS-enabled APIs.

It mixes **defensive / DevSecOps tooling** (hashing, cert decoding, secret scanning, log analysis, Dockerfile/Terraform linting, CVSS scoring) with an extensive **red-team reference and payload-building suite** (recon, web-app, AD, post-exploitation, phishing, malware triage, cloud). Many of the red-team modules are deliberately **reference/educational builders** rather than live attack tools — see [limitations](#️-verification-status--limitations).

- 🧩 **100 tools** organised into 19 collapsible categories
- 🏠 **Local-first** — most tools never touch the network; the ones that do are marked
- 📦 **Zero runtime dependencies** — no frameworks, no CDN logic, no install
- 🔒 **Strict hash-only CSP** — no `eval`, no inline handlers, no `unsafe-inline` scripts
- 🌓 **Dark / light themes**, a `Ctrl‑K` command palette, favourites, recents, and an export/report workflow
- 🕹️ A hidden **"hacker mode"** easter egg (Konami code, or type `hacker` in the `Ctrl‑K` palette)

---

## 🚀 Quick start

### Just use it
Download or build `dist/SENTINEL-v6_5-Security-Toolkit.html` and **double-click it** to open in any modern browser (Chrome, Edge, Firefox, Safari). No server needed. Some network features are restricted on `file://` pages — if a tool reports "blocked", see [Troubleshooting](#-global-features).

### Build it from source
```bash
python3 build.py            # single-file release  -> dist/SENTINEL-v6_5-Security-Toolkit.html
python3 build.py --dev      # multi-file dev build -> dist/dev/  (serve over HTTP)
python3 build.py --all      # both
python3 build.py --clean    # remove dist/
```

### Run the dev build (readable stack traces, line numbers)
```bash
python3 build.py --dev
python3 -m http.server -d dist/dev 8000
# then open http://localhost:8000
```

> 🐍 **Python 3.8+ and the standard library only.** Node is **not** required to build or run the app (it's only used for a few optional JS unit tests).

---

## ✨ Highlights

| | |
|---|---|
| 🧱 **Single-file** | The entire toolkit is one HTML file you can carry on a USB stick, email, or run air-gapped. |
| 🔐 **Hash-pinned CSP** | Every inline script is allowed by its SHA-256 hash, recomputed on each build — never `unsafe-inline`. |
| 🛰️ **Network Guard** | A live log of every request the app's own scripts make, with a one-click "block everything" to prove nothing leaves your machine. |
| 🧪 **Built-in self-test** | Runs real tools against RFC/NIST test vectors, CVSS reference vectors, a Cryptopals challenge, and a hand-verified Android manifest. |
| 🔗 **Send-to / Pipeline** | Pipe any output into another module, or chain decoders/hashes/extractors with live previews in the Pipeline Builder. |
| 📄 **Report Builder** | Pin outputs from across the app and export a Markdown report. |
| ⏳ **Auto-clear** | Sensitive fields wipe after 15 minutes of inactivity. |

---

## 🧩 The 100 modules

Counts in each heading match the in-app category navigation. Network-capable tools are marked 🛰️.

### 🔐 Cryptography (3)
| Tool | What it does |
|---|---|
| **Hash & HMAC** | MD5, CRC32, SHA-1/256/384/512, SHA3-256/512, BLAKE2b all at once; HMAC with a chosen algorithm; hash-type identification (Hashcat/John hints); checksum verify; drag-and-drop file hashing in a Worker with progress + cancel; bulk mode. |
| **Encode / Decode** | Base64, Base32, Hex, URL, HTML entities and Caesar/ROT13 — encode or decode, with clear errors on invalid input. |
| **AES & RSA Vault** | AES-256-GCM encrypt/decrypt with a passphrase-derived key (600,000 PBKDF2 rounds); generate an RSA-2048 keypair in the page. |

### 🔑 Secrets (2)
| Tool | What it does |
|---|---|
| **Password Generator** | Cryptographically random passwords; pick sets, length (6–64) and count (1–20); exclude ambiguous look-alikes; guarantees one char per selected set. |
| **Strength + Pwned** 🛰️ | Entropy estimate, rough offline crack time, common-password warning, and a k-anonymity Have I Been Pwned breach check (only a 5-char SHA-1 prefix is sent). |

### 🌐 Network (3)
| Tool | What it does |
|---|---|
| **DNS + Multi-Resolver + CT** 🛰️ | Single-record lookups (A/AAAA/MX/TXT/NS/CNAME/SOA/PTR/CAA/TLSA/DS/DNSKEY) with TTLs and DNSSEC status; 3-resolver comparison (Cloudflare/Google/Quad9) to spot filtering; Certificate Transparency search via crt.sh. |
| **Headers / CSP / CORS Auditor** 🛰️ | Grade response headers A–F and generate nginx/Apache/Cloudflare fixes; evaluate a CSP policy; audit CORS with ready-made `curl` tests. |
| **Privacy / Leak Check** 🛰️ | Shows what your browser reveals (UA, language, time zone, screen), your public IP, and whether WebRTC leaks a local address. |

### 🔎 Analysis (4)
| Tool | What it does |
|---|---|
| **JWT Decoder** 🛰️ | Decode header/claims with expiry checks; verify HS256/RS256/ES256 or a JWKS URL; warns about algorithm-confusion. |
| **Regex Tester** | Highlighted matches and groups, flags (g/i/m/s), run in a worker with a 1.5s guard against catastrophic patterns. |
| **Cipher Toolkit** | Caesar brute-force (all 25 shifts), Vigenère, and XOR (repeating-key or single-byte brute force). |
| **TLS Cert Decoder** | Parse a PEM X.509 locally: subject, issuer, validity (UTC) with expiry warning, key size, signature algorithm, SANs, SHA-256 fingerprint. |

### 🧰 Utilities (3)
| Tool | What it does |
|---|---|
| **Subnet Calc** | IPv4 network/broadcast/masks (incl. wildcard) and usable range from `addr/prefix`. |
| **UUID Generator** | Random v4 UUIDs, 1–50 at a time. |
| **HTTP Request Builder** 🛰️ | Build and send GET/POST/PUT/DELETE/PATCH/HEAD/OPTIONS requests (CORS-limited; for your own endpoints). |

### ⚙️ Advanced (6)
| Tool | What it does |
|---|---|
| **Magic Decoder** | Auto-detects and recursively decodes layered Base64/hex/URL/JWT/epoch and more. |
| **Hexdump / File-ID** | Hex dump, magic-byte file-type ID, entropy and readable strings from a file or pasted hex. |
| **Key Inspector** | PEM key type/size/curve, fingerprint, and weak-key warnings. |
| **ECDSA / ECDH** | Demonstrate a P-256 key exchange and an ECDSA sign+verify. |
| **IPv6 Calc** | Expand, compress and classify IPv6 addresses. |
| **Web Analyzer** | Tabs for URL parsing, Set-Cookie flags, `curl` command parsing, JSON/XML formatting, epoch conversion and User-Agent parsing. |

### 🛠️ Security Ops (26)
| Tool | What it does |
|---|---|
| **CVSS 3.1 Calculator** | Base score, severity and vector string from the metric values. (4.0 not included — see limits.) |
| **Secret Scanner** | Find cloud keys, tokens, private keys and password assignments in code/config/logs; masked view + a redacted copy safe to share. |
| **IOC Extract / Defang** | Extract URLs, IPs, emails, domains, hashes; defang (`hxxp`, `[.]`) and refang. |
| **Email Header Analyzer** | Received chain (origin first), SPF/DKIM/DMARC results, and From/Reply-To/Return-Path mismatch flags. |
| **SPF / DKIM / DMARC** 🛰️ | Review a domain's email-authentication records (optional DKIM selector) over DoH. |
| **TOTP / HOTP** | Generate and verify time- or counter-based codes from a Base32 secret (use test secrets). |
| **URL / Phishing Analyzer** | Red flags for a link: punycode look-alikes, raw-IP hosts, `@` tricks, abused TLDs, shorteners, credential-bait words — never opens the link. |
| **Report Builder** | Collect pinned outputs as Markdown and download a report. |
| **Certificate Chain / Pins** | Per-cert details (key usage, EKU, OCSP, CA-issuer), SPKI pin, chain-order check (name comparison only). |
| **Log Analyzer** | Top IPs, repeated failed logins, HTTP status counts, suspicious patterns and an hourly timeline. |
| **RDAP / CVE Lookup** 🛰️ | IP/domain/CVE lookups with EPSS probability, CISA KEV status, and a patch-priority hint (rdap.org, NVD, FIRST, CISA). |
| **CIDR / VLSM** | Merge/aggregate CIDRs, find overlaps, and plan VLSM allocations largest-first. |
| **ELF / PE Parser** | Local header/section parse with hardening flags (NX/PIE/RELRO/ASLR/DEP/CFG); walks the real import table and flags risky calls; scans for version banners to cross-check in RDAP/CVE. |
| **Passphrase Generator** | Pronounceable pseudo-word passphrases with separators, optional capitals/number, and an entropy readout. |
| **Smart Paste** | Paste anything; it ranks what it looks like and routes it to the right module. |
| **Deobfuscator** | Static unwrap of PowerShell/JS (`-enc`, Base64/gzip, `fromCharCode`, `[char]` chains, hex, backticks, string-splitting); lists suspicious behaviour and URLs. Never executes. |
| **Network Guard** | Live log of every fetch/XHR/WebSocket/beacon from the app's scripts, with a block-all switch. |
| **Pipeline Builder** | Chain decoders, hashes and extractors with live previews; reorder/delete steps; import/export recipes. |
| **File Metadata** | EXIF/PDF/Office/ODF/ZIP/legacy-Office/APK metadata and risk flags (PDF JavaScript/auto-run, macros, remote templates, DDE, appended data); APK manifest decode; strip-metadata copy for JPEG/PNG. On-device only. |
| **Shell / C2 Indicators** | Detection-only scan of a command/script/log line against ~20 reverse-shell, bind-shell, web-shell and C2 patterns, each with severity + MITRE ATT&CK tag; optional decode-first pass. Never builds or runs anything. |
| **Source Code Scanner** | Pattern-based (SAST-lite) review of JS/TS, Python, PHP, Java, Go for SQLi, command/code injection, XSS, insecure deserialization, weak crypto, disabled cert checks — with CWE tags. Not a full AST/data-flow engine. |
| **GitHub Repo Scanner** 🛰️ | For a public `owner/repo`: checks dependency manifests against the real OSV.dev database, reviews CI workflows for supply-chain issues, and runs the Secret + Source scanners over a capped file sample. Says how many files it sampled. |
| **SSH / PGP Key Inspector** | Public keys only: SSH key type/size/curve + SHA256 fingerprint (with hardening-option warnings for restricted keys); PGP algorithm/size/curve, creation date, UIDs and fingerprints for primary + subkeys. Fingerprinting checked against GnuPG. |
| **Diff Tool** | Line-by-line diff of two texts with add/remove counts and optional whitespace-insensitive comparison. |
| **Dockerfile / K8s Linter** | Pattern checks for Docker (root user, `:latest`, baked secrets, curl-pipe-shell…) and Kubernetes (`privileged`, host namespaces, missing limits, hostPath, dangerous capabilities, broad RBAC). |
| **Terraform / IAM Linter** | Cloud misconfig checks for Terraform HCL / IAM JSON: world-open security groups, public buckets, public databases, hardcoded creds, `*:*` IAM, wide-open Principal, `iam:PassRole` escalation. |

### 🥷 Red Team — Recon (4)
| Tool | What it does |
|---|---|
| **Subdomain Permutation Engine** | Generate likely subdomains from a base domain: common/DevOps/cloud lists, bitsquatting, homoglyph/IDN, typosquatting. |
| **Port & Service Reference** | Searchable common ports/services with default creds and likely findings (TCP/UDP). |
| **Service Banner Analyzer** | Identify product/version from SSH/HTTP/FTP/SMTP banners. |
| **IP Intelligence** 🛰️ | ASN, country, org, IP range/CIDR and reputation hints. |

### 🕸️ Red Team — Web App (8)
| Tool | What it does |
|---|---|
| **XSS Payload Generator** | Context-aware payloads (HTML body/attribute/URL/JS/SVG) with optional URL/double-encoding and WAF-bypass keyword handling. |
| **SQL Injection Helper** | Error/union/blind (boolean & time) payloads by engine (MySQL/PostgreSQL/MSSQL/Oracle/SQLite). |
| **CSRF Request Forger** | Build PoC auto-submit forms or `fetch` requests (GET/POST). |
| **Directory Brute-Force Wordlist** | Common paths/files/sensitive exposures (admin, config/env, backups, `.git`, uploads, API, DB dumps, logs) with extensions and custom prefix. |
| **HTTP Request Smuggler** | CL.TE / TE.CL raw-request builder with CRLF visualisation. |
| **GraphQL Introspection Helper** | Build introspection/schema-dump/single-type queries (pretty or minified). |
| **JWT Attack Toolkit** | `none`/alg confusion, RS→HS key confusion, KID confusion, claim tampering (`admin=true`, drop `exp`), HMAC brute. |
| **WebSocket Frame Crafter** | Build/mask text/binary/close/ping frames and decode raw WebSocket bytes. |

### 📡 Red Team — Network (7)
| Tool | What it does |
|---|---|
| **Packet Crafter** | Build raw TCP/UDP/ICMP packets with flags and payload, shown as hex. |
| **ARP Spoof / MITM Simulator** | Educational ARP-poisoning walkthrough, packet diagrams and detection tips. |
| **DNS Spoofing Lab** | Forge DNS-response mechanics, cache-poisoning variants, bailiwick checks (educational). |
| **SMB Enumeration Helper** | Null-session, admin-share and known-vuln reference commands (requires authorised external tooling). |
| **LDAP Enumeration Helper** | Filter-injection and attribute-enumeration payloads. |
| **Wi-Fi Handshake Analyzer** | Extract EAPOL fields and PSK-cracking hints; WPA3 notes. |
| **Network Scan Parser** | Parse Nmap XML / grepable / masscan output; summarise open ports and flag likely-vuln ports. |

### 🏰 Red Team — Active Directory (6)
| Tool | What it does |
|---|---|
| **Kerberoast / AS-REP Roasting Helper** | SPN enumeration and ticket-request abuse reference commands. |
| **Password Spraying Simulator** | Lockout-policy-aware safe-spacing calculator and target-list generator. |
| **AD Path Preview** | Load BloodHound JSON and preview shortest paths to high-value targets. |
| **GPO Misconfiguration Scanner** | Reference/checklist for dangerous GPO settings (Restricted Groups, scripts, Run keys, services, AppLocker bypass…). |
| **NTDS.dit Extraction Guide** | VSS / `ntdsutil` / `secretsdump` / DCSync command reference. |
| **Silver / Golden Ticket Builder** | Ticket structure and forged-ticket command examples (educational). |

### 💣 Red Team — Payloads (5)
| Tool | What it does |
|---|---|
| **Reverse Shell Generator** | One-liners by OS/shell (bash/sh/Python/PHP/Perl/Ruby/netcat/PowerShell/msfvenom), optional Base64 and TTY. |
| **Bind Shell / Listener Helper** | Listener setup (netcat/socat/openssl/PowerShell) and firewall-rule templates. |
| **AMSI / ETW Bypass Snippets** | Reference AMSI-bypass strings and ETW patches (educational). |
| **Payload Encoding Lab** | One/two-layer reversible Base64/hex/URL text transforms. **Not** encryption, execution, or security-control evasion — no input is executed. |
| **Shellcode Formatter** | Convert raw shellcode to C array / Python bytes / hex / Base64 (data-only; never executed). |

### 🪜 Red Team — Post-Exploitation (6)
| Tool | What it does |
|---|---|
| **Privilege Escalation Checklist** | Linux & Windows vectors with copyable commands (kernel, sudo, SUID, cron, unquoted service paths, Run keys, AlwaysInstallElevated…). |
| **Lateral Movement Map** | Techniques, prerequisites and command reference (PsExec/WMI/WinRM/SSH/RDP/PtH/PtT/OtH). |
| **Credential Dumping Guide** | Mimikatz/procdump/lsass/DCSync and browser/Wi-Fi credential-location reference. |
| **Persistence Mechanism Catalog** | Windows & Linux autostart locations (Run keys, services, scheduled tasks, WMI, cron, systemd, `.bashrc`, authorized_keys). |
| **Token Impersonation Helper** | `steal_token`/`incognito`/`rev2self` command reference and flow diagram. |
| **Egress Tester** | DNS-TXT / HTTP-POST exfil and ICMP-tunnel concepts with detection tips. |

### 🎣 Red Team — Phishing (5)
| Tool | What it does |
|---|---|
| **Phishing Kit Detector** | YARA-style scan of HTML/JS for obfuscated JS, credential forms, homoglyphs, punycode, brand impersonation, shorteners, `eval`/`document.write`. |
| **URL Shortener Expander** 🛰️ | Resolve `t.co`/`bit.ly`/`tinyurl` chains and show the final destination with threat indicators. |
| **Typosquatting / Lookalike Generator** | Homoglyph/IDN, bitsquatting, omission, addition, replacement, sounds-like, double-strike variants. |
| **Malicious Macro Analyzer** | Highlight suspicious VBA (Shell/CreateObject, AutoOpen, base64/hex, PowerShell, WinAPI, DllCall). |
| **QR Code Phishing Decoder** | Decode a QR image's URL/Wi-Fi/text payload without opening it; flag suspicious URLs. |

### 🦠 Red Team — Malware (6)
| Tool | What it does |
|---|---|
| **PE Header Analyzer** | Real local DOS/COFF/section-table inspection and section entropy. (Imports/exports/resources: see limits.) |
| **YARA Rule Notes** | Reference only — explains rule structure and limitations; does **not** execute rules. |
| **String Extractor** | Extract ASCII and UTF-16LE strings from a binary with offsets and optional hex. |
| **Entropy Analyzer** | Section/file entropy graph (flag >7.0) to spot packed/encrypted data. |
| **Sandbox Evasion Checker** | Heuristic text scan for evasion indicators (username/computer-name/sleep/CPU/disk/MAC/known-artifact checks). Text, not binary analysis. |
| **C2 Beacon Simulator** | Generate fake HTTP beaconing patterns (interval/jitter/URI/UA) for blue-team detection tuning. |

### ☁️ Red Team — Cloud (2)
| Tool | What it does |
|---|---|
| **Cloud SSRF Helper** | AWS/GCP/Azure metadata endpoints and bypass techniques (open-redirect, DNS rebinding, IPv6/octal, `169.254.169.254`). |
| **Serverless Event Payload Builder** | Craft S3/SNS/SQS/API-Gateway event JSON for Lambda testing. |

### 📝 Red Team — Passwords (2)
| Tool | What it does |
|---|---|
| **Wordlist Generator** | Rules-based from keywords (leetspeak, years 2020–2026, capitalisation, special chars, seasons, reversed, combinations). |
| **Mask Generator** | Hashcat/John mask builder (`?l?u?d?s?1?2`) with custom sets and keyspace estimate. |

### 📚 Reference (1)
| Tool | What it does |
|---|---|
| **Reference Sheet** | ~25 searchable sections / ~499 rows: ports, status codes, security headers, CSP/CORS/cookies, TLS/crypto, hash formats, JWT, DNS, email auth, IP ranges, subnets, OWASP, MITRE ATT&CK, CWE, CVSS, Windows/Sysmon events, AD patterns, hunting locations, commands, file magic numbers, risky file types, regex, encodings, IR. Curated, not live-updated — verify critical entries against the linked authorities. |

### ❓ Help (1)
| Tool | What it does |
|---|---|
| **About / Verify** | Full in-app user guide, worked examples, a SHA-256 file-integrity check against an independently-obtained digest, and the **Run self-test** harness. |

---

## 🌟 Global features

Available from the top bar and every output box:

- 🌓 **Theme** — dark / light toggle.
- 🔍 **`Ctrl‑K` command palette** — search tools, reference sections, guide topics and actions; pin ☆ favourites and see recents (stored in your browser when allowed).
- 📤 **Export** — download a JSON of every non-empty output box. PEM private keys are redacted; **review before sharing** — other secrets may remain.
- 🧹 **Clear** — wipe all fields; everything also auto-clears after 15 minutes of inactivity.
- 📋 **Copy** — one-click copy on each output box.
- 🔁 **Send to…** — pipe an output straight into another module (Hash, Encode/Decode, Magic Decoder, IOC, Secret Scanner, JWT, Regex, Hexdump, Pipeline), or **Pin** it to the Report Builder.
- 🛰️ **NETWORK badge** — marks any tool that may contact an outside service when you press its button.
- 🕹️ **Hacker mode** — a cosmetic easter egg via the Konami code or typing `hacker` in the palette.

**Troubleshooting:** if icons/fonts/network tools fail or a tool says "blocked", you're probably in a sandboxed preview (e.g. an in-chat viewer) that blocks outside requests — download the file and open it in a normal browser tab. Check **Network Guard** isn't set to block.

---

## 🔒 Security model

- **Strict Content-Security-Policy**, hash-only for scripts: `default-src 'none'`, no `eval`, no inline event handlers, **never** `unsafe-inline` for scripts. In the release build every inline `<script>` is allowed by its SHA-256, recomputed on every build so nothing is maintained by hand.
- **Offline-first.** Everything works from the single file with no network. Network use is opt-in, badged, and logged by **Network Guard**, which can block it entirely.
- **On-device processing.** File hashing, metadata, PE/ELF parsing, key inspection and all crypto run locally — files are never uploaded.
- **Auto-clear** of sensitive fields after 15 minutes; **Export** redacts PEM private keys.

> ⚠️ A checksum displayed *by the same file* is never proof of authenticity. To verify a download, use **About / Verify** with a SHA-256 you obtained independently from a trusted publisher.

---

## 🗂️ Project layout

```
build.py                 build script (assembles src/ into dist/)
project.json             name, version, release filename
src/
  index.template.html    page skeleton: <head>, CSP, wrappers, placeholders
  partials/              overlays (toast/palette), header, sidebar/nav, footer
  modules/NN-<id>.html   one module panel per file, in page order
  css/NN-*.css           stylesheet, split in cascade order
  js/NN-*.js             scripts, split in load order (see docs/ARCHITECTURE.md)
tests/                   Python + Node unit/smoke/release checks
docs/ARCHITECTURE.md     how the pieces fit together; how to add a module
dist/                    build output (release file included for convenience)
  SENTINEL-v6_5-Security-Toolkit.html   the single-file release
  dev/                                  multi-file dev build
```

Files in `css/`, `js/` and `modules/` are concatenated **in filename order** — keep the `NN-` prefixes when adding or renaming.

**Script contract:** each `js/NN-*.js` is its own `(function(){ "use strict"; … })()` IIFE. `01-core.js` defines shared helpers on `window` (`_$`, `_enc`, `_dec`, `_esc`, `_toast`, `_showMod`, `_cvss`, `_secPat`, …) and later files read them. **Load order matters** — a file can only use globals defined before it. See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## 🏗️ Build system

`build.py` reads `src/index.template.html` and fills five placeholders — `{{STYLES}}`, `{{MODULES}}`, `{{SCRIPTS}}`, `{{SCRIPT_SRC}}` (CSP sources) and `{{STYLE_SELF}}` — while `{{include:partials/x.html}}` pulls in the fixed page chrome.

| | Release | Dev |
|---|---|---|
| Output | one self-contained `.html` | `index.html` + `css/` + `js/` |
| Scripts | inline, allowed by SHA-256 in the CSP | external, CSP `'self'` |
| Opens from | `file://` (double-click) | needs `http://` (local server) |
| Debugging | minified-feel, single file | readable stack traces & line numbers |

```bash
python3 build.py            # release
python3 build.py --dev      # dev
python3 build.py --all      # both
python3 build.py --clean    # delete dist/
```

> Never add `'unsafe-inline'` for scripts — the hash-only CSP is a deliberate property of the tool.

---

## 🧪 Testing

```bash
# optional one-time setup for the interactive browser smoke test
pip install playwright && playwright install chromium

python3 tests/smoke.py                       # builds both variants, loads each in headless
                                             # Chromium with the CSP enforced, checks every
                                             # module renders, and runs the in-app self-test
python3 tests/run_release_checks.py          # source/build checks only
python3 tests/run_release_checks.py --browser  # + interactive browser QA
```

There are also focused Python/Node unit tests (`tests/test_*.py`, `tests/test_*.js`) covering the text codec, HIBP handling, DNS, Certificate Transparency, GitHub parsing, WebRTC correctness, byte formatting, encoding lab, OSV validation, PE parsing, reference-sheet counts and release consistency. `MANUAL_BROWSER_QA.csv` tracks hands-on per-module browser QA.

**The in-app self-test** (About / Verify → *Run self-test*) checks a *subset* of tools against known answers — RFC/NIST vectors (MD5, SHA-1/256, BLAKE2b, HOTP from RFC 4226), CVSS 3.1 reference vectors, the Cryptopals single-byte XOR challenge, and a hand-verified Android manifest. It runs the **real** tools on the page. A pass supports only the behaviours tested — it is not whole-app certification.

---

## 🏷️ Releasing a new version

1. Edit files under `src/`.
2. Bump `version` and `output` in `project.json`, the `<title>` in `src/index.template.html`, and the version text in `src/partials/header.html`.
3. Update the in-app guide (`src/modules/40-about.html`) and Reference Sheet (`src/modules/16-ref.html`) where relevant — these are **not** auto-synced.
4. Run `python3 tests/smoke.py`, then commit `dist/<output>.html` if you track releases.

---

## ⚠️ Verification status & limitations

SENTINEL v6.5 is a **release candidate for hands-on testing**, not a production-certified or exhaustively verified security product. A successful build, syntax check, navigation check or self-test does **not** prove every module is correct. Online API behaviour and browser interactions require separate testing, and **"no findings" is never proof that something is safe.**

Known, deliberate scope limits (also documented in the in-app guide):

- 🧮 **CVSS 4.0** is not included (needs the official 4.0 scoring tables) — only 3.1.
- 🔗 **Certificate chain checks compare names only** — they do not verify signatures.
- 🧬 **PE Header Analyzer** does real DOS/COFF/section parsing; imports/exports/resources inspection is limited (the Security-Ops **ELF / PE Parser** walks the import table).
- 🧩 **Pattern matchers, not engines:** Source Code Scanner, the source-review part of GitHub Repo Scanner, Shell/C2 Indicators, Dockerfile/K8s Linter, Terraform/IAM Linter and Sandbox Evasion Checker do text/pattern matching — no AST parsing, data-flow/taint tracing, cross-file analysis, template resolution or policy evaluation. Expect false positives and negatives.
- 🗂️ **GitHub Repo Scanner** samples a capped set of files and only covers dependency ecosystems it recognises from a manifest — not a full lockfile/transitive resolution.
- 🧷 **File Metadata** APK analysis reads `AndroidManifest.xml` only (no DEX/native/resource decompile); PDF keyword scans can miss compressed streams; legacy Office author fields aren't read.
- 🔑 **SSH / PGP Key Inspector** reports what a key says about itself; it can't tell you a key is compromised or verify anyone's identity. Older streaming-format PGP packets are unsupported (reported as such).
- 🧵 **Passphrase Generator** uses generated pronounceable pseudo-words, not the EFF wordlist.
- 🥷 **Many Red-Team modules are reference/educational builders** — they generate commands, payloads, diagrams or checklists for authorised testing; several explicitly do not execute, send, or run anything (e.g. Payload Encoding Lab, Shellcode Formatter, YARA Rule Notes, the AD/post-exploitation reference tools).
- 📏 **Size limits:** SHA-3/BLAKE2 skipped above 2 MB, SHA-2 above 1 GiB, metadata above ~150 MB.
- 📚 **Reference Sheet** is curated and not live-updated — verify critical entries against the authoritative publishers linked in each section.

Only test systems, endpoints and assets you own or have **written permission** to assess.

---

## 📦 Dependencies

- **Runtime:** none. A modern browser is all you need to use the single-file release.
- **Build:** Python 3.8+ (standard library only).
- **Tests (optional):** Playwright + Chromium for the browser smoke test; Node.js for the `*.js` unit tests.
- **Fonts:** Chakra Petch & JetBrains Mono are loaded from Google Fonts when online; the app is fully usable without them.

---

## ⚖️ Disclaimer

For **defensive security, authorized testing of systems you own or have permission to test, and education.** All crypto and analysis run locally; network modules query only public CORS-enabled APIs. Sensitive fields auto-clear after 15 minutes. **Unauthorized testing is illegal** — you are responsible for how you use these tools.

---

<div align="center">

🛡️ **SENTINEL v6.5** · local-first · 100 tools · zero runtime dependencies

</div>
