#define MyAppName "PC-Locker"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "PC-Locker"
#define MyAppExeName "PC-Locker.exe"

[Setup]
AppId={{PC-LOCKER-2026}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}

DefaultDirName={autopf}\PC-Locker
DefaultGroupName={#MyAppName}

OutputDir=installer
OutputBaseFilename=PC-Locker-Setup

Compression=lzma
SolidCompression=yes

PrivilegesRequired=admin

ArchitecturesInstallIn64BitMode=x64

DisableProgramGroupPage=yes

[Files]
Source: "dist\PC-Locker\PC-Locker.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\PC-Locker\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\PC-Locker"; Filename: "{app}\PC-Locker.exe"
Name: "{autodesktop}\PC-Locker"; Filename: "{app}\PC-Locker.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Run]
Filename: "{app}\PC-Locker.exe"; Description: "Launch PC-Locker"; Flags: nowait postinstall skipifsilent