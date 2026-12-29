"""The simulated security lab: fictional data only. Nothing here sends a packet."""

LAB_TARGETS={
 'training-web':{'address':'192.0.2.10','ports':{22:'open',80:'open',443:'open',8080:'filtered',3306:'closed'},'services':{22:'OpenSSH (simulated)',80:'nginx (simulated)',443:'nginx TLS (simulated)'},'findings':['Directory listing enabled on /assets/','Verbose server banner disclosed','/admin requires authentication']},
 'training-linux':{'address':'198.51.100.20','ports':{22:'open',111:'open',2049:'open',445:'closed'},'services':{22:'OpenSSH (simulated)',111:'rpcbind (simulated)',2049:'NFS (simulated)'},'findings':['NFS export permits read-only access to training share','SSH password authentication enabled (simulated)']},
}

CHALLENGES={
 'web-01':{'title':'The Forgotten Directory','topic':'web reconnaissance','difficulty':'beginner','points':10,'scenario':'A fictional web server exposes a static directory index at /assets/. Which common web misconfiguration is demonstrated?','hints':['Think about what happens when a directory has no index document.','The answer is a two-word web-server setting.'],'answers':['directory listing','directory listing enabled'],'explanation':'Directory listing can disclose filenames, backups and accidentally published files. Disable auto-indexing and review exposed content.'},
 'linux-01':{'title':'NFS Footprints','topic':'Linux services','difficulty':'intermediate','points':20,'scenario':'The training host exposes NFS on TCP/2049. Which service should an assessor investigate next?','hints':['NFS is a network file system.','Look for exported shares and their access controls.'],'answers':['nfs','nfs exports','exports'],'explanation':'Review exported paths, client restrictions, UID/GID mapping and whether sensitive data is exposed. The exercise uses static fictional data.'},
 'crypto-01':{'title':'Backwards Baker','topic':'cryptography','difficulty':'beginner','points':10,'scenario':'A note reads .noom eht ta kcab emoc. It has not been encrypted; what simple transformation restores it?','hints':['The alphabet has not changed.','Read the characters in the opposite direction.'],'answers':['reverse','reversal','reversed text'],'explanation':'Reversal is encoding/obfuscation, not encryption. It provides no confidentiality.'},
 'forensics-01':{'title':'The Last Timestamp','topic':'digital forensics','difficulty':'intermediate','points':20,'scenario':'A file has a creation time, modification time and access time. Which timestamp is most directly changed by editing file contents?','hints':['Think of the letter M in the timestamp name.'],'answers':['modified','mtime','modification time'],'explanation':'Modification time (mtime) records content modification, but timestamps can be altered and must be corroborated with other evidence.'},
 'password-01':{'title':'Password Policy Smell Test','topic':'password auditing','difficulty':'beginner','points':10,'scenario':'A policy requires a 4-character password drawn only from lowercase letters. Is this a strong password policy?','hints':['Estimate the search space: 26 choices for each of four positions.'],'answers':['no','false','weak'],'explanation':'The search space is only 26^4. Prefer long unique passwords/passphrases, rate limiting and MFA; do not rely on arbitrary complexity rules alone.'},
 'logic-01':{'title':'The Missing Number','topic':'logic','difficulty':'beginner','points':10,'scenario':'What number completes this sequence: 2, 6, 12, 20, 30, ?','hints':['Look at the differences between consecutive terms.'],'answers':['42'],'explanation':'The differences are 4, 6, 8, 10, then 12. The next term is 42.'},
 'web-02':{'title':'The Admin Door','topic':'web security','difficulty':'advanced','points':30,'scenario':'A login page is protected, but a backup file named config.php.bak is publicly downloadable. What broad class of issue is this?','hints':['The weakness is about sensitive information being exposed.'],'answers':['information disclosure','sensitive information disclosure','data exposure'],'explanation':'Backups can reveal credentials and application secrets. Remove them from web roots, rotate exposed secrets and add deployment checks.'},
 'linux-02':{'title':'Writable Path','topic':'Linux privilege review','difficulty':'advanced','points':30,'scenario':'A privileged scheduled script loads an executable from a directory writable by an unprivileged user. What security property has failed?','hints':['The script trusts a path an untrusted user can change.'],'answers':['integrity','path integrity','trusted path'],'explanation':'Privileged execution must use trusted, non-writable paths and explicit absolute executable locations.'},
}

def lab_scan(target='training-web'):
    key=str(target)
    if key not in LAB_TARGETS: raise ValueError('Unknown sandbox target. Try training-web or training-linux.')
    t=LAB_TARGETS[key]
    return {'target':key,'address':t['address'],'mode':'SIMULATION ONLY','ports':{str(p):s for p,s in t['ports'].items()},'services':t['services'],'note':'No network packets were sent.'}

def lab_port(target,port):
    if str(target) not in LAB_TARGETS: raise ValueError('Unknown sandbox target')
    return LAB_TARGETS[str(target)]['ports'].get(int(port),'closed')

def lab_findings(target='training-web'):
    if str(target) not in LAB_TARGETS: raise ValueError('Unknown sandbox target')
    return LAB_TARGETS[str(target)]['findings'][:]

def challenge_list():
    return [{'id':key,'title':value['title'],'topic':value['topic'],'difficulty':value['difficulty'],'points':value['points']} for key,value in CHALLENGES.items()]

def lab_challenge(challenge_id):
    c=CHALLENGES.get(str(challenge_id))
    if not c: raise ValueError('Unknown challenge ID')
    return {k:v for k,v in c.items() if k!='answers'}

def lab_challenge_hint(challenge_id,level=1):
    c=CHALLENGES.get(str(challenge_id))
    if not c: raise ValueError('Unknown challenge ID')
    hints=c['hints'];i=max(1,min(int(level),len(hints)))-1
    return hints[i]

def lab_submit(challenge_id,answer):
    c=CHALLENGES.get(str(challenge_id))
    if not c: raise ValueError('Unknown challenge ID')
    normal=' '.join(str(answer).strip().lower().split())
    correct=normal in c['answers']
    return {'challenge':challenge_id,'correct':correct,'points_awarded':c['points'] if correct else 0,'explanation':c['explanation'],'message':'Correct — crumb secured.' if correct else 'Not quite. Revisit the scenario and try a hint.'}

def lab_report(target='training-web'):
    key=str(target)
    if key not in LAB_TARGETS:raise ValueError('Unknown sandbox target')
    findings=[]
    for i,item in enumerate(LAB_TARGETS[key]['findings']):
        findings.append({'id':f'{key}-F{i+1:02d}','finding':item,'severity':'medium' if i==0 else 'low','remediation':'Validate exposure, restrict access and document the expected security boundary.'})
    return {'target':key,'mode':'SIMULATION ONLY','findings':findings,'limitations':'Static fictional training data; no network activity or real vulnerability assessment.'}

def oracle_hint(challenge_id,level=1):
    c=CHALLENGES.get(str(challenge_id))
    if not c:raise ValueError('The Oracle cannot see that challenge ID')
    hints=c['hints'];level=int(level)
    if level<1:level=1
    if level>len(hints):return c['explanation']
    return hints[level-1]

def nightmare_challenges():
    return [{'id':k,'title':v['title'],'points':v['points']*2,'difficulty':v['difficulty']} for k,v in CHALLENGES.items() if v['difficulty']=='advanced']

def labyrinth_order():
    return ['web-01','crypto-01','linux-01','forensics-01','password-01','logic-01','web-02','linux-02']
