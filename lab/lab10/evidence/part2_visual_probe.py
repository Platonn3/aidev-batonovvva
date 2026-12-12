"""Capture UI states using design.md samples; never persist a live invite secret."""
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / 'scripts'))
from local_runtime import local_server

source = r'''
const {chromium}=require('./frontend/node_modules/playwright');
const fs=require('fs');
(async()=>{
 const browser=await chromium.launch();
 const context=await browser.newContext({baseURL:'http://localhost:8000'});
 const guest=await browser.newContext({baseURL:'http://localhost:8000'});
 const page=await context.newPage();const results=[];
 const headers={Origin:'http://localhost:8000'};
 async function shot(name,p=page){
  for(const width of [1280,360]){
   await p.setViewportSize({width,height:width===360?844:800});
   await p.evaluate(()=>new Promise(requestAnimationFrame));
   const overflow=await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
   if(overflow)throw new Error('Horizontal overflow: '+name);
   await p.screenshot({path:`lab/lab10/evidence/screens/${name}-${width}.png`,fullPage:true});
   results.push({screen:name,width,horizontalOverflow:overflow});
  }
 }
 try{
  fs.mkdirSync('lab/lab10/evidence/screens',{recursive:true});
  let r=await context.request.post('/api/v1/auth/register',{headers,data:{email:'anna@example.com',password:'Example9!'}});
  if(r.status()===409)r=await context.request.post('/api/v1/auth/login',{headers,data:{email:'anna@example.com',password:'Example9!'}});
  if(![200,201].includes(r.status()))throw new Error('Synthetic login failed');
  await page.goto('/');await page.getByRole('heading',{name:'Мои поездки'}).waitFor();await page.getByRole('button',{name:'Создать поездку'}).waitFor();
  await shot('03-list');
  await page.getByRole('button',{name:'Создать поездку'}).click();
  await page.getByLabel('Название',{exact:true}).fill('Казань');await page.getByLabel('Дата начала').fill('2027-06-01');await page.getByLabel('Дата окончания').fill('2027-06-05');await page.getByLabel('Место назначения').fill('Казань');await shot('04-trip-form');
  await page.getByRole('button',{name:'Создать поездку'}).click();await page.getByRole('heading',{name:'Казань',exact:true}).waitFor();await shot('05-empty-trip');
  await page.getByRole('button',{name:'Добавить мероприятие'}).click();
  const event=page.getByRole('dialog',{name:'Новое мероприятие'});await event.getByLabel('Название',{exact:true}).fill('Прогулка по улице Баумана');await event.getByLabel('Дата',{exact:true}).fill('2027-06-01');await event.getByLabel('Время',{exact:true}).fill('10:00');await event.getByLabel('Описание').fill('Главная пешеходная улица Казани');await event.getByLabel('Локация (необязательно)').fill('ул. Баумана');await shot('09-event-form');
  await event.getByRole('button',{name:'Добавить',exact:true}).click();await page.locator('article').waitFor();await shot('05-route');
  await page.getByRole('button',{name:'Пригласить',exact:true}).click();
  const invite=page.getByRole('dialog',{name:'Пригласить в поездку'});await invite.getByLabel('Ссылка-приглашение').waitFor();const url=await invite.getByLabel('Ссылка-приглашение').inputValue();
  await invite.getByLabel('Ссылка-приглашение').evaluate(el=>{el.value='https://travelmate.example/join/7f3a2b';});await shot('07-invitation');await invite.getByRole('button',{name:'Отмена'}).click();
  await page.locator('article').getByRole('button',{name:'Удалить',exact:true}).click();await page.getByRole('dialog',{name:'Удалить мероприятие?'}).waitFor();await shot('06-delete-event');await page.getByRole('dialog').getByRole('button',{name:'Отмена'}).click();
  await page.locator('.trip-card').first().getByRole('button',{name:'Удалить',exact:true}).click();await page.getByRole('dialog',{name:'Удалить поездку?'}).waitFor();await shot('06-delete-trip');await page.getByRole('dialog').getByRole('button',{name:'Отмена'}).click();
  const guestPage=await guest.newPage();await guestPage.goto(url);await guestPage.getByText('Войдите или зарегистрируйтесь, чтобы присоединиться').waitFor();await shot('08-join-guest',guestPage);
  await page.goto('/trips/not-a-uuid');await page.getByRole('alert').waitFor();await shot('05-access-denied');
  fs.writeFileSync('lab/lab10/evidence/part2-visual-results.json',JSON.stringify(results,null,2)+'\n');console.log(JSON.stringify({screens:results.length,horizontalOverflow:false,liveInvitationMasked:true}));
 } finally{await guest.close();await context.close();await browser.close();}
})().catch(e=>{console.error(e.message);process.exitCode=1;});
'''
with local_server('serve_built.py', 8000, arguments=('--test',)):
    subprocess.run(['node', '-e', source], cwd=ROOT, check=True)
