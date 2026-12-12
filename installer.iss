[Setup]
AppId=NukeFiles
AppName=NUKE FILES
AppVersion=0.1.0
DefaultDirName={localappdata}\Programs\NukeFiles
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
OutputDir=release
OutputBaseFilename=NukeFiles-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\NukeFiles.exe
[Files]
Source: "dist\NukeFiles\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
[Registry]
Root: HKCU; Subkey: "Software\Classes\AllFilesystemObjects\shell\NukeFiles"; ValueType: string; ValueData: "Nuke Files"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\AllFilesystemObjects\shell\NukeFiles"; ValueName: "MultiSelectModel"; ValueType: string; ValueData: "Single"
Root: HKCU; Subkey: "Software\Classes\AllFilesystemObjects\shell\NukeFiles"; ValueName: "Icon"; ValueType: string; ValueData: "{app}\NukeFiles.exe"
Root: HKCU; Subkey: "Software\Classes\AllFilesystemObjects\shell\NukeFiles\command"; ValueType: string; ValueData: """{app}\NukeFiles.exe"" ""%1"""
