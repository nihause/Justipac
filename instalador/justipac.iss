; Instalador do JustiPac para Windows. Instala só para o usuário, sem pedir administrador.
; Montado por ferramentas/empacotar.py: /DVersao /DNumero /DOrigem /DSaida
[Setup]
AppId={{B2F4A6D3-5C18-4E7B-9A60-3D81E7C4F215}
AppName=JustiPac
AppVersion={#Versao}
AppPublisher=RODSOFT
AppPublisherURL=https://rodsoft.com.br/downloads.php#justipac
AppSupportURL=https://rodsoft.com.br/suporte.php
DefaultDirName={localappdata}\Programs\JustiPac
DisableProgramGroupPage=yes
DisableWelcomePage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir={#Saida}
OutputBaseFilename=JustiPac-Windows-Setup
SetupIconFile=..\icones\justipac.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
ChangesAssociations=yes
UninstallDisplayName=JustiPac
UninstallDisplayIcon={app}\JustiPac.exe
VersionInfoVersion={#Numero}
VersionInfoProductName=JustiPac
VersionInfoCompany=RODSOFT

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "atalho"; Description: "Criar atalho na área de trabalho"

Name: "padrao"; Description: "Usar o JustiPac para abrir arquivos ZIP e RAR"

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#Origem}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\JustiPac"; Filename: "{app}\JustiPac.exe"; WorkingDir: "{app}"; AppUserModelID: "Niehues.JustiPac"
Name: "{autodesktop}\JustiPac"; Filename: "{app}\JustiPac.exe"; WorkingDir: "{app}"; AppUserModelID: "Niehues.JustiPac"; Tasks: atalho

[Registry]
Root: HKCU; Subkey: "Software\JustiPac"; ValueType: string; ValueData: ""; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\JustiPac\Capabilities"; ValueType: string; ValueName: "ApplicationName"; ValueData: "JustiPac"
Root: HKCU; Subkey: "Software\JustiPac\Capabilities"; ValueType: string; ValueName: "ApplicationDescription"; ValueData: "Compacta e descompacta arquivos ZIP e RAR"
Root: HKCU; Subkey: "Software\RegisteredApplications"; ValueType: string; ValueName: "JustiPac"; ValueData: "Software\JustiPac\Capabilities"; Flags: uninsdeletevalue
; Arquivo ZIP
Root: HKCU; Subkey: "Software\Classes\JustiPac.zip"; ValueType: string; ValueData: "Arquivo ZIP"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\JustiPac.zip\DefaultIcon"; ValueType: string; ValueData: "{app}\_internal\icones\zip.ico"
Root: HKCU; Subkey: "Software\Classes\JustiPac.zip\Application"; ValueType: string; ValueName: "ApplicationName"; ValueData: "JustiPac"
Root: HKCU; Subkey: "Software\Classes\JustiPac.zip\Application"; ValueType: string; ValueName: "ApplicationIcon"; ValueData: "{app}\JustiPac.exe,0"
Root: HKCU; Subkey: "Software\Classes\JustiPac.zip\Application"; ValueType: string; ValueName: "AppUserModelID"; ValueData: "Niehues.JustiPac"
Root: HKCU; Subkey: "Software\Classes\JustiPac.zip\shell\open"; ValueType: string; ValueData: "Abrir com o JustiPac"
Root: HKCU; Subkey: "Software\Classes\JustiPac.zip\shell\open"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "JustiPac"
Root: HKCU; Subkey: "Software\Classes\JustiPac.zip\shell\open\command"; ValueType: string; ValueData: """{app}\JustiPac.exe"" ""%1"""
Root: HKCU; Subkey: "Software\Classes\.zip\OpenWithProgids"; ValueType: string; ValueName: "JustiPac.zip"; ValueData: ""; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\JustiPac\Capabilities\FileAssociations"; ValueType: string; ValueName: ".zip"; ValueData: "JustiPac.zip"
; Arquivo RAR
Root: HKCU; Subkey: "Software\Classes\JustiPac.rar"; ValueType: string; ValueData: "Arquivo RAR"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\JustiPac.rar\DefaultIcon"; ValueType: string; ValueData: "{app}\_internal\icones\rar.ico"
Root: HKCU; Subkey: "Software\Classes\JustiPac.rar\Application"; ValueType: string; ValueName: "ApplicationName"; ValueData: "JustiPac"
Root: HKCU; Subkey: "Software\Classes\JustiPac.rar\Application"; ValueType: string; ValueName: "ApplicationIcon"; ValueData: "{app}\JustiPac.exe,0"
Root: HKCU; Subkey: "Software\Classes\JustiPac.rar\Application"; ValueType: string; ValueName: "AppUserModelID"; ValueData: "Niehues.JustiPac"
Root: HKCU; Subkey: "Software\Classes\JustiPac.rar\shell\open"; ValueType: string; ValueData: "Abrir com o JustiPac"
Root: HKCU; Subkey: "Software\Classes\JustiPac.rar\shell\open"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "JustiPac"
Root: HKCU; Subkey: "Software\Classes\JustiPac.rar\shell\open\command"; ValueType: string; ValueData: """{app}\JustiPac.exe"" ""%1"""
Root: HKCU; Subkey: "Software\Classes\.rar\OpenWithProgids"; ValueType: string; ValueName: "JustiPac.rar"; ValueData: ""; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\JustiPac\Capabilities\FileAssociations"; ValueType: string; ValueName: ".rar"; ValueData: "JustiPac.rar"
; Menu do botão direito
Root: HKCU; Subkey: "Software\Classes\Directory\shell\JustiPac"; ValueType: string; ValueData: "Compactar com o JustiPac"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Directory\shell\JustiPac"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\JustiPac.exe,0"
Root: HKCU; Subkey: "Software\Classes\Directory\shell\JustiPac"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"
Root: HKCU; Subkey: "Software\Classes\Directory\shell\JustiPac\command"; ValueType: string; ValueData: """{app}\JustiPac.exe"" --compactar ""%1"""
Root: HKCU; Subkey: "Software\Classes\*\shell\JustiPac"; ValueType: string; ValueData: "Compactar com o JustiPac"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\*\shell\JustiPac"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\JustiPac.exe,0"
Root: HKCU; Subkey: "Software\Classes\*\shell\JustiPac"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"
Root: HKCU; Subkey: "Software\Classes\*\shell\JustiPac\command"; ValueType: string; ValueData: """{app}\JustiPac.exe"" --compactar ""%1"""
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.zip\shell\JustiPac.Extrair"; ValueType: string; ValueData: "Descompactar com o JustiPac"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.zip\shell\JustiPac.Extrair"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\JustiPac.exe,0"
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.zip\shell\JustiPac.Extrair"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.zip\shell\JustiPac.Extrair\command"; ValueType: string; ValueData: """{app}\JustiPac.exe"" --extrair ""%1"""
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.rar\shell\JustiPac.Extrair"; ValueType: string; ValueData: "Descompactar com o JustiPac"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.rar\shell\JustiPac.Extrair"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\JustiPac.exe,0"
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.rar\shell\JustiPac.Extrair"; ValueType: string; ValueName: "MultiSelectModel"; ValueData: "Player"
Root: HKCU; Subkey: "Software\Classes\SystemFileAssociations\.rar\shell\JustiPac.Extrair\command"; ValueType: string; ValueData: """{app}\JustiPac.exe"" --extrair ""%1"""

[Run]
Filename: "{app}\JustiPac.exe"; Description: "Abrir o JustiPac"; Flags: nowait postinstall skipifsilent
Filename: "{app}\JustiPac.exe"; Flags: nowait; Check: Reabrir

[Code]
const
  Classes = 'Software\Classes\';
  Nosso = 'Software\JustiPac';

function OpenProcess(Acesso: LongWord; Herda: Boolean; Pid: LongWord): THandle;
  external 'OpenProcess@kernel32.dll stdcall';
function WaitForSingleObject(H: THandle; Ms: LongWord): LongWord;
  external 'WaitForSingleObject@kernel32.dll stdcall';
function CloseHandle(H: THandle): Boolean;
  external 'CloseHandle@kernel32.dll stdcall';

function PidDoPrograma: Integer;
begin
  Result := StrToIntDef(ExpandConstant('{param:ESPERAR|0}'), 0);
end;

function Reabrir: Boolean;
begin
  Result := (PidDoPrograma > 0) and (ExpandConstant('{param:NAOABRIR|0}') = '0');
end;

{ Na atualização o próprio programa passa o seu número, e o instalador espera ele fechar. }
function InitializeSetup: Boolean;
var
  H: THandle;
begin
  Result := True;
  if PidDoPrograma > 0 then begin
    H := OpenProcess($00100000, False, PidDoPrograma);
    if H <> 0 then begin
      Result := WaitForSingleObject(H, 120000) = 0;
      CloseHandle(H);
      if not Result then
        SuppressibleMsgBox('O JustiPac ainda está aberto. Feche o programa e tente de novo.', mbError, MB_OK, IDOK);
    end;
  end;
end;

{ Guarda o programa que a pessoa usava, para devolver na desinstalação. }
procedure TornarPadrao(Ext: String);
var
  Atual: String;
begin
  if RegQueryStringValue(HKCU, Classes + Ext, '', Atual) and (Atual <> '') and (Atual <> 'JustiPac' + Ext) then
    RegWriteStringValue(HKCU, Nosso, 'anterior' + Ext, Atual);
  RegWriteStringValue(HKCU, Classes + Ext, '', 'JustiPac' + Ext);
end;

procedure DevolverPadrao(Ext: String);
var
  Atual, Anterior: String;
begin
  if RegQueryStringValue(HKCU, Classes + Ext, '', Atual) and (Atual = 'JustiPac' + Ext) then begin
    if RegQueryStringValue(HKCU, Nosso, 'anterior' + Ext, Anterior) then
      RegWriteStringValue(HKCU, Classes + Ext, '', Anterior)
    else
      RegDeleteValue(HKCU, Classes + Ext, '');
  end;
end;

procedure CurStepChanged(Passo: TSetupStep);
begin
  if (Passo = ssPostInstall) and WizardIsTaskSelected('padrao') then begin
    TornarPadrao('.zip');
    TornarPadrao('.rar');
  end;
end;

procedure CurUninstallStepChanged(Passo: TUninstallStep);
begin
  if Passo = usUninstall then begin
    DevolverPadrao('.zip');
    DevolverPadrao('.rar');
  end;
end;
