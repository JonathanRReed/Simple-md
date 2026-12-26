"""Typing in the old app: 100,000 characters, 100 single letters at start, middle and end, 30 ms apart.
work = the synchronous editor work of one letter; frame = until the next frame has been handed over."""
from lib import *
f=D+'/files/type.md'; n=int(sys.argv[1])
js="""(async () => { const until=async t=>{for(let i=0;i<400;i++){const v=t();if(v)return v;await new Promise(r=>setTimeout(r,25))}throw new Error('no editor')};
 const c=await until(()=>document.querySelector('.cm-content[contenteditable="true"]')); const v=await until(()=>c.cmTile?.root?.view); v.focus(); const out={length:v.state.doc.length};
 for(const [name,at] of [['start',5],['middle',50000],['end',v.state.doc.length-2]]){ let p=at; v.dispatch({selection:{anchor:p},scrollIntoView:true}); await new Promise(r=>setTimeout(r,500)); const work=[],frame=[];
  for(let i=0;i<100;i++){ const a=performance.now(); v.dispatch({changes:{from:p,insert:'x'},selection:{anchor:++p},userEvent:'input.type',scrollIntoView:true}); work.push(performance.now()-a);
   await new Promise(r=>requestAnimationFrame(()=>{const m=new MessageChannel();m.port1.onmessage=r;m.port2.postMessage(0)})); frame.push(performance.now()-a); await new Promise(r=>setTimeout(r,30)); }
  const q=(x,k)=>x.slice().sort((a,b)=>a-b)[Math.floor(k*x.length)]; out[name]={work50:q(work,.5),work95:q(work,.95),frame50:q(frame,.5),frame95:q(frame,.95)}; } return out })()"""
steps=D+'/tmp/type.json'; json.dump([{'record':{'name':'typing','eval':js}}],open(steps,'w'))
for i in range(n):
    g=D+'/tmp/type.md'; shutil.copy(f,g); e,p=old_env('typing',steps); e['SMD_INTENT']='edit'
    r=Run([OLD,'--user-data-dir='+p+'/data','--use-mock-keychain',g],e,lambda l:'"kind":"record"' in l,60); r.hit.wait(55); r.close()
    got=[l for _,l in r.lines if '"kind":"record"' in l]
    if not got: print('NO RECORD',[l[:200] for _,l in r.lines[-4:]]); sys.exit(4)
    row=dict(kind='typing',app='old',value=json.loads(got[0].split(' ',1)[1])['value'],load=round(os.getloadavg()[0],1)); open(D+'/results.jsonl','a').write(json.dumps(row)+'\n'); print(row,flush=True)
