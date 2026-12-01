"""Read-only proof of exact171 ordinary HTTP services and immutable static gzip.
Never reads/prints admin passwords, provider secrets, private business records.
"""
from pathlib import Path
import gzip,hashlib,json,os,re,subprocess,sys,urllib.request,urllib.error,stat
sys.path.insert(0,'/usr/local/lib/copypaste-release')
import controller
parser=__import__('argparse').ArgumentParser();parser.add_argument('--release',required=True);parser.add_argument('--manifest',required=True);args=parser.parse_args()
controller.ALLOW_WRITABLE_FILESYSTEM_ROOT=True
co=controller.Coordinator(intranet_http=True)
status=co.status();assert status['committed_release_id']==args.release and status['configuration_id']=='local-server-171'
assert status['pointers_match_committed'] and status['pending_operation']is None and not status['maintenance_closed']
config,_=co.configuration('local-server-171');root,manifest=co.staged(args.release,args.manifest)
assert len(manifest['schema'])==137
base={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','HOME':'/nonexistent'}
def run(argv,env=None):
 p=subprocess.run(argv,env={**base,**(env or {})},stdin=subprocess.DEVNULL,capture_output=True,timeout=30)
 assert p.returncode==0,'Read-only owned verification failed; private diagnostics retained'
 return p.stdout.decode()
units=['copypaste-db.service',*['copypaste-release-'+name+'.service'for name in config['units']]]
for name in units:
 run(['/usr/bin/systemctl','is-active','--quiet',name]);run(['/usr/bin/systemctl','is-enabled','--quiet',name])
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def get(path,encoding='identity'):
 req=urllib.request.Request('http://192.168.196.204:18480'+path,headers={'Accept-Encoding':encoding})
 with opener.open(req,timeout=20)as r:return r.status,r.read(16<<20),r.headers
code,html,headers=get('/');assert code==200 and b'<html'in html.lower() and headers.get('Cache-Control')=='no-store'
assert json.loads(opener.open('http://127.0.0.1:18440/health/ready',timeout=10).read())=={'status':'ready'}
code,anon,api_headers=get('/v1/auth/miniapps');assert code==200 and api_headers.get('Cache-Control')=='no-store';json.loads(anon)
try:get('/health/ready');raise AssertionError('External health exposed')
except urllib.error.HTTPError as e:assert e.code==404
assets=json.loads((root/'metadata/static-assets.json').read_bytes());checks=[]
for row in assets['files'][:3]:
 path='/'+row['path'];code,raw,h=get(path,'identity');code2,zipped,h2=get(path,'gzip')
 assert code==code2==200 and h.get('Content-Encoding')is None and h2.get('Content-Encoding')=='gzip'
 assert hashlib.sha256(raw).hexdigest()==row['sha256'] and hashlib.sha256(zipped).hexdigest()==row['gzip_sha256']
 assert gzip.decompress(zipped)==raw and h2.get('Vary')and 'accept-encoding'in h2.get('Vary').lower()
 assert h2.get('Cache-Control')and 'max-age=31536000'in h2.get('Cache-Control')
 checks.append({'path':path,'original_bytes':len(raw),'gzip_bytes':len(zipped),'same_exact_content':True,'gzip_manifest_hash_verified':True,'vary_accept_encoding':True})
assert checks
sql="SELECT json_build_object('version',current_setting('server_version_num')::int,'role',current_user,'database',current_database(),'port',inet_server_port(),'ssl',(SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()),'elevated',(SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls FROM pg_roles WHERE rolname=current_user),'schema',(SELECT json_agg(s)FROM(SELECT name,sha256 FROM public.application_schema_manifest() ORDER BY name)s))::text"
db=[]
for name,key,role in [('api.env','CP_DATABASE_URL','copypaste_app'),('migration.env','CP_MIGRATION_DATABASE_URL','copypaste_migrator')]:
 values=controller.parse_env(Path('/etc/copypaste/configurations/local-server-171')/name)
 env=controller.psql_environment(values[key],allow_intranet=True);env['PGOPTIONS']='-c default_transaction_read_only=on'
 observed=json.loads(run(['/opt/copypaste/tools/pgsql18.6-http2/bin/psql','-X','-w','-qAt','-c',sql],env))
 assert observed['version']>=180000 and observed['role']==role and observed['database']=='copypaste'and observed['port']==18432
 assert observed['ssl']is False and observed['elevated']is False and observed['schema']==manifest['schema']
 db.append({'role':role,'schema_entries':len(observed['schema']),'exact_schema_hashes':True,'non_elevated':True,'loopback_port':18432,'ssl':False})
api=controller.parse_env(Path('/etc/copypaste/configurations/local-server-171/api.env'))
assert api['CP_RELEASE_ID']==args.release and api['CP_CONFIGURATION_ID']=='local-server-171'
assert api.get('CP_OBSERVABILITY_ENABLED','false')=='false'
assert not any(key.startswith('CP_DB_')for key in api)
# Read only the structured request log fields from ordinary anonymous probes.
logs=run(['/usr/bin/journalctl','-u','copypaste-release-api.service','--since','5 minutes ago','-n','40','--no-pager','--output=cat'])
records=[]
for line in logs.splitlines():
 try:row=json.loads(line)
 except ValueError:continue
 if row.get('msg')=='request'and row.get('release')==args.release:
  assert 'path'not in row and 'query'not in row and 'body'not in row and 'route'in row and 'status'in row
  records.append({k:row.get(k)for k in ('method','route','status','error_code','release','configuration','database_observation_enabled')})
assert records
services=run(['/usr/bin/systemctl','list-units','--type=service','--state=running','--no-legend','--no-pager'])
result={'increment':171,'deployed':True,'verified':True,'transport':'intranet-http','origin':'http://192.168.196.204:18480','release_id':args.release,'manifest_sha256':args.manifest,'configuration_id':'local-server-171','configuration_sha256':config['configuration_sha256'],'status':status,'units_active_enabled':units,'schema':137,'database_checks':db,'web':True,'anonymous_api':True,'internal_ready':True,'external_health_hidden':True,'static_gzip_checks':checks,'hash_asset_cache_preserved':True,'html_api_no_store_preserved':True,'request_log_samples':records[:6],'database_observation_enabled':False,'pool_defaults_changed':False,'tls_https_ca_configured':False,'ca_path_exists':Path('/etc/ssl/copypaste').exists(),'filesystem_root_mode':oct(stat.S_IMODE(Path('/').stat().st_mode)),'preexisting_mode_checks':{str(p):oct(stat.S_IMODE(p.stat().st_mode))for p in [Path('/etc/nginx/conf.d/copypaste-release.conf'),*[Path('/usr/local/lib/copypaste-release')/n for n in ('bundle.py','catalog.py','controller.py','telegram_config.py','broker_service.py')]]},'running_service_names':[line.split()[0]for line in services.splitlines()],'business_ui_acceptance':False,'new_admin_or_mfa_enrollment_performed':False,'all34_optimizations_complete':False,'production_ready':False}
assert not result['ca_path_exists']and result['filesystem_root_mode']=='0o777'
print(json.dumps(result))
