; El instalador de Windows. Lo arma ./sk instalador windows (windows.py), que pone ARBOL, BASE, SALIDA, VERSION, NUMERO y OCUPA_KB. GPL-3.0-or-later. Parte de 7k-moderno.
; Va en la carpeta de quien lo abre, sin administrador. Las partidas y las opciones están en otra (%APPDATA%) y acá no se tocan.
Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
!include "WinVer.nsh"
!include "TextFunc.nsh"
!define NOMBRE "Seven Kingdoms: Ancient Adversaries Reborn"
!define QUITAR "Software\Microsoft\Windows\CurrentVersion\Uninstall\7k-moderno"

Name "${NOMBRE}"
OutFile "${SALIDA}"
InstallDir "$LOCALAPPDATA\Programs\7k-moderno"
InstallDirRegKey HKCU "${QUITAR}" "InstallLocation"
RequestExecutionLevel user
; sin /SOLID: con más de un giga, abrirlo primero lo copiaría entero a la carpeta temporal
SetCompressor lzma
SetCompressorDictSize 32

VIProductVersion "${NUMERO}"
VIAddVersionKey "ProductName" "${NOMBRE}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "FileDescription" "${NOMBRE}"
VIAddVersionKey "LegalCopyright" "GPL-3.0-or-later"

!define MUI_ICON "${BASE}/icono.ico"
!define MUI_UNICON "${BASE}/icono.ico"
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN "$INSTDIR\7k-moderno.exe"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "Spanish"
!insertmacro MUI_LANGUAGE "German"
!insertmacro MUI_LANGUAGE "Italian"

LangString VIEJO ${LANG_SPANISH} "Hace falta Windows 10 u 11 de 64 bits."
LangString VIEJO ${LANG_GERMAN} "Benötigt wird Windows 10 oder 11 mit 64 Bit."
LangString VIEJO ${LANG_ITALIAN} "Serve Windows 10 o 11 a 64 bit."
LangString VIEJO ${LANG_ENGLISH} "This game needs 64-bit Windows 10 or 11."
LangString ABIERTO ${LANG_SPANISH} "El juego está abierto. Cerralo y tocá Reintentar."
LangString ABIERTO ${LANG_GERMAN} "Das Spiel läuft noch. Bitte beenden und erneut versuchen."
LangString ABIERTO ${LANG_ITALIAN} "Il gioco è aperto. Chiudilo e premi Riprova."
LangString ABIERTO ${LANG_ENGLISH} "The game is running. Close it and press Retry."

Function .onInit
  ${IfNot} ${RunningX64}
  ${OrIfNot} ${AtLeastWin10}
    MessageBox MB_ICONSTOP "$(VIEJO)" /SD IDOK
    Abort
  ${EndIf}
FunctionEnd

; La de antes, o una vacía: nunca encima de otra cosa
Function .onVerifyInstDir
  IfFileExists "$INSTDIR\desinstalar.exe" bien
  IfFileExists "$INSTDIR\*.*" 0 bien
  FindFirst $0 $1 "$INSTDIR\*.*"
  otro:
    StrCmp $1 "" vacia
    StrCmp $1 "." sigue
    StrCmp $1 ".." sigue
    FindClose $0
    Abort
  sigue:
    FindNext $0 $1
    Goto otro
  vacia:
    FindClose $0
  bien:
FunctionEnd

!macro QUE_ESTE_CERRADO EXE
  !define N ${__LINE__}
  otra_vez_${N}:
  IfFileExists "${EXE}" 0 cerrado_${N}
  ClearErrors
  FileOpen $0 "${EXE}" a
  IfErrors 0 libre_${N}
    MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "$(ABIERTO)" /SD IDCANCEL IDRETRY otra_vez_${N}
    Abort
  libre_${N}:
  FileClose $0
  cerrado_${N}:
  !undef N
!macroend

Section
  !insertmacro QUE_ESTE_CERRADO "$INSTDIR\7k-moderno.exe"
  !insertmacro QUE_ESTE_CERRADO "$INSTDIR\juego\7kaa.exe"
  ; la versión anterior saca lo suyo: así no quedan archivos que ésta ya no trae
  IfFileExists "$INSTDIR\desinstalar.exe" 0 +2
    ExecWait '"$INSTDIR\desinstalar.exe" /S _?=$INSTDIR'

  SetOutPath "$INSTDIR"
  File /r "${ARBOL}/*"
  File "${BASE}/icono.ico"
  WriteUninstaller "$INSTDIR\desinstalar.exe"
  CreateShortCut "$SMPROGRAMS\Seven Kingdoms Ancient Adversaries Reborn.lnk" "$INSTDIR\7k-moderno.exe" "" "$INSTDIR\icono.ico"

  WriteRegStr HKCU "${QUITAR}" "DisplayName" "${NOMBRE}"
  WriteRegStr HKCU "${QUITAR}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${QUITAR}" "DisplayIcon" "$INSTDIR\icono.ico"
  WriteRegStr HKCU "${QUITAR}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${QUITAR}" "UninstallString" '"$INSTDIR\desinstalar.exe"'
  WriteRegStr HKCU "${QUITAR}" "QuietUninstallString" '"$INSTDIR\desinstalar.exe" /S'
  WriteRegDWORD HKCU "${QUITAR}" "EstimatedSize" ${OCUPA_KB}
  WriteRegDWORD HKCU "${QUITAR}" "NoModify" 1
  WriteRegDWORD HKCU "${QUITAR}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  !insertmacro QUE_ESTE_CERRADO "$INSTDIR\7k-moderno.exe"
  !insertmacro QUE_ESTE_CERRADO "$INSTDIR\juego\7kaa.exe"
  ClearErrors
  FileOpen $0 "$INSTDIR\archivos.txt" r
  IfErrors sin_lista
  otro_archivo:
    ClearErrors
    FileRead $0 $1
    IfErrors fin_de_la_lista
    ${un.TrimNewLines} "$1" $1
    StrCmp $1 "" otro_archivo
    Delete "$INSTDIR\$1"
    Goto otro_archivo
  fin_de_la_lista:
  FileClose $0
  sin_lista:
  !include "${BASE}/borrar.nsh"
  RMDir /r "$INSTDIR\.actualizacion"
  Delete "$INSTDIR\icono.ico"
  Delete "$INSTDIR\desinstalar.exe"
  RMDir "$INSTDIR"
  Delete "$SMPROGRAMS\Seven Kingdoms Ancient Adversaries Reborn.lnk"
  DeleteRegKey HKCU "${QUITAR}"
SectionEnd
