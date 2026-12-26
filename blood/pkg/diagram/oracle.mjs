// Only the comparison process imports the installed old app. No document code runs.
import {readFileSync,writeFileSync} from 'node:fs'
const pele=await import(process.env.HOME+'/.t3/projects/simple-md-blood/old-app/node_modules/pele/dist/pele.js')
const encode=(k,v)=>v instanceof Map ? Object.fromEntries(v) : v instanceof Set ? [...v] : v
for (const path of process.argv.slice(2)) {
  const src=readFileSync(path,'utf8')
  try {
    const opts={images:false,links:false}
    const drawing=pele.render(src,opts)
    const model=pele.parse(src)
    writeFileSync(path+'.old.svg',drawing.svg)
    writeFileSync(path+'.old',JSON.stringify(model,encode))
    if(process.env.MAC_SLOT_HELD && path.includes('bench-')){
      const samples=[]
      for(let i=0;i<31;i++){
        const begin=performance.now()
        pele.render(src,opts)
        samples.push(performance.now()-begin)
      }
      console.log(path,samples.sort((a,b)=>a-b)[15])
    }
  } catch(e) {writeFileSync(path+'.old',JSON.stringify({error:String(e)}))}
}
