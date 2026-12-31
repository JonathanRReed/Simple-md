"""make.py [--keep-types] [NAME...]: changed copies of the apps in rivals/run/, with their own homes and notes. Starts nothing.
--keep-types: Typora and MarkEdit keep their document types with rank None, see README."""
import plistlib,subprocess,sys
from lib import *
DROP=('CFBundleDocumentTypes','CFBundleURLTypes','UTImportedTypeDeclarations','UTExportedTypeDeclarations','NSUserActivityTypes','NSServices',
  'NSUbiquitousContainers','SUFeedURL','SUPublicEDKey','SUPublicDSAKeyFile','SUScheduledCheckInterval')
def notes():
    line=lambda i:f'Paragraph {i} is about the **river**, the _old mill_ and [a page](https://example.org/{i}). Some `code {i}` and plain words follow, so that every line is a bit different.\n\n'
    head=f'# A walk along the water\n\nThe {WORD} grows near the bank.\n\n'
    def fill(start,size,extra=lambda i:''):
        out=[start]; n=len(start); i=0
        while n<size: s=line(i)+extra(i); out.append(s); n+=len(s); i+=1
        return ''.join(out)[:size].rsplit('\n\n',1)[0]+'\n'
    more=lambda i:f'## Part {i}\n\n- one\n- two\n\n```js\nconst part = {i}\n```\n\n' if i%8==0 else ''
    jsx=lambda i:f'<Card title="Card {i}" size={{{i}}}>\n\nText **inside** card {i}.\n\n</Card>\n\n' if i%5==0 else ''
    return {'small':fill(head,1450),'five':fill(head,5_000_000,more),'mdx':fill("import { Card } from './card'\n\n"+head,100_000,jsx)}
def standin(a,texts):
    C=bundle(a)+'/Contents/'; shutil.rmtree(f'{RUN}/{a}',ignore_errors=True); os.makedirs(C+'MacOS')
    p={'CFBundleIdentifier':f'{ID}-{a}','CFBundleExecutable':'standin','CFBundleName':'Standin','CFBundlePackageType':'APPL','LSUIElement':True}
    if a=='standin-nonetypes': p['CFBundleDocumentTypes']=[{'CFBundleTypeName':'Markdown','CFBundleTypeRole':'Editor','NSDocumentClass':'Note',
        'LSItemContentTypes':['net.daringfireball.markdown'],'LSHandlerRank':'None'}]
    plistlib.dump(p,open(C+'Info.plist','wb')); shutil.copy(RUN+'/standin',C+'MacOS/standin')
    subprocess.run(['codesign','-f','-s','-',bundle(a)],check=True,capture_output=True)
    for k,t in texts.items(): write(note(a,k),t)
def make(a,texts,keep):
    T=bundle(a); C=T+'/Contents/'; shutil.rmtree(f'{RUN}/{a}',ignore_errors=True); os.makedirs(f'{RUN}/{a}')
    subprocess.run(['cp','-Rc',SOURCE[a],T],check=True)
    for x in ('PlugIns','XPCServices','Resources/Metadata.appintents'): shutil.rmtree(C+x,ignore_errors=True)
    if os.path.exists(C+'embedded.provisionprofile'): os.unlink(C+'embedded.provisionprofile')
    p=plistlib.load(open(C+'Info.plist','rb')); types=p.get('CFBundleDocumentTypes')
    for k in DROP: p.pop(k,None)
    if keep and a in ('typora','markedit'): p['CFBundleDocumentTypes']=[{**t,'LSHandlerRank':'None'} for t in types]
    p['CFBundleIdentifier']=f'{ID}-{a}'
    if a=='typora': p.update(SUEnableAutomaticChecks=False,SUAutomaticallyUpdate=False)
    plistlib.dump(p,open(C+'Info.plist','wb'))
    subprocess.run(['codesign','-f','-s','-',T],check=True,capture_output=True)      # helpers and frameworks keep their maker's signature
    subprocess.run(['codesign','--verify',T],check=True)
    for k,t in texts.items(): write(note(a,k),t)
    print(a,p['CFBundleIdentifier'],p.get('CFBundleShortVersionString'),'types '+str(len(p.get('CFBundleDocumentTypes',[]))))
if __name__=='__main__':
    args=sys.argv[1:]; keep='--keep-types' in args; names=[x for x in args if x!='--keep-types'] or APPS
    os.makedirs(RUN,exist_ok=True)
    subprocess.run(['clang','-O2','-fobjc-arc','-framework','Cocoa','-framework','IOKit',HERE+'/measure.m','-o',RUN+'/measure'],check=True)
    t=notes()
    if any(a.startswith('standin-') for a in names):
        subprocess.run(['clang','-fobjc-arc','-framework','Cocoa','-framework','WebKit',HERE+'/standin.m','-o',RUN+'/standin'],check=True)
    for a in names: standin(a,t) if a.startswith('standin-') else make(a,t,keep)
