[Setup]
AppId={{7D58C2BB-84B8-49EE-BC63-644B4D39CEF7}
AppName=FastCord Aurora
AppPublisher=FastCord
AppVersion={#Version}
VersionInfoVersion=3.0.0.1
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DefaultDirName={localappdata}\Programs\FastCord-Aurora
DisableDirPage=yes
UsePreviousAppDir=no
DisableProgramGroupPage=yes
CloseApplications=no
RestartApplications=no
UninstallDisplayIcon={app}\FastCord-Aurora.exe
Compression=lzma2/fast
SolidCompression=no
OutputDir=..\release
OutputBaseFilename=FastCord-Aurora-{#Version}-windows-x64-setup
InfoBeforeFile=..\portable\README.txt

[Files]
Source: "..\portable\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\FastCord Aurora"; Filename: "{app}\FastCord-Aurora.exe"
Name: "{autodesktop}\FastCord Aurora"; Filename: "{app}\FastCord-Aurora.exe"

[Run]
Filename: "{app}\FastCord-Aurora.exe"; Description: "Abrir FastCord Aurora"; Flags: nowait postinstall skipifsilent

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if FileExists(ExpandConstant('{app}\FastCord.exe')) or FileExists(ExpandConstant('{app}\FastCord-Canary.exe')) then
    Result := 'Elige una carpeta separada de FastCord estable.';
end;
