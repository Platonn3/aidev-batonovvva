"""Use the same isolated macOS browser-home setting as scripts/e2e.py."""
import os,subprocess,tempfile
source="""const {chromium,firefox,webkit}=require('./frontend/node_modules/playwright'); (async()=>{for(const [name,type] of Object.entries({chromium,firefox,webkit})){const b=await type.launch(); console.log(JSON.stringify({name,version:await b.version()})); await b.close();}})().catch(e=>{console.error(e.message);process.exitCode=1;});"""
with tempfile.TemporaryDirectory(prefix='travelmate-part3-browser-home-',ignore_cleanup_errors=True) as home:
    result=subprocess.run(['node','-e',source],env={**os.environ,'CFFIXED_USER_HOME':home})
    raise SystemExit(result.returncode)
