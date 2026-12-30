# Build Limbum-Compiler-Studio.exe and install Desktop + Start Menu shortcuts
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$csc = "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
$ico = Join-Path $root "limbum_compiler\web\static\limbum_app.ico"
$cs  = Join-Path $root "desktop_app\LimbumCompilerApp.cs"
$exe = Join-Path $root "Limbum-Compiler-Studio.exe"

& $csc /nologo /target:winexe /optimize+ "/out:$exe" "/win32icon:$ico" /r:System.Windows.Forms.dll "$cs"
Write-Output "Built native Windows executable: $exe"

$wsh = New-Object -ComObject WScript.Shell
$desktopLnk = Join-Path ([Environment]::GetFolderPath("Desktop")) "Limbum Compiler Studio.lnk"
$startMenuLnk = Join-Path ([Environment]::GetFolderPath("Programs")) "Limbum Compiler Studio.lnk"

foreach ($lnkPath in @($desktopLnk, $startMenuLnk)) {
    $sc = $wsh.CreateShortcut($lnkPath)
    $sc.TargetPath = $exe
    $sc.WorkingDirectory = $root
    $sc.IconLocation = "$ico,0"
    $sc.Description = "CS4110 Bidirectional Limbum (Wimbum) <-> English Mini-Compiler Studio"
    $sc.Save()
    Write-Output "Installed app shortcut: $lnkPath"
}
