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

SetupIconFile=assets\logo.ico

Compression=lzma
SolidCompression=yes

PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64

DisableProgramGroupPage=yes

[Files]
Source: "dist\PC-Locker\PC-Locker.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\PC-Locker\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "dist\PC-LockerService.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\PC-LockerForceLock.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\PC-Locker"; Filename: "{app}\PC-Locker.exe"
Name: "{autodesktop}\PC-Locker"; Filename: "{app}\PC-Locker.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Run]
Filename: "{app}\PC-Locker.exe"; Description: "Launch PC-Locker"; Flags: nowait postinstall skipifsilent

[Code]
var
  StartupTaskCreated: Boolean;
  TaskScriptPath: String;

function GetTaskScriptPath(FileName: String): String;
begin
  Result := ExpandConstant('{tmp}') + '\' + FileName;
end;

procedure CreateStartupTask;
var
  ResultCode: Integer;
  TaskScriptContent: String;
begin
  TaskScriptPath := GetTaskScriptPath('pc-locker-task.ps1');

  TaskScriptContent :=
    'Register-ScheduledTask -TaskName ''{#MyTaskName}'' -Action (New-ScheduledTaskAction -Execute ''' +
    ExpandConstant('{app}') +
    '\{#MyAppExeName}'' -WorkingDirectory ''' +
    ExpandConstant('{app}') +
    ''') -Trigger (New-ScheduledTaskTrigger -AtLogOn) -Principal (New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Highest) -Settings (New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable) -Force';

  SaveStringToFile(
    TaskScriptPath,
    TaskScriptContent,
    True
  );

  if Exec(
    'powershell.exe',
    '-NoProfile -ExecutionPolicy Bypass -File "' + TaskScriptPath + '"',
    '',
    SW_HIDE,
    ewWaitUntilTerminated,
    ResultCode
  ) then
  begin
    StartupTaskCreated := (ResultCode = 0);
  end;
end;

procedure DeleteStartupTask;
var
  ResultCode: Integer;
begin
  TaskScriptPath := GetTaskScriptPath('pc-locker-task-delete.ps1');

  SaveStringToFile(
    TaskScriptPath,
    'Unregister-ScheduledTask -TaskName ''{#MyTaskName}'' -Confirm:$false -ErrorAction SilentlyContinue',
    True
  );

  Exec(
    'powershell.exe',
    '-NoProfile -ExecutionPolicy Bypass -File "' + TaskScriptPath + '"',
    '',
    SW_HIDE,
    ewWaitUntilTerminated,
    ResultCode
  );
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
begin
  Result := '';
  NeedsRestart := False;

  Exec(
    'taskkill.exe',
    '/F /IM PC-Locker.exe',
    '',
    SW_HIDE,
    ewWaitUntilTerminated,
    ResultCode
  );

  Exec(
    'sc.exe',
    'stop PC-LockerSvc',
    '',
    SW_HIDE,
    ewWaitUntilTerminated,
    ResultCode
  );
end;

procedure RegisterService;
var
  ResultCode: Integer;
  ServiceBinary: String;
begin
  ServiceBinary := ExpandConstant('{app}') + '\PC-LockerService.exe';

  Exec(
    'sc.exe',
    'delete PC-LockerSvc',
    '',
    SW_HIDE,
    ewWaitUntilTerminated,
    ResultCode
  );

  if Exec(
    'sc.exe',
    'create PC-LockerSvc binPath= "' + ServiceBinary +
      '" start= auto DisplayName= "PC-Locker Guard"',
    '',
    SW_HIDE,
    ewWaitUntilTerminated,
    ResultCode
  ) then
  begin
    Exec(
      'sc.exe',
      'description PC-LockerSvc "Enforces the PC-Locker schedule; locks the workstation even if the app process is killed."',
      '',
      SW_HIDE,
      ewWaitUntilTerminated,
      ResultCode
    );
  end;
end;

procedure DeleteService;
var
  ResultCode: Integer;
begin
  Exec(
    'sc.exe',
    'stop PC-LockerSvc',
    '',
    SW_HIDE,
    ewWaitUntilTerminated,
    ResultCode
  );

  Exec(
    'sc.exe',
    'delete PC-LockerSvc',
    '',
    SW_HIDE,
    ewWaitUntilTerminated,
    ResultCode
  );
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  TargetFile: String;
begin
  if CurStep = ssPostInstall then
  begin
    TargetFile := ExpandConstant('{app}') + '\service_target.txt';
    SaveStringToFile(
      TargetFile,
      ExpandConstant('{%USERPROFILE}'),
      False
    );

    RegisterService;
    CreateStartupTask;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  ResultCode: Integer;
begin
  if CurUninstallStep = usUninstall then
  begin
    Exec(
      'taskkill.exe',
      '/F /IM PC-Locker.exe',
      '',
      SW_HIDE,
      ewWaitUntilTerminated,
      ResultCode
    );

    DeleteStartupTask;
    DeleteService;
  end;
end;
