[Setup]
AppId=SAME.Prontuarios
AppName=SAME
AppVersion=1.0.0
DefaultDirName={localappdata}\Programs\SAME
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=Instalar-SAME
UninstallDisplayIcon={app}\SAME.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Files]
Source: "..\dist\SAME\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "..\.env.example"; DestDir: "{localappdata}\SAME"; DestName: ".env"; Flags: onlyifdoesntexist uninsneveruninstall

[Icons]
Name: "{userprograms}\SAME"; Filename: "{app}\SAME.exe"
Name: "{userdesktop}\SAME"; Filename: "{app}\SAME.exe"

[Run]
Filename: "{app}\SAME.exe"; Description: "Abrir SAME"; Flags: nowait postinstall skipifsilent
