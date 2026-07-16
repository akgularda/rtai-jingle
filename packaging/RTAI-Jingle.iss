#define MyAppName "RTAI Jingle"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "RTAI"
#define MyAppExeName "RTAI Jingle.exe"
#define SourceRoot "..\dist\RTAI Jingle"

[Setup]
AppId={{F2AF7C55-9B10-41DA-A6F8-31DE4F5231B9}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\RTAI Jingle
DefaultGroupName=RTAI Jingle
DisableProgramGroupPage=yes
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=RTAI-Jingle-Setup-{#MyAppVersion}
SetupIconFile=..\assets\branding\rtai.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
CloseApplications=yes
RestartApplications=no
VersionInfoVersion={#MyAppVersion}.0
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription=RTAI Jingle installer

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "{#SourceRoot}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\RTAI Jingle"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\RTAI Jingle"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch RTAI Jingle"; Flags: nowait postinstall skipifsilent

