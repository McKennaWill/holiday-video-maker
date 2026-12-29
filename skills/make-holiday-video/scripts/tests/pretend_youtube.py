# a pretend Google: drops connections, answers 503, keeps only part of a chunk, forgets a session once
import http.server,json,threading,subprocess,os,sys,hashlib,urllib.parse as U,tempfile
P=sys.argv[1];D=tempfile.mkdtemp();f=D+'/v.mp4';data=os.urandom(1_000_003);open(f,'wb').write(data);G=dict(buf=b'',n=0,poll=0,ses=0,ins=0,vid=0,lock=False)
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def out(s,c,j=None,**h):
        b=json.dumps(j or {}).encode();s.send_response(c);[s.send_header(k,v) for k,v in h.items()];s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b)
    def body(s):return s.rfile.read(int(s.headers.get('Content-Length') or 0))
    def do_POST(s):
        b=s.body()
        if s.path=='/device/code':return s.out(200,dict(device_code='d',user_code='ABC-DEF',verification_url='https://www.google.com/device',expires_in=600,interval=1))
        if s.path=='/token':
            q=U.parse_qs(b.decode())
            if 'device_code' in q:
                G['poll']+=1;return s.out(428,dict(error='authorization_pending')) if G['poll']<3 else s.out(200,dict(access_token='A',refresh_token='R',expires_in=3600))
            return s.out(200,dict(access_token='A',expires_in=3600)) if q['refresh_token']==['R'] else s.out(400,dict(error='invalid_grant'))
        assert s.headers['Authorization']=='Bearer A';G['ins']+=1;G['meta']=json.loads(b);G['buf']=b'';G['ses']+=1;s.out(200,Location=f'http://127.0.0.1:{port}/up/{G["ses"]}')
    def do_PUT(s):
        b=s.body();G['n']+=1;cr=s.headers['Content-Range']
        if G['n']==4:return s.out(503)
        if G['n']==7:s.connection.close();return
        if G['n']==9:return s.out(404)
        if not cr.startswith('bytes */'):
            at=int(cr.split()[1].split('-')[0]);assert at==len(G['buf']),(at,len(G['buf']));G['buf']+=b if G['n']%5 else b[:len(b)//2]
        if len(G['buf'])==len(data):G['vid']+=1;return s.out(200,dict(id='VID'))
        s.out(308,**({'Range':f'bytes=0-{len(G["buf"])-1}'} if G['buf'] else {}))
    def do_GET(s):
        if 'channels' in s.path:return s.out(200,dict(items=[dict(snippet=dict(title='Fam'),status=dict(longUploadsStatus='allowed'))]))
        G['poll']+=1;s.out(200,dict(items=[dict(status=dict(uploadStatus='uploaded' if G['poll']%3 else 'processed',privacyStatus='private' if G['lock'] else G['meta']['status']['privacyStatus']),contentDetails=dict(duration='PT15M'))]))
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);port=srv.server_port;threading.Thread(target=srv.serve_forever,daemon=True).start()
E_=dict(os.environ,YT_AUTH=f'http://127.0.0.1:{port}',YT_API=f'http://127.0.0.1:{port}',YT_KEEP=D+'/k.json',YT_PART='100000',YT_NAP='0.01',NO_PROXY='127.0.0.1',no_proxy='127.0.0.1')
run=lambda *a:subprocess.run([sys.executable,P,*a],env=E_,capture_output=True,text=True,timeout=60)
r=run('upload',f,'--title','T');assert 'NOT_SIGNED_IN' in r.stderr,r
r=run('login','--client-id','c');assert 'SIGNED_IN' in r.stdout and 'ABC-DEF' in r.stdout and 'CHANNEL Fam' in r.stdout,r;assert oct(os.stat(D+'/k.json').st_mode)[-3:]=='600'
r=run('upload',f,'--title','T');print(r.stdout[-200:],r.stderr[-800:]);assert r.returncode==0 and 'UPLOAD_OK' in r.stdout and G['buf']==data and G['ses']==2 and G['meta']['status']['privacyStatus']=='unlisted'
r=run('upload',f,'--title','T');assert 'UPLOAD_OK' in r.stdout and G['vid']==1 and G['ins']==2,'sent twice'
G['lock']=True;r=run('upload',f,'--title','T');assert 'NOTE: asked for unlisted, YouTube made it private' in r.stdout,r
json.dump(dict(client_id='c',refresh_token='old'),open(D+'/k.json','w'));r=run('check');assert 'SIGN_IN_EXPIRED' in r.stderr and r.returncode,r
print('UPLOADER_OK')
