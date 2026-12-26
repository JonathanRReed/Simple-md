import plistlib,subprocess,os,shutil,json,hashlib,struct,sys
S='/Applications/SimpleMD.app'
def copy(T,id):
    subprocess.run(['cp','-Rc',S,T],check=True)
    C=T+'/Contents/'; os.rename(C+'MacOS/SimpleMD',C+'MacOS/Electron'); shutil.rmtree(C+'PlugIns')
    p=plistlib.load(open(C+'Info.plist','rb')); p['CFBundleExecutable']='Electron'; p['CFBundleIdentifier']=id
    for k in ('CFBundleDocumentTypes','CFBundleURLTypes','UTImportedTypeDeclarations','UTExportedTypeDeclarations','NSUserActivityTypes','NSServices'): p.pop(k,None)
    return C,p
def done(T,C,p):
    plistlib.dump(p,open(C+'Info.plist','wb')); subprocess.run(['codesign','-f','-s','-',T],check=True)
T='tiny/SimpleMD.app'; C,p=copy(T,'com.jonathanrreed.simplemd-tiny')
m=b"const {app}=require('electron');console.log(JSON.stringify({packaged:app.isPackaged,exe:process.execPath,electron:process.versions.electron}));app.exit(0)"
j=b'{"name":"tiny","main":"main.js"}'
I=lambda b:{'algorithm':'SHA256','hash':hashlib.sha256(b).hexdigest(),'blockSize':4194304,'blocks':[hashlib.sha256(b).hexdigest()]}
h=json.dumps({'files':{'package.json':{'size':len(j),'offset':'0','integrity':I(j)},'main.js':{'size':len(m),'offset':str(len(j)),'integrity':I(m)}}}).encode()
pad=(-len(h))%4
open(C+'Resources/app.asar','wb').write(struct.pack('<4I',4,len(h)+pad+8,len(h)+pad+4,len(h))+h+b'\0'*pad+j+m)
p['ElectronAsarIntegrity']['Resources/app.asar']['hash']=hashlib.sha256(h).hexdigest(); done(T,C,p)
