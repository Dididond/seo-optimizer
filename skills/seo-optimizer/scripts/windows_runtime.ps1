#requires -Version 5.1
# Официальная страница загрузки: https://www.chiark.greenend.org.uk/~sgtatham/putty/latest.html
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$arch = $env:PROCESSOR_ARCHITECTURE
if ($env:PROCESSOR_ARCHITEW6432) { $arch = $env:PROCESSOR_ARCHITEW6432 }
$build = switch ($arch) {
    'AMD64' { 'w64' }
    'ARM64' { 'wa64' }
    'x86'   { 'w32' }
    default { throw "Неподдерживаемая архитектура Windows: $arch" }
}

$url = "https://the.earth.li/~sgtatham/putty/latest/$build/putty.exe"
$folder = Join-Path $env:LOCALAPPDATA 'PuTTY-Portable'
[void][System.IO.Directory]::CreateDirectory($folder)
$exe = Join-Path $folder 'putty.exe'
$temp = Join-Path $folder ("putty-{0}.exe" -f [guid]::NewGuid())

try {
    Write-Host 'Скачиваю PuTTY с официального сайта...'
    Invoke-WebRequest -Uri $url -UseBasicParsing -OutFile $temp -TimeoutSec 90

    $signature = Get-AuthenticodeSignature -LiteralPath $temp
    if ($signature.Status -ne 'Valid' -or
        $signature.SignerCertificate.GetNameInfo('SimpleName', $false) -ne 'Simon Tatham') {
        throw 'Не удалось подтвердить подпись издателя PuTTY. Запуск отменён.'
    }

    # Если эта версия уже открыта, её можно запустить ещё раз без замены файла.
    if (!(Test-Path -LiteralPath $exe -PathType Leaf) -or
        (Get-FileHash -LiteralPath $exe).Hash -ne (Get-FileHash -LiteralPath $temp).Hash) {
        Move-Item -LiteralPath $temp -Destination $exe -Force
    }
    Start-Process -FilePath $exe -WorkingDirectory $folder
}
finally {
    if (Test-Path -LiteralPath $temp) {
        Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue
    }
}
