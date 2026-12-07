#!/usr/bin/env python3
"""Abobo admissions MVP development server. See README.md before deployment."""
import json, os, re, threading, time, urllib.request, urllib.error
from datetime import datetime, timezone
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
SUPABASE_BASE = 'https://mhrbgoriltfglfatudey.supabase.co'
SUPABASE_PUBLIC_KEY = 'sb_publishable_ktiw6Ul7DoA-zl2FQUvh9A_SORSNp2-'
STARTED = time.time()
EVENTS = deque(maxlen=100)
FILES = {'/': 'index.html', '/index.html': 'index.html', '/about.html': 'about.html', '/contact.html': 'contact.html', '/portal.html': 'portal.html', '/programmes.html': 'programmes.html', '/admissions.html': 'admissions.html', '/campus.html': 'campus.html', '/apply.html': 'apply.html', '/admin.html': 'admin.html', '/roster.html': 'roster.html', '/staff.html': 'staff.html', '/reset.html': 'reset.html', '/upload.html': 'upload.html', '/curriculum.html': 'curriculum.html', '/gallery.html': 'gallery.html', '/blog.html': 'blog.html', '/auth-client.js': 'auth-client.js'}
PROGRAMMES = {'Community Health Technology', 'Public Health Technology', 'Medical Laboratory Technology', 'Pharmaceutical Technology', 'Health Information Management', 'Health Care Administration', 'Health Services Management', 'Undecided'}
attempts = defaultdict(deque)
lock = threading.Lock()

def setup():
    event('Preview server started')

def limited(key, max_count, period):
    now=time.time()
    with lock:
        q=attempts[key]
        while q and q[0] < now-period: q.popleft()
        if len(q)>=max_count: return True
        q.append(now)
        return False

def event(label):
    # Whitelisted operational events only; no names, contact details, IPs, tokens or payloads.
    with lock: EVENTS.appendleft({'at':datetime.now(timezone.utc).isoformat(), 'event':label})
    persist_event(label)

EVENT_LOG = Path(os.environ.get('ABOBO_EVENT_LOG', str(ROOT / 'data' / 'server_events.jsonl')))

def persist_event(label):
    # Durable copy to a local JSONL file; survives restarts. Never blocks the request path.
    def _write():
        try:
            EVENT_LOG.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            entry = json.dumps({'at': datetime.now(timezone.utc).isoformat(), 'event': label}) + '\n'
            with lock:
                with open(EVENT_LOG, 'a', encoding='utf-8') as f:
                    f.write(entry)
        except OSError:
            pass
    threading.Thread(target=_write, daemon=True).start()

class Handler(BaseHTTPRequestHandler):
    server_version='AboboMVP/1.0'
    def log_message(self, fmt, *args):
        # Suppress raw HTTP logs: request URLs and addresses may contain sensitive data.
        return
    def headers_common(self):
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','strict-origin-when-cross-origin')
        self.send_header('Permissions-Policy','camera=(self), microphone=(), geolocation=()')
        self.send_header('Cache-Control','no-store')
    def response(self, code, data, mime='application/json; charset=utf-8', extra=None):
        body=json.dumps(data).encode() if mime.startswith('application/json') else data
        self.send_response(code);self.headers_common();self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        for k,v in (extra or {}).items():self.send_header(k,v)
        self.end_headers();self.wfile.write(body)
    def same_origin(self):
        origin=self.headers.get('Origin')
        fetch=self.headers.get('Sec-Fetch-Site','')
        if fetch in ('cross-site','same-site'): return False
        if origin:
            parsed=urlsplit(origin)
            return parsed.scheme in ('http','https') and parsed.netloc.lower()==self.headers.get('Host','').lower()
        # Non-browser clients do not send Origin. Browser requests must be same-origin.
        return not fetch or fetch in ('same-origin','none')
    def json_body(self):
        if self.headers.get_content_type()!='application/json': raise ValueError('Invalid content type')
        try: size=int(self.headers.get('Content-Length','0'))
        except ValueError: raise ValueError('Invalid request')
        if size<1 or size>8192: raise ValueError('Invalid request size')
        try: obj=json.loads(self.rfile.read(size))
        except (ValueError,UnicodeDecodeError): raise ValueError('Invalid JSON')
        if not isinstance(obj,dict): raise ValueError('Invalid request')
        return obj
    def require_role(self, role):
        token = self.headers.get('Authorization', '')
        if not re.fullmatch(r'Bearer [A-Za-z0-9._-]{20,8192}', token):
            self.response(401, {'error':'Sign in with an authorised account.'}); return False
        rpc = {'staff':'abobo_staff_is_authorized','admin':'abobo_admin_is_authorized'}[role]
        req=urllib.request.Request(SUPABASE_BASE+'/rest/v1/rpc/'+rpc, data=b'{}', method='POST',
              headers={'Authorization':token,'apikey':SUPABASE_PUBLIC_KEY,'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=10) as res:
                allowed=json.loads(res.read(1000)) is True
        except urllib.error.HTTPError as e:
            if e.code in (401,403): self.response(401,{'error':'Your session is invalid or expired.'})
            else: self.response(503,{'error':'Access verification is temporarily unavailable.'})
            return False
        except (OSError,ValueError):
            self.response(503,{'error':'Access verification is temporarily unavailable.'}); return False
        if not allowed:
            self.response(403, {'error': 'This account is not authorised as an administrator.' if role == 'admin' else 'Staff access requires an authorised account.'}); return False
        return True
    def supabase_rpc(self, name, payload, token=None):
        headers={'apikey':SUPABASE_PUBLIC_KEY,'Content-Type':'application/json'}
        if token: headers['Authorization']=token
        req=urllib.request.Request(SUPABASE_BASE+'/rest/v1/rpc/'+name, data=json.dumps(payload).encode(), method='POST', headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=15) as res:
                raw=res.read(200000)
                return res.status, json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            raw=e.read(200000)
            try: data=json.loads(raw) if raw else None
            except ValueError: data=None
            return e.code, data
        except (OSError, ValueError):
            return 503, None
    def do_GET(self):
        path=urlsplit(self.path).path
        if path in FILES:
            try: data=(ROOT / FILES[path]).read_bytes()
            except OSError: return self.response(404,{'error':'Not found'})
            return self.response(200,data,'application/javascript; charset=utf-8' if path.endswith('.js') else 'text/html; charset=utf-8', {'X-Robots-Tag':'noindex, nofollow, noarchive'} if path in ('/staff.html','/admin.html','/roster.html','/curriculum.html') else None)
        if path=='/api/staff/applications':
            if not self.require_role('staff'): return
            token=self.headers.get('Authorization','')
            status, rows = self.supabase_rpc('abobo_list_admissions_enquiries', {}, token)
            if status != 200 or not isinstance(rows, list):
                event('Admissions database unavailable')
                return self.response(503,{'error':'Admissions data is temporarily unavailable.'})
            event('Admissions enquiries viewed')
            return self.response(200,{'applications':rows})
        if path=='/api/admin/health':
            if not self.require_role('admin'): return
            with lock: recent=list(EVENTS)
            token=self.headers.get('Authorization','')
            durable=[]
            try:
                if EVENT_LOG.exists():
                    with open(EVENT_LOG, 'r', encoding='utf-8') as f:
                        for line in f:
                            line=line.strip()
                            if line:
                                try: durable.append(json.loads(line))
                                except ValueError: pass
            except OSError: pass
            durable=durable[-100:]
            return self.response(200,{'server':'Running','uptime_seconds':int(time.time()-STARTED),'admissions_database':'Supabase connected','events':recent,'durable_events':durable,'scope':'In-memory events show the current process; durable_events are stored in a local file and survive restarts. Staff activity is shown separately from Supabase.'})
        if path=='/api/uploads':
            # List uploaded files (temp upload page - no auth, preview use only)
            import mimetypes, json as _json
            upload_dir = ROOT / 'data' / 'uploads'
            upload_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
            # Load description/label metadata
            meta = {}
            meta_path = upload_dir / '_meta.json'
            if meta_path.exists():
                try:
                    meta = _json.loads(meta_path.read_text(encoding='utf-8'))
                except (ValueError, OSError):
                    meta = {}
            files=[]
            for f in sorted(upload_dir.iterdir()):
                if f.is_file() and f.name != '_meta.json':
                    stat=f.stat()
                    mime=mimetypes.guess_type(str(f))[0] or 'application/octet-stream'
                    m = meta.get(f.name, {})
                    files.append({'name':f.name,'size':stat.st_size,'modified':datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),'mime':mime,'label':m.get('label',''),'description':m.get('description','')})
            return self.response(200,{'files':files})
        if path.startswith('/api/uploads/'):
            # Serve a single uploaded file (temp upload page - preview use only)
            import mimetypes
            fname = path[len('/api/uploads/'):]
            if '/' in fname or '\\' in fname or '..' in fname:
                return self.response(400,{'error':'Invalid file name.'})
            upload_dir = ROOT / 'data' / 'uploads'
            filepath = upload_dir / fname
            if not filepath.exists() or not filepath.is_file():
                return self.response(404,{'error':'File not found.'})
            data = filepath.read_bytes()
            mime = mimetypes.guess_type(fname)[0] or 'application/octet-stream'
            return self.response(200, data, mime + '; charset=utf-8')
        if path.startswith('/img/'):
            # Serve enhanced images for site pages
            import mimetypes
            fname = path[len('/img/'):]
            if '/' in fname or '\\' in fname or '..' in fname:
                return self.response(400,{'error':'Invalid file name.'})
            img_dir = ROOT / 'data' / 'enhanced'
            filepath = img_dir / fname
            if not filepath.exists() or not filepath.is_file():
                return self.response(404,{'error':'Image not found.'})
            data = filepath.read_bytes()
            mime = mimetypes.guess_type(fname)[0] or 'application/octet-stream'
            return self.response(200, data, mime + '; charset=utf-8')
        self.response(404,{'error':'Not found'})
    def do_POST(self):
        path=urlsplit(self.path).path
        if not self.same_origin():return self.response(403,{'error':'Cross-origin requests are not allowed.'})
        if path=='/api/applications':
            if limited(('apply',self.client_address[0]),12,3600):return self.response(429,{'error':'Too many submissions. Please try again later.'})
            try:
                d=self.json_body()
                def field(k,maximum,required=True):
                    v=d.get(k,'')
                    if not isinstance(v,str): raise ValueError('Invalid form data.')
                    v=v.strip()
                    if (required and not v) or len(v)>maximum or any(ord(c)<32 and c not in '\n\r\t' for c in v):raise ValueError('Please check your details and try again.')
                    return v
                def opt(k,maximum):
                    v=d.get(k,'')
                    if v is None: return ''
                    if not isinstance(v,str): raise ValueError('Invalid form data.')
                    v=v.strip()
                    if len(v)>maximum or any(ord(c)<32 and c not in '\n\r\t' for c in v):raise ValueError('Please check your details and try again.')
                    return v
                name=field('full_name',100);phone=field('phone',25);email=field('email',254,False);programme=field('programme',80);message=field('message',1000,False)
                if len(name)<2 or not re.fullmatch(r'[+0-9() .-]{7,25}',phone) or len(re.sub(r'\D','',phone))<7:raise ValueError('Enter a valid name and telephone number.')
                if email and not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email):raise ValueError('Enter a valid email address.')
                if programme not in PROGRAMMES:raise ValueError('Choose a programme from the list.')
                if d.get('consent') is not True:raise ValueError('Please agree to the data notice.')
                # Extended application details (entry qualifications, personal info, documents)
                date_of_birth=opt('date_of_birth',20);sex=opt('sex',20);state_of_origin=opt('state_of_origin',80)
                local_gov=opt('local_gov',80);address=opt('address',300);olevel_exam=opt('olevel_exam',40)
                utme_score=opt('utme_score',10);jamb_reg_no=opt('jamb_reg_no',30);session=opt('session',40)
                heard_about=opt('heard_about',120)
                if date_of_birth and not re.fullmatch(r'\d{4}-\d{2}-\d{2}',date_of_birth):raise ValueError('Enter a valid date of birth.')
                if utme_score and not re.fullmatch(r'\d{1,5}',utme_score):raise ValueError('Enter a valid UTME score (numbers only).')
                details={
                    'date_of_birth':date_of_birth,'sex':sex,'state_of_origin':state_of_origin,
                    'local_gov':local_gov,'address':address,'olevel_exam':olevel_exam,
                    'utme_score':utme_score,'jamb_reg_no':jamb_reg_no,'session':session,
                    'heard_about':heard_about,
                    'direct_entry':bool(d.get('direct_entry')),
                    'chew_certificate':bool(d.get('chew_certificate')),
                    'documents_confirmed':bool(d.get('documents_confirmed')),
                }
            except ValueError as e:return self.response(400,{'error':str(e)})
            status, data = self.supabase_rpc('abobo_submit_admissions_enquiry', {'p_full_name':name,'p_phone':phone,'p_email':email,'p_programme':programme,'p_message':message,'p_consent':True,'p_details':details})
            if status != 200 or not isinstance(data, str) or not data:
                msg=''
                if isinstance(data, dict):
                    msg=str(data.get('message') or data.get('error') or data.get('hint') or '')
                if 'Too many submissions' in msg:
                    return self.response(429,{'error':'Too many submissions. Please try again later.'})
                event('Admissions database unavailable')
                return self.response(502,{'error':'Admissions service is temporarily unavailable. Please try again later.'})
            event('Admissions enquiry received')
            return self.response(201,{'reference':data})
        if path=='/api/upload':
            # Temporary image upload for curriculum/site photos. Preview use only.
            try:
                length = int(self.headers.get('Content-Length', '0'))
            except ValueError:
                return self.response(400, {'error': 'Invalid upload.'})
            if length < 1 or length > 10 * 1024 * 1024:
                return self.response(413, {'error': 'File too large. Max 10 MB.'})
            raw = self.rfile.read(length)
            content_type = self.headers.get('Content-Type', '')
            if 'multipart/form-data' not in content_type:
                return self.response(400, {'error': 'Upload must be multipart/form-data.'})
            boundary = None
            for part in content_type.split(';'):
                part = part.strip()
                if part.startswith('boundary='):
                    boundary = part[len('boundary='):].strip('"')
            if not boundary:
                return self.response(400, {'error': 'Missing upload boundary.'})
            sep = b'--' + boundary.encode()
            parts = raw.split(sep)
            file_data = None
            file_name = None
            label = 'uncategorized'
            description = ''
            for part in parts:
                if not part or part in (b'--', b'--\r\n', b'\r\n'):
                    continue
                part = part.strip(b'\r\n')
                if not part:
                    continue
                header_end = part.find(b'\r\n\r\n')
                if header_end < 0:
                    continue
                header_text = part[:header_end].decode('utf-8', errors='replace')
                body = part[header_end + 4:]
                if 'name="file"' in header_text:
                    file_data = body
                    cd = [h for h in header_text.split('\r\n') if 'filename=' in h]
                    if cd:
                        fn = cd[0].split('filename="')[-1].split('"')[0] if 'filename="' in cd[0] else cd[0].split('filename=')[-1].strip()
                        file_name = fn if fn else 'upload.bin'
                elif 'name="label"' in header_text:
                    label = body.decode('utf-8', errors='replace').strip() or 'uncategorized'
                elif 'name="description"' in header_text:
                    description = body.decode('utf-8', errors='replace').strip()
            if not file_data:
                return self.response(400, {'error': 'No file provided.'})
            import re as _re
            safe_name = _re.sub(r'[^A-Za-z0-9._-]', '_', file_name or 'upload.bin')
            if not safe_name:
                safe_name = 'upload.bin'
            safe_label = _re.sub(r'[^A-Za-z0-9_-]', '_', label)
            final_name = f'{safe_label}_{safe_name}'
            upload_dir = ROOT / 'data' / 'uploads'
            upload_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
            filepath = upload_dir / final_name
            filepath.write_bytes(file_data)
            # Persist label + description metadata so the file list can show them
            meta_path = upload_dir / '_meta.json'
            try:
                import json as _json
                meta = {}
                if meta_path.exists():
                    try:
                        meta = _json.loads(meta_path.read_text(encoding='utf-8'))
                    except (ValueError, OSError):
                        meta = {}
                meta[final_name] = {'label': label, 'description': description}
                meta_path.write_text(_json.dumps(meta, indent=2, ensure_ascii=False), encoding='utf-8')
            except OSError:
                pass
            event(f'Image uploaded: {label}')
            return self.response(201, {'name': final_name, 'label': label, 'description': description, 'size': len(file_data)})
        self.response(404,{'error':'Not found'})

if __name__=='__main__':
    setup()
    port=int(os.environ.get('PORT','8001'))
    print('College preview listening on port',port,flush=True)
    ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
