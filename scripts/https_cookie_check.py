"""Verify Secure/HttpOnly cookie in an actual browser over local HTTPS."""

import os
import subprocess
import sys

from local_runtime import ROOT, local_server

sys.path.insert(0, str(ROOT / "backend"))
from app.db import configured_test_database, migrate

url = configured_test_database()
source = r"""
const { chromium } = require('./frontend/node_modules/playwright');
(async () => {
 const browser = await chromium.launch();
 try {
  const context = await browser.newContext({ignoreHTTPSErrors:true});
  const page = await context.newPage();
  const email = `https-${Date.now()}@example.com`;
  await page.goto('https://localhost:8443/register');
  await page.getByLabel('Электронная почта').fill(email);
  await page.getByLabel('Пароль').fill('Example9!');
  await page.getByRole('button',{name:'Зарегистрироваться'}).click();
  await page.getByText(email,{exact:true}).waitFor();
  const cookie = (await context.cookies()).find(c=>c.name==='session');
  if (!cookie || !cookie.secure || !cookie.httpOnly || cookie.sameSite!=='Lax' || cookie.path!=='/' || cookie.expires!==-1) throw Error('Cookie flags differ from contract');
  if (await page.evaluate(()=>document.cookie.includes('session='))) throw Error('Session visible to JavaScript');
  await page.getByRole('button',{name:'Выйти'}).click();
  await page.getByRole('button',{name:'Войти'}).waitFor();
  const denied = await context.request.get('https://localhost:8443/api/v1/auth/me',{headers:{Cookie:`session=${cookie.value}`}});
  if(denied.status()!==401) throw Error('Old cookie still grants access');
  console.log(JSON.stringify({result:'PASS',browser:await browser.version(),secure:true,httpOnly:true,sameSite:'Lax',sessionCookie:true,jsCannotRead:true,oldTokenDenied:true}));
 } finally { await browser.close(); }
})().catch(error=>{console.error(error.message);process.exitCode=1;});
"""
with local_server(
    "serve_tls.py",
    8443,
    secure=True,
    env={**os.environ, "DATABASE_URL": url, "PUBLIC_ORIGIN": "https://localhost:8443"},
    before_start=lambda: migrate(url, "head"),
):
    subprocess.run(["node", "-e", source], cwd=ROOT, check=True)
