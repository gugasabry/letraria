# Copia o Letraria original para a TV Box, sem zip/tar e sem .venv/sormany.
param(
    [string]$HostName = "192.168.0.110",
    [string]$User = "unboxing"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Target = "${User}@${HostName}:~/letraria/"

function Convert-ToUnixLineEndings([string]$Path) {
    $bytes = [System.IO.File]::ReadAllBytes($Path)
    $text = [System.Text.Encoding]::UTF8.GetString($bytes)
    $text = $text -replace "`r`n", "`n" -replace "`r", "`n"
    $utf8 = New-Object System.Text.UTF8Encoding $false
    [System.IO.File]::WriteAllText($Path, $text, $utf8)
}

Write-Host "Convertendo .sh para LF (Linux)..."
Get-ChildItem -Path $Root -Recurse -File -Include *.sh,*.desktop |
    Where-Object { $_.FullName -notmatch '\\(\.venv|sormany2|sormany)\\' } |
    ForEach-Object { Convert-ToUnixLineEndings $_.FullName }

$files = @(
    "config.py", "main.py", "requirements.txt", "README.md", "LICENSES.md",
    "run.sh", "run_tvbox.sh", "instalar_tvbox.sh"
)
$dirs = @(
    "core", "data", "scenes", "graphics", "ui", "content", "voice",
    "assets", "tests", "tools", "docs"
)

Write-Host "Criando ~/letraria na TV Box..."
ssh "${User}@${HostName}" "rm -rf ~/letraria && mkdir -p ~/letraria"

Write-Host "Enviando arquivos..."
Push-Location $Root
try {
    $fileArgs = $files | Where-Object { Test-Path $_ }
    scp @fileArgs $Target
    foreach ($dir in $dirs) {
        if (Test-Path $dir) {
            Write-Host "  pasta $dir"
            scp -r $dir $Target
        }
    }
} finally {
    Pop-Location
}

Write-Host ""
Write-Host "Copia terminou. Na TV Box:"
Write-Host "  ssh ${User}@${HostName}"
Write-Host "  cd ~/letraria"
Write-Host "  sed -i 's/\r`$//' instalar_tvbox.sh run_tvbox.sh run.sh"
Write-Host "  chmod +x instalar_tvbox.sh run_tvbox.sh run.sh"
Write-Host "  ./instalar_tvbox.sh"
