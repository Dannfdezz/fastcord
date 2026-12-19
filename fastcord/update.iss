[Setup]
AppId={{7A8F5A04-DAF4-4C70-97BD-4A4E57000001}
AppName=FastCord V4 Prueba
AppPublisher=CUELLO
AppVersion={#Version}
VersionInfoVersion={#Version}.0
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DefaultDirName={localappdata}\Programs\FastCord V4 Prueba
UsePreviousAppDir=no
DisableProgramGroupPage=yes
Uninstallable=no
CreateUninstallRegKey=no
CloseApplications=no
RestartApplications=no
Compression=lzma2/fast
SolidCompression=no
OutputDir=..\release
OutputBaseFilename=FastCord-V4-Prueba-{#Version}-windows-x64-setup
[Files]
Source: "..\portable\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{autoprograms}\FastCord V4 Prueba"; Filename: "{app}\FastCordV4.exe"; Check: not WizardSilent
[Run]
Filename: "{app}\FastCordV4.exe"; Description: "Abrir FastCord V4 Prueba"; Flags: nowait postinstall skipifsilent
