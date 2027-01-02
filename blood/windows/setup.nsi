Unicode true
RequestExecutionLevel user
SetCompressor /SOLID lzma
!include LogicLib.nsh
!include FileFunc.nsh
!include x64.nsh
!define APP "SimpleMD"
; SimpleMD 0.5 has SimpleMD.lnk in the same Start menu folder. Folders and keys keep the working name.
!define MENU "SimpleMD 0.6"
!define INNER "SimpleMD Blood"
!define ID "com.jonathanrreed.simplemd-blood"
!define CHOICE "Software\Classes\Applications\SimpleMD Blood.exe"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${ID}"
Name "${APP}"
OutFile "../build/SimpleMD-Windows-x64-Setup.exe"
Icon "../build/simplemd.exe.obj/simplemd.ico"
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles
AutoCloseWindow true

!macro init
  SetShellVarContext current
  StrCpy $INSTDIR "$LOCALAPPDATA\Programs\SimpleMD Blood"
  ${IfNot} ${RunningX64}
    Abort "SimpleMD needs 64-bit Windows."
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
        Abort "Windows could not confirm that SimpleMD closed."
      ${EndIf}
    ${Else}
      System::Call 'kernel32::WaitForSingleObject(p r2,i 60000)i.r3'
      System::Call 'kernel32::CloseHandle(p r2)'
      ${If} $3 != 0
        Abort "SimpleMD is still running."
      ${EndIf}
    ${EndIf}
  ${EndIf}
FunctionEnd
Function un.onInit
  !insertmacro init
FunctionEnd

; Replace each name in one same-volume operation. Never delete a launch
; path to make room. WRITE_THROUGH | REPLACE_EXISTING, no cross-volume copy.
!macro publish staged target failed
  System::Call 'kernel32::MoveFileExW(w "$INSTDIR\${staged}", w "$INSTDIR\${target}", i 9)i.r2'
  StrCmp $2 0 ${failed}
!macroend

!macro backup current saved
  System::Call 'kernel32::CopyFileW(w "$INSTDIR\${current}", w "$INSTDIR\${saved}", i 1)i.r2'
  StrCmp $2 0 fail
!macroend

!macro discardStaging
  Delete "$INSTDIR\notice.new"
  Delete "$INSTDIR\notice.old"
  Delete "$INSTDIR\reader.new"
  Delete "$INSTDIR\bin\reader.new"
  Delete "$INSTDIR\path.new.exe"
  Delete "$INSTDIR\uninstall.new.exe"
  Delete "$INSTDIR\reader.old"
  Delete "$INSTDIR\bin\reader.old"
  Delete "$INSTDIR\path.old"
  Delete "$INSTDIR\uninstall.old"
!macroend

; The marker is written only after every backup is complete. A missing
; backup with the marker present means recovery already consumed it.
!macro restore saved target
  ${If} ${FileExists} "$INSTDIR\${saved}"
    !insertmacro publish "${saved}" "${target}" restoreFailed
  ${EndIf}
!macroend

Function recover
  ReadRegStr $6 HKCU "${KEY}" "PreviousVersion"
  ${If} $6 != ""
    !insertmacro restore reader.old "SimpleMD Blood.exe"
    ; recovery reader
    !insertmacro restore bin\reader.old bin\simplemd-blood.exe
    ; recovery command
    !insertmacro restore path.old user-path.exe
    ; recovery helper
    !insertmacro restore uninstall.old Uninstall.exe
    ; recovery uninstaller
    !insertmacro restore notice.old THIRD-PARTY.txt
    ClearErrors
    WriteRegStr HKCU "${KEY}" "DisplayVersion" "$6"
    IfErrors restoreFailed
    DeleteRegValue HKCU "${KEY}" "PreviousVersion"
    IfErrors restoreFailed
  ${EndIf}
  Return
restoreFailed:
  Abort "Close SimpleMD and run setup again to finish restoring the previous version."
FunctionEnd

Section
  ReadRegStr $5 HKCU "${KEY}" "InstallLocation"
  ${If} $5 != "$INSTDIR"
    IfFileExists "$INSTDIR\*.*" 0 +2
      Abort "The SimpleMD folder is in use."
    IfFileExists "$SMPROGRAMS\${MENU}.lnk" 0 +2
      Abort "A shortcut with this name already exists."
  ${Else}
    Call recover
    ; Repair an interruption in the earlier installer, which used
    ; Rename "$INSTDIR\SimpleMD Blood.exe" "$INSTDIR\reader.old"
    ; and could leave both public paths missing before the first: label.
    ${IfNot} ${FileExists} "$INSTDIR\SimpleMD Blood.exe"
      !insertmacro publish reader.old "SimpleMD Blood.exe" repairFailed
    ${EndIf}
    ${IfNot} ${FileExists} "$INSTDIR\bin\simplemd-blood.exe"
      CreateDirectory "$INSTDIR\bin"
      System::Call 'kernel32::CreateHardLinkW(w "$INSTDIR\bin\simplemd-blood.exe", w "$INSTDIR\SimpleMD Blood.exe", p 0)i.r2'
      StrCmp $2 0 repairFailed
    ${EndIf}
  ${EndIf}
  SetOutPath "$INSTDIR"
  !insertmacro discardStaging
  SetOverwrite try
  ClearErrors
  CreateDirectory "$INSTDIR\bin"
  File /oname=reader.new "../build/simplemd.exe"
  IfErrors fail
  ; checkpoint staged-reader
  System::Call 'kernel32::CreateHardLinkW(w "$INSTDIR\bin\reader.new", w "$INSTDIR\reader.new", p 0)i.r2'
  StrCmp $2 0 fail
  ; checkpoint staged-command
  File /oname=path.new.exe "../build/user-path.exe"
  IfErrors fail
  ; checkpoint staged-helper
  WriteUninstaller "$INSTDIR\uninstall.new.exe"
  IfErrors fail
  ; checkpoint staged-uninstaller
  File /oname=notice.new "../THIRD-PARTY.txt"
  IfErrors fail
  ; checkpoint staged-notice
  StrCmp $5 "$INSTDIR" 0 first
  ReadRegStr $6 HKCU "${KEY}" "DisplayVersion"
  StrCmp $6 "" fail
  !insertmacro backup "SimpleMD Blood.exe" reader.old
  ; checkpoint saved-reader
  System::Call 'kernel32::CreateHardLinkW(w "$INSTDIR\bin\reader.old", w "$INSTDIR\reader.old", p 0)i.r2'
  StrCmp $2 0 fail
  ; checkpoint saved-command
  !insertmacro backup user-path.exe path.old
  ; checkpoint saved-helper
  !insertmacro backup Uninstall.exe uninstall.old
  ; checkpoint saved-uninstaller
  ${If} ${FileExists} "$INSTDIR\THIRD-PARTY.txt"
    !insertmacro backup THIRD-PARTY.txt notice.old
  ${EndIf}
  ClearErrors
  WriteRegStr HKCU "${KEY}" "PreviousVersion" "$6"
  IfErrors fail
  ; checkpoint pending
first:
  !insertmacro publish reader.new "SimpleMD Blood.exe" rollback
  ; checkpoint reader
  !insertmacro publish bin\reader.new bin\simplemd-blood.exe rollback
  ; checkpoint command
  !insertmacro publish path.new.exe user-path.exe rollback
  ; checkpoint helper
  !insertmacro publish uninstall.new.exe Uninstall.exe rollback
  ; checkpoint uninstaller
  !insertmacro publish notice.new THIRD-PARTY.txt rollback
  ; checkpoint notice
  ClearErrors
  ExecWait '"$INSTDIR\user-path.exe" add "$INSTDIR\bin"' $1
  IfErrors rollback
  StrCmp $1 0 +2
    Goto rollback
  ; checkpoint path
  ; The shortcut target never changes. Do not remove or rewrite it on upgrade.
  ${IfNot} ${FileExists} "$SMPROGRAMS\${MENU}.lnk"
    CreateShortcut "$SMPROGRAMS\${MENU}.lnk" "$INSTDIR\SimpleMD Blood.exe" "--new-window"
    IfErrors rollback
  ${EndIf}
  ${If} $5 != "$INSTDIR"
    WriteRegStr HKCU "${KEY}" "DisplayName" "${APP}"
    WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\SimpleMD Blood.exe"
    WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
    IfErrors rollback
  ${EndIf}
  ClearErrors
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "${VERSION}"
  IfErrors rollback
  ; checkpoint version
  ${If} $5 == "$INSTDIR"
    DeleteRegValue HKCU "${KEY}" "PreviousVersion"
    IfErrors rollback
  ${EndIf}
  ; checkpoint committed
  Goto success
rollback:
  ${If} $5 == "$INSTDIR"
    Call recover
  ${Else}
    ExecWait '"$INSTDIR\user-path.exe" remove "$INSTDIR\bin"'
    Delete "$INSTDIR\bin\simplemd-blood.exe"
    Delete "$INSTDIR\SimpleMD Blood.exe"
    Delete "$INSTDIR\Uninstall.exe"
    Delete "$INSTDIR\user-path.exe"
    Delete "$INSTDIR\THIRD-PARTY.txt"
    Delete "$SMPROGRAMS\${MENU}.lnk"
    DeleteRegKey HKCU "${KEY}"
  ${EndIf}
fail:
  !insertmacro discardStaging
  ${If} $5 != "$INSTDIR"
    RMDir "$INSTDIR\bin"
    SetOutPath "$TEMP"
    RMDir "$INSTDIR"
  ${EndIf}
repairFailed:
  Abort "Close SimpleMD and try installing again."
success:
  !insertmacro discardStaging
  ; checkpoint cleaned
  ; Offer a reader without adding a competing ProgID to each extension.
  WriteRegStr HKCU "${CHOICE}" "FriendlyAppName" "${MENU}"
  WriteRegStr HKCU "${CHOICE}\shell\open\command" "" '"$INSTDIR\SimpleMD Blood.exe" --new-window -- "%1"'
  !macro addType suffix
    WriteRegStr HKCU "${CHOICE}\SupportedTypes" ".${suffix}" ""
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
  !insertmacro discardStaging
  ClearErrors
  Delete "$INSTDIR\SimpleMD Blood.exe"
  IfErrors 0 +2
    Abort "Close SimpleMD before removing it."
  ExecWait '"$INSTDIR\user-path.exe" remove "$INSTDIR\bin"' $1
  IfErrors 0 +2
    Abort "The Path helper could not start."
  StrCmp $1 0 +2
    Abort "Windows could not update your Path. Try removing SimpleMD again."
  Delete "$INSTDIR\user-path.exe"
  Delete "$INSTDIR\THIRD-PARTY.txt"
  Delete "$INSTDIR\bin\simplemd-blood.exe"
  RMDir "$INSTDIR\bin"
  Delete "$SMPROGRAMS\${MENU}.lnk"
  DeleteRegKey HKCU "${KEY}"
  DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "${INNER}"
  DeleteRegKey HKCU "${CHOICE}"
  DeleteRegValue HKCU "Software\RegisteredApplications" "${INNER}"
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
