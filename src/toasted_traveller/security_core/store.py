"""Small SQLite assessment store. Uses parameterised SQL and schema versioning."""
from __future__ import annotations
import json, os, sqlite3, uuid
from pathlib import Path
from datetime import datetime, timezone

SCHEMA_VERSION=1

def default_store_path() -> Path:
    base=Path(os.environ.get("TOAST_HOME", Path.home()/".toast")).expanduser()
    return base/"assessments.sqlite3"

class AssessmentStore:
    def __init__(self, path=None):
        self.path=Path(path) if path else default_store_path()
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self._initialise()
    def _connect(self):
        db=sqlite3.connect(self.path,timeout=10)
        db.row_factory=sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        return db
    def _initialise(self):
        with self._connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript('''
            CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS assessments (
              id TEXT PRIMARY KEY, name TEXT NOT NULL, status TEXT NOT NULL,
              target_json TEXT NOT NULL, scope_json TEXT NOT NULL, notes TEXT NOT NULL,
              created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS findings (
              id TEXT PRIMARY KEY, assessment_id TEXT NOT NULL REFERENCES assessments(id) ON DELETE CASCADE,
              severity TEXT NOT NULL, status TEXT NOT NULL, confidence TEXT NOT NULL,
              payload_json TEXT NOT NULL, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS evidence (
              id TEXT PRIMARY KEY, assessment_id TEXT NOT NULL REFERENCES assessments(id) ON DELETE CASCADE,
              sha256 TEXT NOT NULL, payload_json TEXT NOT NULL, created_at TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS idx_assessment_updated ON assessments(updated_at);
            CREATE INDEX IF NOT EXISTS idx_findings_assessment ON findings(assessment_id);
            ''')
            current=db.execute("SELECT value FROM metadata WHERE key='schema_version'").fetchone()
            if current is None: db.execute("INSERT INTO metadata(key,value) VALUES('schema_version',?)",(str(SCHEMA_VERSION),))
            elif int(current['value'])>SCHEMA_VERSION: raise RuntimeError("Assessment database was created by a newer Toast version")
    def create(self, assessment):
        data=assessment.to_dict() if hasattr(assessment,"to_dict") else dict(assessment)
        with self._connect() as db:
            db.execute("INSERT INTO assessments VALUES(?,?,?,?,?,?,?,?)",(data['id'],data['name'],data.get('status','planned'),json.dumps(data['target']),json.dumps(data['scope']),data.get('notes',''),data['created_at'],data['updated_at']))
        return self.get(data['id'])
    def get(self, assessment_id):
        with self._connect() as db:
            row=db.execute("SELECT * FROM assessments WHERE id=? OR name=? ORDER BY updated_at DESC LIMIT 1",(str(assessment_id),str(assessment_id))).fetchone()
            if row is None: raise KeyError(f"Assessment not found: {assessment_id}")
            data=dict(row); data['target']=json.loads(data.pop('target_json')); data['scope']=json.loads(data.pop('scope_json'))
            data['findings']=[json.loads(x['payload_json']) for x in db.execute("SELECT payload_json FROM findings WHERE assessment_id=? ORDER BY created_at",(row['id'],))]
            data['evidence']=[json.loads(x['payload_json']) for x in db.execute("SELECT payload_json FROM evidence WHERE assessment_id=? ORDER BY created_at",(row['id'],))]
            return data
    def list(self, limit=100):
        limit=max(1,min(int(limit),500))
        with self._connect() as db:
            rows=db.execute("SELECT id,name,status,created_at,updated_at FROM assessments ORDER BY updated_at DESC LIMIT ?",(limit,)).fetchall()
            return [dict(x) for x in rows]
    def add_finding(self, assessment_id, finding):
        data=finding.to_dict() if hasattr(finding,"to_dict") else dict(finding)
        data.setdefault('id',str(uuid.uuid4()))
        now=datetime.now(timezone.utc).isoformat()
        with self._connect() as db:
            exists=db.execute("SELECT id FROM assessments WHERE id=? OR name=? ORDER BY updated_at DESC LIMIT 1",(str(assessment_id),str(assessment_id))).fetchone()
            if not exists: raise KeyError(f"Assessment not found: {assessment_id}")
            db.execute("INSERT INTO findings VALUES(?,?,?,?,?,?,?)",(data['id'],exists['id'],data['severity'],data.get('status','open'),data.get('confidence','unknown'),json.dumps(data,ensure_ascii=False),data.get('created_at',now)))
            db.execute("UPDATE assessments SET updated_at=? WHERE id=?",(now,exists['id']))
        return data
    def add_evidence(self, assessment_id, evidence):
        data=evidence.to_dict() if hasattr(evidence,"to_dict") else dict(evidence)
        data.setdefault('id',str(uuid.uuid4()))
        now=datetime.now(timezone.utc).isoformat()
        with self._connect() as db:
            exists=db.execute("SELECT id FROM assessments WHERE id=? OR name=? ORDER BY updated_at DESC LIMIT 1",(str(assessment_id),str(assessment_id))).fetchone()
            if not exists: raise KeyError(f"Assessment not found: {assessment_id}")
            db.execute("INSERT INTO evidence VALUES(?,?,?,?,?)",(data['id'],exists['id'],data['sha256'],json.dumps(data,ensure_ascii=False),data.get('observed_at',now)))
            db.execute("UPDATE assessments SET updated_at=? WHERE id=?",(now,exists['id']))
        return data
    def set_finding_status(self, assessment_id, finding_id, status):
        """Update a finding's workflow state without losing its other fields."""
        allowed = {"open", "accepted", "remediated", "false_positive"}
        status = str(status).lower()
        if status not in allowed:
            raise ValueError("Finding status must be open, accepted, remediated or false_positive")
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as db:
            assessment = db.execute(
                "SELECT id FROM assessments WHERE id=? OR name=? ORDER BY updated_at DESC LIMIT 1",
                (str(assessment_id), str(assessment_id))
            ).fetchone()
            if assessment is None:
                raise KeyError(f"Assessment not found: {assessment_id}")
            row = db.execute(
                "SELECT payload_json FROM findings WHERE assessment_id=? AND id=?",
                (assessment["id"], str(finding_id))
            ).fetchone()
            if row is None:
                raise KeyError(f"Finding not found in assessment {assessment_id}: {finding_id}")
            payload = json.loads(row["payload_json"])
            payload["status"] = status
            payload["updated_at"] = now
            db.execute(
                "UPDATE findings SET status=?, payload_json=? WHERE assessment_id=? AND id=?",
                (status, json.dumps(payload, ensure_ascii=False), assessment["id"], str(finding_id))
            )
            db.execute("UPDATE assessments SET updated_at=? WHERE id=?", (now, assessment["id"]))
        return payload

    def set_status(self, assessment_id, status):
        if status not in {'planned','in_progress','completed','archived'}: raise ValueError('Invalid assessment status')
        now=datetime.now(timezone.utc).isoformat()
        with self._connect() as db:
            cur=db.execute("UPDATE assessments SET status=?,updated_at=? WHERE id=? OR name=?",(status,now,str(assessment_id),str(assessment_id)))
            if not cur.rowcount: raise KeyError(f"Assessment not found: {assessment_id}")
        return self.get(assessment_id)
