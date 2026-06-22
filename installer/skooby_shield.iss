; ============================================================
; Skooby Shield - Script Inno Setup
; Genere un vrai installateur Windows (Setup.exe) :
;   - installation dans Program Files
;   - raccourci dans le menu Demarrer (+ option Bureau)
;   - icone d'application
;   - desinstallation propre via "Applications installees"
;   - conserve les parametres utilisateur lors d'une mise a jour
;
; Compilation : ouvrez ce fichier avec Inno Setup Compiler (ISCC.exe),
; ou laissez build.bat le faire automatiquement pour vous.
; Telechargement Inno Setup (gratuit) : https://jrsoftware.org/isdl.php
; ============================================================

#define MyAppName "Skooby Shield"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Skooby"
#define MyAppExeName "SkoobyShield.exe"
#define MyAppIcon "..\app\resources\icon.ico"

[Setup]
AppId={{8F2C9A4E-5B3D-4E6C-9A1F-6D2B7C4E1A90}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=..\dist_installer
OutputBaseFilename=SkoobyShield_Setup_{#MyAppVersion}
SetupIconFile={#MyAppIcon}
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
UninstallDisplayIcon={app}\{#MyAppExeName}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Creer un raccourci sur le Bureau"; GroupDescription: "Raccourcis supplementaires:"
Name: "startupicon"; Description: "Lancer Skooby Shield au demarrage de Windows"; GroupDescription: "Options:"; Flags: unchecked

[Files]
; Le dossier "dist\SkoobyShield" est produit par PyInstaller (build.bat l'appelle avant ce script)
Source: "..\dist\SkoobyShield\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Desinstaller {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "SkoobyShield"; ValueData: """{app}\{#MyAppExeName}"" --background"; Flags: uninsdeletevalue; Tasks: startupicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Lancer {#MyAppName} maintenant"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Supprime les fichiers generes (cache, logs) mais conserve volontairement
; %APPDATA%\SkoobyShield (parametres, historique, quarantaine) afin de
; permettre une reinstallation propre sans perte de configuration.
Type: filesandordirs; Name: "{app}\__pycache__"

[Code]
function InitializeSetup(): Boolean;
begin
  Result := True;
end;
