from vim_reference import *
def edges():
    for raw in ('a|b\r\n-|-\r\nx|y','- a\r\n- b'):
        for pos in range(len(raw)+1):
            if raw[pos:pos+1]=='\n': continue
            right=[R]*(pos-raw[:pos].count('\r'))
            for k in [T,E,B]:
                if not pos and k==B:continue
                # Navigating in the table can change the selection without editing.
                steps=[*right,k,U,check(raw)]
                if k==B:
                    a=pos-(2 if raw[:pos].endswith('\r\n') else 1)
                    steps.insert(-2,check(raw[:a]+raw[pos:]))
                rc,out=run(raw,steps)
                if rc:yield raw,pos,k,out
if __name__=='__main__':
    bad=list(edges())
    print('edge failures',bad)
    assert not bad
