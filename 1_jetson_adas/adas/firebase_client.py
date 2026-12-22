"""
Klien Firebase lewat REST API (tanpa SDK, cocok untuk Python 3.6 di Jetson).

- Auth      : login email/password akun "perangkat" -> ID token (otomatis diperbarui)
- Realtime  : PUT/PATCH/GET  {databaseURL}/path.json?auth=TOKEN
- Firestore : POST/PATCH dokumen (format nilai bertipe)
- Storage   : upload JPEG snapshot, menghasilkan URL download
"""
import threading
import time

try:
    from urllib.parse import quote
except ImportError:  # pragma: no cover
    from urllib import quote

import requests

GOOGLE = {
    "signin": "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword",
    "refresh": "https://securetoken.googleapis.com/v1/token",
    "firestore": "https://firestore.googleapis.com/v1",
    "storage": "https://firebasestorage.googleapis.com/v0",
}


def to_fs_value(v):
    if v is None:
        return {"nullValue": None}
    if isinstance(v, bool):
        return {"booleanValue": v}
    if isinstance(v, int):
        return {"integerValue": str(v)}
    if isinstance(v, float):
        return {"doubleValue": v}
    if isinstance(v, str):
        return {"stringValue": v}
    if isinstance(v, dict):
        return {"mapValue": {"fields": {k: to_fs_value(x) for k, x in v.items()}}}
    if isinstance(v, (list, tuple)):
        return {"arrayValue": {"values": [to_fs_value(x) for x in v]}}
    return {"stringValue": str(v)}


def to_fs_fields(doc):
    return {k: to_fs_value(v) for k, v in doc.items()}


class FirebaseError(Exception):
    pass


class FirebaseClient(object):

    def __init__(self, api_key, database_url, project_id, bucket, email, password, endpoints=None):
        self.api_key = api_key
        self.db_url = database_url.rstrip("/")
        self.project_id = project_id
        self.bucket = bucket
        self.email, self.password = email, password
        self.ep = dict(GOOGLE)
        if endpoints:
            self.ep.update(endpoints)
        self.lock = threading.Lock()
        self.id_token = None
        self.refresh_token = None
        self.expires_at = 0.0
        self.local = threading.local()

    # ---------- HTTP session per thread (keep-alive) ----------
    def _s(self):
        s = getattr(self.local, "session", None)
        if s is None:
            s = requests.Session()
            self.local.session = s
        return s

    # ---------- Auth ----------
    def token(self):
        with self.lock:
            if self.id_token and time.time() < self.expires_at - 300:
                return self.id_token
            if self.refresh_token:
                try:
                    r = self._s().post("{}?key={}".format(self.ep["refresh"], self.api_key),
                                       data={"grant_type": "refresh_token", "refresh_token": self.refresh_token},
                                       timeout=10)
                    if r.ok:
                        j = r.json()
                        self.id_token = j["id_token"]
                        self.refresh_token = j["refresh_token"]
                        self.expires_at = time.time() + int(j.get("expires_in", 3600))
                        return self.id_token
                except requests.RequestException:
                    pass
            r = self._s().post("{}?key={}".format(self.ep["signin"], self.api_key),
                               json={"email": self.email, "password": self.password, "returnSecureToken": True},
                               timeout=10)
            if not r.ok:
                raise FirebaseError("Login perangkat gagal: {} {}".format(r.status_code, r.text[:200]))
            j = r.json()
            self.id_token = j["idToken"]
            self.refresh_token = j["refreshToken"]
            self.expires_at = time.time() + int(j.get("expiresIn", 3600))
            return self.id_token

    # ---------- Realtime Database ----------
    def _rtdb(self, method, path, data=None, timeout=5):
        url = "{}/{}.json".format(self.db_url, path.strip("/"))
        r = self._s().request(method, url, params={"auth": self.token()}, json=data, timeout=timeout)
        if not r.ok:
            raise FirebaseError("RTDB {} {} -> {} {}".format(method, path, r.status_code, r.text[:200]))
        return r.json() if r.content else None

    def rtdb_put(self, path, data, timeout=5):
        return self._rtdb("PUT", path, data, timeout)

    def rtdb_patch(self, path, data, timeout=5):
        return self._rtdb("PATCH", path, data, timeout)

    def rtdb_get(self, path, timeout=5):
        return self._rtdb("GET", path, None, timeout)

    def rtdb_delete(self, path, timeout=5):
        return self._rtdb("DELETE", path, None, timeout)

    # ---------- Firestore ----------
    def _fs_base(self):
        return "{}/projects/{}/databases/(default)/documents".format(self.ep["firestore"], self.project_id)

    def fs_add(self, collection, doc, timeout=10):
        r = self._s().post("{}/{}".format(self._fs_base(), collection),
                           headers={"Authorization": "Bearer " + self.token()},
                           json={"fields": to_fs_fields(doc)}, timeout=timeout)
        if not r.ok:
            raise FirebaseError("Firestore add -> {} {}".format(r.status_code, r.text[:200]))
        return r.json().get("name", "").split("/")[-1]

    def fs_set(self, collection, doc_id, doc, merge=True, timeout=10, must_not_exist=False):
        params = [("updateMask.fieldPaths", k) for k in doc.keys()] if merge else []
        if must_not_exist:
            params.append(("currentDocument.exists", "false"))
        r = self._s().patch("{}/{}/{}".format(self._fs_base(), collection, doc_id),
                            headers={"Authorization": "Bearer " + self.token()},
                            params=params, json={"fields": to_fs_fields(doc)}, timeout=timeout)
        if not r.ok:
            raise FirebaseError("Firestore set -> {} {}".format(r.status_code, r.text[:200]))

    # ---------- Storage ----------
    def storage_upload(self, path, data, content_type="image/jpeg", timeout=20):
        enc = quote(path, safe="")
        url = "{}/b/{}/o".format(self.ep["storage"], self.bucket)
        r = self._s().post(url, params={"uploadType": "media", "name": path},
                           headers={"Authorization": "Firebase " + self.token(), "Content-Type": content_type},
                           data=data, timeout=timeout)
        if not r.ok:
            raise FirebaseError("Storage upload -> {} {}".format(r.status_code, r.text[:200]))
        tok = (r.json().get("downloadTokens") or "").split(",")[0]
        return "{}/b/{}/o/{}?alt=media&token={}".format(self.ep["storage"], self.bucket, enc, tok)
