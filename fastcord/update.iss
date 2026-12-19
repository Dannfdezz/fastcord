[Setup]
AppId={{AC628E59-34BA-4CE7-AE34-502DAAF38321}
AppName=FastCord V3 Lab
AppPublisher=CUELLO
AppVersion={#Version}
VersionInfoVersion=3.0.0.1
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DefaultDirName={localappdata}\Programs\FastCord-V3-Lab
DisableDirPage=yes
UsePreviousAppDir=no
DisableProgramGroupPage=yes
CloseApplications=no
RestartApplications=no
UninstallDisplayIcon={app}\FastCord-V3.exe
Compression=lzma2/fast
SolidCompression=no
OutputDir=..\release
OutputBaseFilename=FastCord-V3-Lab-Setup
InfoBeforeFile=..\portable\README.txt

[Files]
Source: "..\portable\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\FastCord V3 Lab"; Filename: "{app}\FastCord-V3.exe"
Name: "{autodesktop}\FastCord V3 Lab"; Filename: "{app}\FastCord-V3.exe"

[Run]
Filename: "{app}\FastCord-V3.exe"; Description: "Abrir FastCord V3 Lab"; Flags: nowait postinstall skipifsilent

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if FileExists(ExpandConstant('{app}\FastCord.exe')) then
    Result := 'Elige una carpeta separada de FastCord estable.';
end;
