
#define MyAppName "Data Detective"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Mohamed Ahmed Medany"
#define MyAppExeName "DataDetective.exe"

[Setup]
AppId={{A84F3D91-7C2B-4B65-9A12-8D3E7F20C641}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Data Detective
DefaultGroupName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
SetupIconFile=assets\data_detective_icon.ico
OutputDir=release
OutputBaseFilename=DataDetective-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin

[Tasks]
Name: "desktopicon"; Description: "Create a Desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Files]
Source: "dist\DataDetective\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Data Detective"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\Data Detective"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch Data Detective"; Flags: postinstall nowait skipifsilent
