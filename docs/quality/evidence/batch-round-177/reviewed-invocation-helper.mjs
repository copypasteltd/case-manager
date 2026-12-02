import fs from 'node:fs/promises';
import crypto from 'node:crypto';
import {ssh} from './memory_ssh_client.mjs';
const base='D:/dev/copypaste/内部管理/';
export async function invoke(c,action,attempt,planPin){
 if(!['plan','apply','verify'].includes(action)||!/^repair[1-9][0-9]*$/.test(attempt))throw Error('Explicit reviewed action/attempt required');
 const root=base+'case-manager/';
 const artifact=JSON.parse(await fs.readFile(root+'app/.local/batch-round-177/server-package-'+attempt+'/assembly.json','utf8'));
 const toolInfo=JSON.parse(await fs.readFile(root+'docs/quality/evidence/batch-round-177/177-root-reviewed-tools.json','utf8'));
 const frozen=JSON.parse(await fs.readFile(root+'docs/quality/evidence/batch-round-177/freeze-code-'+attempt+'.json','utf8'));
 for(const name of ['owned_deploy177.py','verify_owned_deploy177.py'])if(toolInfo.tools[name]!==frozen.source_file_sha256['app/scripts/'+name])throw Error('Reviewed tool source differs');
 const archive='/home/carzygod/case-manager-build/copypaste177-'+attempt+'-linux-amd64.tar.gz';
 let tool,args;
 if(action==='verify'){
  const applied=JSON.parse(await fs.readFile(root+'docs/quality/evidence/batch-round-177/177-activation-'+attempt+'.json','utf8'));
  if(applied.state!=='committed')throw Error('No completed activation to verify');
  tool='verify_owned_deploy177.py';args=['--release',artifact.release_id,'--manifest-sha256',artifact.manifest_sha256,'--configuration',applied.configuration_id,'--configuration-sha256',applied.configuration_sha256,'--baseline','/home/carzygod/case-manager-build/177-preservation-baseline-v2.json','--baseline-sha256',toolInfo.baseline_sha256];
 }else{
  tool='owned_deploy177.py';args=[action,'--archive',archive,'--archive-sha256',artifact.archive_sha256,'--manifest-sha256',artifact.manifest_sha256,'--expected-current','r-d941ed5727b0809c57dffe50','--expected-configuration','local-server-172','--expected-configuration-sha256','71a98e7f37056039ae2811794e28ed43c6af61f55d4d04779eb7818d2a950699','--new-configuration','local-server-177','--installed-tools-dir','/usr/local/lib/copypaste-release'];
  if(action==='apply'){if(!/^[a-f0-9]{64}$/.test(planPin??''))throw Error('Exact plan pin required');args.push('--plan-sha256',planPin);}
 }
 const path=toolInfo.directory+'/'+tool;
 const script=['#!/usr/bin/env bash','set -euo pipefail',"/usr/bin/python3 -I -B - <<'PY'",'from pathlib import Path','import hashlib,subprocess,sys,json',
  'tool=Path('+JSON.stringify(path)+');assert hashlib.sha256(tool.read_bytes()).hexdigest()=='+JSON.stringify(toolInfo.tools[tool]),
  'args=json.loads('+JSON.stringify(JSON.stringify(['/usr/bin/python3','-I','-B',path,...args]))+')',
  'result=subprocess.run(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=450,env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","HOME":"/nonexistent"})',
  'if result.stdout:sys.stdout.buffer.write(result.stdout)',
  'if result.stderr:sys.stderr.write("Reviewed tool stderr retained privately; SHA256="+hashlib.sha256(result.stderr).hexdigest()+chr(10))',
  'raise SystemExit(result.returncode)','PY',''].join('\n');
 const scriptPath=base+'.ops/177-'+action+'-'+attempt+'.sh';
 await fs.writeFile(scriptPath,script,{flag:'wx'});
 const reply=await ssh(c,['run','--script',scriptPath,'--sudo','--timeout','480'],510000);
 await fs.writeFile(base+'.ops/177-'+action+'-'+attempt+'-transport.json',reply.stdout,{flag:'wx'});
 let value;try{const env=JSON.parse(reply.stdout);value=JSON.parse(env.stdout);}catch{throw Error('Uncertain operation response; inspect target status before any replay');}
 const name=action==='plan'?'177-deployment-plan-':action==='apply'?'177-activation-':'177-deployment-verification-';
 await fs.writeFile(root+'docs/quality/evidence/batch-round-177/'+name+attempt+'.json',JSON.stringify(value,null,2)+'\n',{flag:'wx'});
 return {transportExit:reply.exitCode,timedOut:reply.timedOut,result:value};
}
