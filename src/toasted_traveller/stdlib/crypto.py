"""Classical ciphers, encodings and hashes."""
import base64, hashlib, hmac, secrets, urllib.parse

MORSE = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", [".-","-...","-.-.","-..",".","..-.","--.","....","..",".---","-.-",".-..","--","-.","---",".--.","--.-",".-.","...","-","..-","...-",".--","-..-","-.--","--..","-----",".----","..---","...--","....-",".....","-....","--...","---..","----."]))

def rot(text, shift=13):
    shift=int(shift)%26; out=[]
    for c in str(text):
        if c.isascii() and c.isalpha():
            base=65 if c.isupper() else 97; out.append(chr((ord(c)-base+shift)%26+base))
        else: out.append(c)
    return ''.join(out)

def caesar(text, shift=3): return rot(text, shift)

def atbash(text): return ''.join(chr((155-ord(c)) if c.isascii() and c.isupper() else (219-ord(c)) if c.isascii() and c.islower() else c) for c in str(text))

def vigenere(text, key, decrypt=False):
    key=[ord(c.lower())-97 for c in str(key) if c.isascii() and c.isalpha()]
    if not key: raise ValueError('Vigenere key must contain at least one ASCII letter')
    out=[]; j=0
    for c in str(text):
        if c.isascii() and c.isalpha():
            base=65 if c.isupper() else 97; shift=key[j%len(key)]*(-1 if decrypt else 1); out.append(chr((ord(c)-base+shift)%26+base)); j+=1
        else: out.append(c)
    return ''.join(out)

def xor_text(text, key):
    k=str(key).encode(); data=str(text).encode()
    if not k: raise ValueError('XOR key cannot be empty')
    return bytes(b ^ k[i%len(k)] for i,b in enumerate(data)).hex()

def xor_hex(data_hex, key):
    data=bytes.fromhex(str(data_hex)); k=str(key).encode()
    if not k: raise ValueError('XOR key cannot be empty')
    return bytes(b ^ k[i%len(k)] for i,b in enumerate(data)).decode(errors='replace')

def b64encode(s): return base64.b64encode(str(s).encode()).decode()

def b64decode(s): return base64.b64decode(str(s),validate=True).decode()

def b32encode(s): return base64.b32encode(str(s).encode()).decode()

def b32decode(s): return base64.b32decode(str(s),casefold=True).decode()

def url_encode(s): return urllib.parse.quote(str(s), safe='')

def url_decode(s): return urllib.parse.unquote(str(s))

def hex_encode(s): return str(s).encode().hex()

def hex_decode(s): return bytes.fromhex(str(s)).decode()

def binary_encode(s): return ' '.join(format(b,'08b') for b in str(s).encode())

def binary_decode(s): return bytes(int(x,2) for x in str(s).split()).decode()

def frequency(text):
    letters=[c.lower() for c in str(text) if c.isalpha()]
    total=len(letters)
    return {c: round(letters.count(c)/total,4) for c in sorted(set(letters))} if total else {}

def sha256(s): return hashlib.sha256(str(s).encode()).hexdigest()

def sha512(s): return hashlib.sha512(str(s).encode()).hexdigest()

def hmac_sha256(message,key): return hmac.new(str(key).encode(),str(message).encode(),hashlib.sha256).hexdigest()

def secure_token(n=32):
    n=int(n)
    if not 1<=n<=4096: raise ValueError('Token length must be between 1 and 4096 bytes')
    return secrets.token_urlsafe(n)

def hash_compare(a,b): return hmac.compare_digest(str(a),str(b))

def morse(text): return ' / '.join(' '.join(MORSE[c] for c in word if c in MORSE) for word in str(text).upper().split())

def morse_decode(code):
    rev={v:k for k,v in MORSE.items()}; return ' '.join(''.join(rev.get(c,'?') for c in word.split()) for word in str(code).split(' / '))

def caesar_crack(text):
    """Return all 26 Caesar candidates; scoring is intentionally transparent and heuristic."""
    common=set('etaoinshrdlu')
    rows=[]
    for shift in range(26):
        candidate=rot(text,-shift); letters=[c.lower() for c in candidate if c.isalpha()]
        score=sum(c in common for c in letters)/max(1,len(letters))
        rows.append({'shift':shift,'text':candidate,'score':round(score,4)})
    return sorted(rows,key=lambda x:x['score'],reverse=True)

def decode_layers(text,max_layers=6):
    """Try common reversible text encodings without guessing arbitrary binary payloads."""
    current=str(text); layers=[{'layer':'input','text':current}]
    for _ in range(min(int(max_layers),12)):
        candidates=[]
        try:
            decoded=base64.b64decode(current,validate=True).decode('utf-8')
            if decoded!=current:candidates.append(('base64',decoded))
        except Exception:pass
        try:
            decoded=bytes.fromhex(current).decode('utf-8')
            if decoded!=current:candidates.append(('hex',decoded))
        except Exception:pass
        decoded=urllib.parse.unquote(current)
        if decoded!=current:candidates.append(('url',decoded))
        if not candidates:break
        kind,current=candidates[0];layers.append({'layer':kind,'text':current})
    return layers
