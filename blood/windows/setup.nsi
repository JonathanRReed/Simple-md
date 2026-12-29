Unicode true
RequestExecutionLevel user
SetCompressor /SOLID lzma
!include LogicLib.nsh
!include FileFunc.nsh
!include x64.nsh
!define APP "SimpleMD Blood"
!define ID "com.jonathanrreed.simplemd-blood"
!define TYPE "SimpleMDBlood.Markdown"
!define CAPS "Software\SimpleMD Blood\Capabilities"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${ID}"
Name "${APP}"
OutFile "../build/SimpleMD-Blood-Windows-x64-Setup.exe"
Icon "../build/simplemd.exe.obj/simplemd.ico"
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles
AutoCloseWindow true

!macro init
  SetShellVarContext current
  StrCpy $INSTDIR "$LOCALAPPDATA\Programs\SimpleMD Blood"
  ${IfNot} ${RunningX64}
    Abort "SimpleMD Blood needs 64-bit Windows."
  ${EndIf}
  SetRegView 64
!macroend
Function .onInit
  !insertmacro init
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} "$0" "/WAITPID=" $1
  ${IfNot} ${Errors}
    System::Call 'kernel32::OpenProcess(i 0x100000,i 0,i r1)p.r2 ?e'
    Pop $4
    ${If} $2 == 0
      ; The reader may have exited between starting us and OpenProcess.
      ${If} $4 != 87
        Abort "Windows could not confirm that SimpleMD Blood closed."
      ${EndIf}
    ${Else}
      System::Call 'kernel32::WaitForSingleObject(p r2,i 60000)i.r3'
      System::Call 'kernel32::CloseHandle(p r2)'
      ${If} $3 != 0
        Abort "SimpleMD Blood is still running."
      ${EndIf}
    ${EndIf}
  ${EndIf}
FunctionEnd
Function un.onInit
  !insertmacro init
FunctionEnd

Section
  ReadRegStr $0 HKCU "${KEY}" "InstallLocation"
  ${If} $0 != "$INSTDIR"
    IfFileExists "$INSTDIR\*.*" 0 +2
      Abort "The SimpleMD Blood folder is in use."
    IfFileExists "$SMPROGRAMS\SimpleMD Blood.lnk" 0 +2
      Abort "A shortcut with this name already exists."
  ${EndIf}
  StrCpy $5 $0
  SetOutPath "$INSTDIR"
  SetOverwrite try
  ClearErrors
  File /oname=reader.new "../build/simplemd.exe"
  File /oname=user-path.exe "../build/user-path.exe"
  IfErrors fail
  CreateDirectory "$INSTDIR\bin"
  Delete "$INSTDIR\bin\simplemd-blood.exe"
  IfFileExists "$INSTDIR\SimpleMD Blood.exe" 0 first
  ClearErrors
  Rename "$INSTDIR\SimpleMD Blood.exe" "$INSTDIR\reader.old"
  IfErrors fail
first:
  ClearErrors
  Rename "$INSTDIR\reader.new" "$INSTDIR\SimpleMD Blood.exe"
  IfErrors rollback
  System::Call 'kernel32::CreateHardLinkW(w "$INSTDIR\bin\simplemd-blood.exe", w "$INSTDIR\SimpleMD Blood.exe", p 0)i.r1'
  StrCmp $1 0 rollback
  ClearErrors
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\SimpleMD Blood.lnk" "$INSTDIR\SimpleMD Blood.exe" "--new-window"
  WriteRegStr HKCU "${KEY}" "DisplayName" "${APP}"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\SimpleMD Blood.exe"
  WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  IfErrors rollback
  ExecWait '"$INSTDIR\user-path.exe" add "$INSTDIR\bin"' $1
  IfErrors rollback
  StrCmp $1 0 success
rollback:
  Delete "$INSTDIR\bin\simplemd-blood.exe"
  Delete "$INSTDIR\SimpleMD Blood.exe"
  Rename "$INSTDIR\reader.old" "$INSTDIR\SimpleMD Blood.exe"
fail:
  Delete "$INSTDIR\reader.new"
  ${If} $5 != "$INSTDIR"
    Delete "$INSTDIR\Uninstall.exe"
    Delete "$INSTDIR\user-path.exe"
    Delete "$SMPROGRAMS\SimpleMD Blood.lnk"
    DeleteRegKey HKCU "${KEY}"
    RMDir "$INSTDIR\bin"
    SetOutPath "$TEMP"
    RMDir "$INSTDIR"
  ${EndIf}
  IfFileExists "$INSTDIR\SimpleMD Blood.exe" 0 +2
    System::Call 'kernel32::CreateHardLinkW(w "$INSTDIR\bin\simplemd-blood.exe", w "$INSTDIR\SimpleMD Blood.exe", p 0)i.r1'
  Abort "Close SimpleMD Blood and try installing again."
success:
  Delete "$INSTDIR\reader.old"
  ; Offer Open with. Never write the extension's default value or UserChoice.
  WriteRegStr HKCU "Software\Classes\${TYPE}" "" "Markdown document"
  WriteRegStr HKCU "Software\Classes\${TYPE}\shell\open\command" "" '"$INSTDIR\SimpleMD Blood.exe" --new-window -- "%1"'
  WriteRegStr HKCU "${CAPS}" "ApplicationName" "${APP}"
  WriteRegStr HKCU "${CAPS}" "ApplicationDescription" "Read Markdown and MDX files"
  WriteRegStr HKCU "Software\RegisteredApplications" "${APP}" "${CAPS}"
  !macro addType suffix
    WriteRegStr HKCU "${CAPS}\FileAssociations" ".${suffix}" "${TYPE}"
    WriteRegStr HKCU "Software\Classes\.${suffix}\OpenWithProgids" "${TYPE}" ""
  !macroend
  !insertmacro addType md
  !insertmacro addType markdown
  !insertmacro addType mdown
  !insertmacro addType mkd
  !insertmacro addType mdx
  System::Call 'shell32::SHChangeNotify(i 0x08000000,i 0,p 0,p 0)'
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} "$0" "/REOPEN" $1
  ${IfNot} ${Errors}
    Exec '"$INSTDIR\SimpleMD Blood.exe" --new-window'
  ${EndIf}
SectionEnd

Section "Uninstall"
  ClearErrors
  Delete "$INSTDIR\SimpleMD Blood.exe"
  IfErrors 0 +2
    Abort "Close SimpleMD Blood before removing it."
  ExecWait '"$INSTDIR\user-path.exe" remove "$INSTDIR\bin"' $1
  IfErrors 0 +2
    Abort "The Path helper could not start."
  StrCmp $1 0 +2
    Abort "Windows could not update your Path. Try removing SimpleMD Blood again."
  Delete "$INSTDIR\user-path.exe"
  Delete "$INSTDIR\bin\simplemd-blood.exe"
  RMDir "$INSTDIR\bin"
  Delete "$SMPROGRAMS\SimpleMD Blood.lnk"
  DeleteRegKey HKCU "${KEY}"
  DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "${APP}"
  DeleteRegValue HKCU "Software\RegisteredApplications" "${APP}"
  DeleteRegKey HKCU "Software\SimpleMD Blood\Capabilities"
  DeleteRegKey /ifempty HKCU "Software\SimpleMD Blood"
  DeleteRegKey HKCU "Software\Classes\SimpleMDBlood.Markdown"
  !macro removeType suffix
    DeleteRegValue HKCU "Software\Classes\.${suffix}\OpenWithProgids" "SimpleMDBlood.Markdown"
    DeleteRegKey /ifempty HKCU "Software\Classes\.${suffix}\OpenWithProgids"
    DeleteRegKey /ifempty HKCU "Software\Classes\.${suffix}"
  !macroend
  !insertmacro removeType md
  !insertmacro removeType markdown
  !insertmacro removeType mdown
  !insertmacro removeType mkd
  !insertmacro removeType mdx
  System::Call 'shell32::SHChangeNotify(i 0x08000000,i 0,p 0,p 0)'
  Delete "$INSTDIR\pending-update.exe"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  MessageBox MB_OK "Your documents stayed in place. Settings and recovery drafts are in .config\simplemd-blood under your home folder unless you set XDG_CONFIG_HOME." /SD IDOK
SectionEnd
