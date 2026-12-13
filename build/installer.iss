#define AppName "EngInventory"
#define AppVersion "1.0.0"
[Setup]
AppId={{D1216569-49BB-461F-9BA9-6793F5BE5D32}
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={autopf}\EngInventory
DefaultGroupName=EngInventory
OutputDir=..\dist\installer
OutputBaseFilename=EngInventory_Setup_1.0.0
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=admin
SetupIconFile=..\assets\icons\app.ico
UninstallDisplayIcon={app}\EngInventory.exe
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
[Files]
Source: "..\dist\EngInventory\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\EngInventory"; Filename: "{app}\EngInventory.exe"
Name: "{autodesktop}\EngInventory"; Filename: "{app}\EngInventory.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\EngInventory.exe"; Description: "Launch EngInventory"; Flags: nowait postinstall skipifsilent runasoriginaluser
