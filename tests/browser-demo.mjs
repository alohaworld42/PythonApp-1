import { spawn } from 'node:child_process'
import { once } from 'node:events'
import assert from 'node:assert/strict'
const { chromium }=await import(process.env.PLAYWRIGHT_MODULE||'playwright')
const child=spawn(process.env.PYTHON||'python',['-c',[
'from app import create_app,db',
'from werkzeug.serving import make_server',
"app=create_app({'TESTING':True,'SQLALCHEMY_DATABASE_URI':'sqlite:///:memory:','SECRET_KEY':'synthetic-browser-only'})",
'with app.app_context(): db.create_all()',
"server=make_server('127.0.0.1',0,app)",
'print(server.server_port,flush=True)',
'server.serve_forever()',
].join('\n')],{cwd:new URL('..',import.meta.url),stdio:['ignore','pipe','pipe']})
let browser
try {
 const port=await new Promise((ok,fail)=>{
   const timer=setTimeout(()=>fail(Error('server timeout')),5000)
   child.stdout.once('data',d=>{clearTimeout(timer);ok(Number(String(d).trim()))})
   child.once('exit',()=>{clearTimeout(timer);fail(Error('server exited'))})
 })
 const base='http://127.0.0.1:'+port
 browser=await chromium.launch({executablePath:process.env.CHROMIUM_EXECUTABLE,args:['--no-sandbox']})
 const ctx=await browser.newContext(),page=await ctx.newPage(),errors=[],external=[]
 await page.route('**/*',r=>new URL(r.request().url()).origin===base?r.continue():(external.push(r.request().url()),r.abort()))
 page.on('pageerror',e=>errors.push(e.message))
 await page.goto(base+'/register')
 await page.getByLabel('Username',{exact:true}).fill('fixture')
 await page.getByLabel('Email',{exact:true}).fill('fixture@example.com')
 await page.getByLabel('Password',{exact:true}).fill('fixture-passphrase')
 await page.getByLabel('Confirm password',{exact:true}).fill('fixture-passphrase')
 await page.getByRole('button',{name:'Sign up'}).click()
 await page.getByRole('heading',{name:'Your local product list'}).waitFor()
 await page.getByRole('button',{name:'Logout'}).click()
 await page.getByRole('heading',{name:'Login'}).waitFor()
 await page.getByLabel('Email',{exact:true}).fill('fixture@example.com')
 await page.getByLabel('Password',{exact:true}).fill('fixture-passphrase')
 await page.getByRole('button',{name:'Login'}).click()
 await page.getByText('No products imported.').waitFor()
 assert.deepEqual(errors,[]);assert.deepEqual(external,[])
 console.log('PASS actual isolated Chromium local register/logout/login, no external requests')
}finally{
 await browser?.close();child.kill();await once(child,'exit').catch(()=>{})
}
