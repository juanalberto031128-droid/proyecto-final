$ErrorActionPreference = "Stop"

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$DesktopDir = [Environment]::GetFolderPath("Desktop")
$ShortcutPath = Join-Path $DesktopDir "Calculadora de Energía.lnk"

$VenvPythonW = Join-Path $ProjectDir ".venv\Scripts\pythonw.exe"
$VenvPython = Join-Path $ProjectDir ".venv\Scripts\python.exe"
$IconPath = Join-Path $ProjectDir "assets\icons\app.ico"

if (Test-Path $VenvPython) {
    & $VenvPython -c "from modules.icons import ensure_icons; ensure_icons()"
} else {
    python -c "from modules.icons import ensure_icons; ensure_icons()"
}

if (Test-Path $VenvPythonW) {
    $TargetExe = $VenvPythonW
} elseif (Test-Path $VenvPython) {
    $TargetExe = $VenvPython
} else {
    $TargetExe = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
    if (-not $TargetExe) {
        $TargetExe = (Get-Command python.exe).Source
    }
}

$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $TargetExe
$Shortcut.Arguments = "`"$ProjectDir\main.py`""
$Shortcut.WorkingDirectory = $ProjectDir
$Shortcut.Description = "Calculadora de Energía - Análisis del Consumo Eléctrico Doméstico"
if (Test-Path $IconPath) {
    $Shortcut.IconLocation = "$IconPath,0"
}
$Shortcut.Save()

Write-Host "Acceso directo creado correctamente en: $ShortcutPath"
