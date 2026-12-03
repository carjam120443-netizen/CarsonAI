#define AppName "CarsonAI"
#define AppVersion "0.1.0"
#define AppPublisher "CarsonAI"
#define AppURL "https://github.com/carjam120443-netizen/CarsonAI"
[Setup]
AppId={{A9A47E6C-7F63-4E73-A50B-CA2D9C0D8D11}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
DefaultDirName={localappdata}\Programs\CarsonAI
DefaultGroupName=CarsonAI
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=CarsonAI-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
ChangesAssociations=no
[Files]
Source: "..\index.html"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\app.js"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\styles.css"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\backend\server.py"; DestDir: "{app}\backend"; Flags: ignoreversion
Source: "Launch-CarsonAI.ps1"; DestDir: "{app}\installer"; Flags: ignoreversion
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked
[Icons]
Name: "{autoprograms}\CarsonAI"; Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\installer\Launch-CarsonAI.ps1"""; WorkingDir: "{app}"
Name: "{autodesktop}\CarsonAI"; Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\installer\Launch-CarsonAI.ps1"""; WorkingDir: "{app}"; Tasks: desktopicon
[Run]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\installer\Launch-CarsonAI.ps1"""; Description: "Launch CarsonAI"; Flags: postinstall nowait skipifsilent
