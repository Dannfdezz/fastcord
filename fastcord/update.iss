[Setup]
AppId={{AC628E59-34BA-4CE7-AE34-502DAAF38321}
AppName=FastCord Canary
AppPublisher=CUELLO
AppVersion={#Version}
VersionInfoVersion=3.0.0.1
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DefaultDirName={localappdata}\Programs\FastCord-Canary
DisableDirPage=yes
UsePreviousAppDir=no
DisableProgramGroupPage=yes
CloseApplications=no
RestartApplications=no
UninstallDisplayIcon={app}\FastCord-Canary.exe
Compression=lzma2/fast
SolidCompression=no
OutputDir=..\release
OutputBaseFilename=FastCord-Canary-Setup
InfoBeforeFile=..\portable\README.txt

[Files]
Source: "..\portable\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\FastCord Canary"; Filename: "{app}\FastCord-Canary.exe"
Name: "{autodesktop}\FastCord Canary"; Filename: "{app}\FastCord-Canary.exe"

[Run]
Filename: "{app}\FastCord-Canary.exe"; Description: "Abrir FastCord Canary"; Flags: nowait postinstall skipifsilent

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if FileExists(ExpandConstant('{app}\FastCord.exe')) then
    Result := 'Elige una carpeta separada de FastCord estable.';
end;
