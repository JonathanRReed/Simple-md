import json,sys
a,b=(json.load(open(x)) for x in sys.argv[1:3]); d=[k for k in {**a,**b} if a.get(k)!=b.get(k)]
print('SAME' if not d else 'CHANGED'); [print(k,'\n  ',str(a.get(k))[:300],'\n  ',str(b.get(k))[:300]) for k in d[:20]]; sys.exit(bool(d))
