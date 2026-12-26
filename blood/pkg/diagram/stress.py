from pathlib import Path
samples={
'five-thousand':'graph TD\n'+'\n'.join(f'A{k} --> A{k+1}' for k in range(4999)),
'nesting':'graph TD\n'+'subgraph Z\n'*100+'A\n'+'end\n'*100,
'depth':'graph TD\n'+'subgraph A\n'*4096+'A\n'+'end\n'*4096,
'label':'graph TD\nA['+'a'*200000+']',
'lines':'graph TD\n'+'A\n'*100000,
'cycle':'graph LR\n'+'\n'.join(f'A{k} --> A{(k+1)%500}' for k in range(500))}
for k,s in samples.items():Path('.run/stress-'+k+'.mmd').write_text(s)
