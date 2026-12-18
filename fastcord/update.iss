[Setup]
AppId={{CCDE8409-2C59-4678-9419-0B0B4218C786}
AppName=FastCord
AppPublisher=CUELLO
AppVersion={#Version}
VersionInfoVersion={#Version}.0
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DefaultDirName={localappdata}\Programs\FastCord
UsePreviousAppDir=no
DisableProgramGroupPage=yes
Uninstallable=no
CreateUninstallRegKey=no
CloseApplications=no
RestartApplications=no
Compression=lzma2/fast
SolidCompression=no
OutputDir=..\release
OutputBaseFilename=FastCord-{#Version}-windows-x64-setup
[Files]
Source: "..\portable\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{autoprograms}\FastCord"; Filename: "{app}\FastCord.exe"; Check: not WizardSilent
[Run]
Filename: "{app}\FastCord.exe"; Description: "Abrir FastCord"; Flags: nowait postinstall skipifsilent
