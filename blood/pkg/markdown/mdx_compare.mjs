// Compare byte offsets, converting the old parser's UTF-16 offsets once per file.
import {readFileSync, readdirSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {dirname, join} from 'node:path'
const {findMdxRanges} = await import(process.env.HOME+'/.t3/projects/simple-md-blood/old-app/src/shared/mdx-ranges.ts')
const scores = {}
const digest = data => createHash('sha256').update(data).digest('hex')
const seen = new Set()
if(process.env.MDX_UNIQUE) {
    const folder = dirname(process.argv[2])
    for(const name of readdirSync(folder)) {
        if(/^dev-\d+\.mdx$/.test(name)) seen.add(digest(readFileSync(join(folder,name))))
    }
}
for (const path of process.argv.slice(2)) {
    const text = readFileSync(path,'utf8')
    if(process.env.MDX_UNIQUE && path.includes('/held-')) {
        const key = digest(text)
        if(seen.has(key)) continue
        seen.add(key)
    }
    const ref = findMdxRanges(text)
    const actual = JSON.parse(readFileSync(path+'.json','utf8'))
    const offsets = [0]
    let bytes = 0
    for (const ch of text) {
        bytes += Buffer.byteLength(ch)
        if(ch.length===2) offsets.push(-1)
        offsets.push(bytes)
    }
    const split = path.split('/').pop().split('-')[0]
    const score = scores[split] ??= {files:0, referenceErrors:0, exact:0, exactWithSyntax:0, referenceSpans:0, matching:0, generated:0}
    const key = (r,old) => [r.kind,old?offsets[r.start]:r.start,old?offsets[r.end]:r.end,r.name??''].join('|')
    const want = ref.map(r=>key(r,true))
    const got = actual.ranges.map(r=>key(r,false))
    const available = new Set(got)
    score.files++
    score.referenceErrors += Number(!!ref.error)
    score.referenceSpans += want.length
    score.generated += got.length
    score.matching += want.filter(r=>available.has(r)).length
    if(JSON.stringify(want)===JSON.stringify(got) && !!ref.error===!!actual.problem) {
        score.exact++
        const marks = (list,old)=>JSON.stringify(list.map(r=>r.syntax.map(x=>key(x,old))))
        if(marks(ref,true)===marks(actual.ranges,false)) score.exactWithSyntax++
    } else if(split==='dev' && process.env.DETAIL) {
        console.log(path,want.filter(r=>!available.has(r)).slice(0,3),got.filter(r=>!want.includes(r)).slice(0,3))
    }
}
console.log(scores)
