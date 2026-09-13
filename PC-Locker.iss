#define MyAppName "PC-Locker"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "PC-Locker"
#define MyAppExeName "PC-Locker.exe"
#define MyTaskName "PC-Locker"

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
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
Uninstallable=yes

[Files]
Source: "dist\PC-Locker\PC-Locker.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\PC-Locker\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "config.json"; DestDir: "{app}"; Flags: onlyifdoesntexist uninsneveruninstall

[Icons]
Name: "{group}\PC-Locker"; Filename: "{app}\PC-Locker.exe"
Name: "{autodesktop}\PC-Locker"; Filename: "{app}\PC-Locker.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Run]
Filename: "{sys}\schtasks.exe"; Parameters: "/Create /TN ""{#MyTaskName}"" /TR """"""{app}\PC-Locker.exe"""""" /SC ONLOGON /RL HIGHEST /F"; Flags: runhidden waituntilterminated
Filename: "{app}\PC-Locker.exe"; Description: "Launch PC-Locker"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/IM ""PC-Locker.exe"" /F"; Flags: runhidden waituntilterminated skipifdoesntexist; RunOnceId: "StopPC-Locker"
Filename: "{sys}\schtasks.exe"; Parameters: "/Delete /TN ""{#MyTaskName}"" /F"; Flags: runhidden waituntilterminated skipifdoesntexist; RunOnceId: "DeletePC-LockerTask"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
Type: files; Name: "{app}\PC-Locker.exe"
