; ============================================
; setup.iss - Script de Inno Setup para RestaurantPOS
; Genera un instalador profesional para Windows
; ============================================

[Setup]
AppName=RestaurantPOS
AppVersion=1.0
AppPublisher=RestaurantPOS
DefaultDirName={autopf}\RestaurantPOS
DefaultGroupName=RestaurantPOS
OutputDir=..\dist
OutputBaseFilename=RestaurantPOS_Setup_v1.0
Compression=lzma2
SolidCompression=yes
SetupIconFile=..\assets\icono.ico
UninstallDisplayIcon={app}\RestaurantPOS.exe
WizardStyle=modern
PrivilegesRequired=admin

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el escritorio"; GroupDescription: "Accesos directos:"; Flags: checked
Name: "startmenuicon"; Description: "Crear acceso directo en el menú Inicio"; GroupDescription: "Accesos directos:"; Flags: checked

[Files]
; Ejecutable principal
Source: "..\dist\RestaurantPOS.exe"; DestDir: "{app}"; Flags: ignoreversion

; Archivos de datos
Source: "..\data\config.ini"; DestDir: "{app}\data"; Flags: onlyifdoesntexist
Source: "..\src\web\*"; DestDir: "{app}\web"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\RestaurantPOS"; Filename: "{app}\RestaurantPOS.exe"
Name: "{group}\Desinstalar RestaurantPOS"; Filename: "{uninstallexe}"
Name: "{autodesktop}\RestaurantPOS"; Filename: "{app}\RestaurantPOS.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\RestaurantPOS.exe"; Description: "Abrir RestaurantPOS"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\data\restaurante.db"
Type: filesandordirs; Name: "{app}\data\errores.log"
Type: filesandordirs; Name: "{app}\data\tickets_pendientes.log"
