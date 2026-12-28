from vim_reference import *
def cases():
    tab='|a|b|\r\n|-|-|\n'
    yield 'code_pipe',tab+'|`x\\|y`|keep|',['menu 135'],'|b|\r\n|-|\n|keep|'
    # An even run ends before the separator. An odd run escapes the pipe.
    # Keep these mixed endings as well as the uniform cases in daily_tables.
    yield 'two_slashes',tab+'|dir\\\\|keep|',[E,'type X'],tab+'|Xdir\\\\|keep|'
    yield 'delete_full_escaped_cell',tab+'|dir\\\\|keep|',['menu 135'],'|b|\r\n|-|\n|keep|'
    yield 'delete_odd_escape',tab+'|dir\\\\\\|keep|',['menu 135'],'|b|\r\n|-|\n|  |'
    yield 'escaped',tab+'|a\\|b|keep|',['menu 135'],'|b|\r\n|-|\n|keep|'
    yield 'align_ragged',tab+'orphan',['menu 141'],tab.replace('|-|-|','|:---:|-|')+'orphan'
    yield 'align_extra',tab+'|x|y|z|',['menu 141'],tab.replace('|-|-|','|:---:|-|')+'|x|y|z|'
    yield 'last_col',tab+'|x|y|',[T,E,E,'type Q'],tab+'|x|y|\n|  | Q |'
    yield 'format_code',tab+'|`x|y`|z|',['menu 69'],'| a     | b   |\r\n| ----- | --- |\n| `x|y` | z   |'
    for block in ['$$\nx = y\n$$','---\ntitle: Keep\n---','<div>\nHTML\n</div>','|H|\n|-|\n|x|','[ref]: url']:
        yield 'protected '+block,block+'\n\ntext',['menu 13','menu 62'],block+'\n\n**text**'
        yield 'nested '+block,block+'\n\n**hello** world',['menu 13','menu 62'],block+'\n\n**hello** **world**'
    yield 'arrow','ab ab',[R,S,'menu 164','type X','key 63234 0','type Y'],'aYX aYX'
    yield 'backspace','ab ab',[R,S,'menu 164','type X',B],'a a'
    yield 'cut','cat\ndog',[S,'menu 165','menu 57','menu 13','menu 162'],'c\nd'
    yield 'plain','x x',[S,'menu 164','private-paste *','menu 162'],'* *'
    yield 'fold_right','# A\nhidden\n# B',['menu 95',R,'folded 0','type X'],'# A\nXhidden\n# B'
    yield 'delimiter_delete',tab+'|x|y|',[*[R]*6,'menu 134'],tab+'|x|y|'
    yield 'linecode','abc\n\n```\nraw\n```',['menu 13','menu 62'],'**abc**\n\n```\nraw\n```'
    yield 'quoted','> abc\n> ```\n> raw\n> ```',['menu 13','menu 62'],'> **abc**\n> ```\n> raw\n> ```'
    yield 'codeonly','```\nraw\n```',[*[R]*4,*[S]*3,'menu 62'],'```\nraw\n```'
    yield 'link','[hi](url)\nokay',['menu 13','menu 62'],'**[hi](url)**\n**okay**'
    yield 'vim_count','abc',['menu 167','type 2rx'],'xxc'
    yield 'vim_top','top\r\n😀',['menu 167','type dk'],'top\r\n😀'
    yield 'vim_eol','abc\r\n😀',['menu 167','type dw'],'\r\n😀'
    yield 'vim_undo','one two',['menu 167',*keys('ciwA<Esc>u')],'one two'
    yield 'vim_bad','abc',['menu 167','type Z'],'abc'
    yield 'vim_dot','one\ntwo\nthree',['menu 167',*keys('ccX<Esc>j.')],'X\nX\nthree'
    yield 'vim_bottom','first\r\nsecond\r\n',['menu 167','type Gdd'],'first\r\n'
def fuzz():
    rng=random.Random(42400)
    for i in range(48):
        word=rng.choice(['😀','é','אב','猫','👩‍🚀','تفاح'])
        pad=rng.choice(['\r\n','\n','\r'])
        head='up'+pad
        tail=rng.choice(['\r\n','\n'])+'tail'
        raw=head+word+tail
        tag=rng.choice([62,63,144,145,64,65,153,154,155,156])
        steps=['menu '+str(rng.choice([51,59])),R,R,R,*[S]*({'אב':2,'تفاح':4}.get(word,1))]
        cmd='menu '+str(tag)
        mark={62:'**',63:'*',144:'~~',145:'`'}.get(tag)
        expect=mark+word+mark if mark else {64:'['+word+'](url)',65:'# '+word,153:'- '+word,154:'1. '+word,155:'- [ ] '+word,156:'> '+word}[tag]
        rc,out=run(raw,[*steps,cmd,check(head+expect+tail),cmd,check(raw),U,U,check(raw),cmd,check(head+expect+tail),U,check(raw),'type Z',check(head+'Z'+tail)])
        if rc:yield (i,raw,steps,cmd,out)
if __name__=='__main__':
    bad=[]
    for name,raw,steps,want in cases():
        got=capture(raw,steps)
        if got!=want:
            bad.append(name)
            print(name,repr(got),'expected',repr(want),flush=True)
    raw='Hello {name}\n\nend'
    out=capture(raw,['menu 13','menu 62'],'mdx')
    if out!='**Hello** {name}\n\n**end**':bad.append('mdx');print('mdx',repr(out))
    for row in fuzz():
        print(row,flush=True)
        bad.append(row[0])
    print('failures',bad)
    assert not bad
