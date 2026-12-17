param(
    [string]$Interpretador = "python",
    [string]$Tesseract = "$env:ProgramFiles\Tesseract-OCR",
    [string]$ISCC = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    [string]$Modelo = "$Tesseract\tessdata\por.traineddata"
)

$ErrorActionPreference = "Stop"
Push-Location "$PSScriptRoot\.."
try {
    foreach ($arquivo in @("$Tesseract\tesseract.exe", $Modelo, $ISCC)) {
        if (!(Test-Path -LiteralPath $arquivo -PathType Leaf)) {
            throw "Verifique o Tesseract, o idioma por e o Inno Setup."
        }
    }
    & $Interpretador -m venv build\venv
    if ($LASTEXITCODE) { throw "Falha ao criar ambiente Python." }
    $python = ".\build\venv\Scripts\python.exe"
    & $python -m pip install -r requirements.txt "pyinstaller>=6.17,<7"
    if ($LASTEXITCODE) { throw "Falha ao preparar dependencias." }
    & $python -m unittest tests.test_enviar_banco tests.test_hospital
    if ($LASTEXITCODE) { throw "Falha nos testes." }
    & $python -m PyInstaller --clean --noconfirm --onedir --windowed --name SAME `
        --specpath build --collect-all pypdfium2_raw --collect-data pypdfium2 `
        --collect-submodules firebirdsql --exclude-module mysql interface.py
    if ($LASTEXITCODE) { throw "Falha ao gerar SAME.exe." }

    $ocr = "dist\SAME\tesseract"
    New-Item -ItemType Directory -Path "$ocr\tessdata" -Force | Out-Null
    Copy-Item "$Tesseract\tesseract.exe", "$Tesseract\*.dll" -Destination $ocr
    Copy-Item $Modelo "$ocr\tessdata\por.traineddata"
    Copy-Item "$Tesseract\tessdata\configs" "$ocr\tessdata" -Recurse
    Get-ChildItem $Tesseract -File -Include "LICENSE*", "COPYING*", "NOTICE*" -Recurse |
        ForEach-Object {
            $destino = Join-Path "$ocr\licencas" $_.FullName.Substring($Tesseract.Length + 1)
            New-Item -ItemType Directory -Force (Split-Path $destino) | Out-Null
            Copy-Item $_.FullName $destino
        }
    $idiomas = & "$ocr\tesseract.exe" --tessdata-dir "$ocr\tessdata" --list-langs
    if ($LASTEXITCODE -or $idiomas -notcontains "por") { throw "OCR indisponivel." }

    $app = Start-Process "dist\SAME\SAME.exe" -PassThru
    try {
        $limite = (Get-Date).AddSeconds(30)
        do {
            Start-Sleep -Milliseconds 250
            $app.Refresh()
        } until ($app.HasExited -or $app.MainWindowTitle -like "SAME *" -or (Get-Date) -gt $limite)
        if ($app.HasExited -or $app.MainWindowTitle -notlike "SAME *") {
            throw "Falha ao abrir o SAME."
        }
        $app.CloseMainWindow() | Out-Null
        if (!$app.WaitForExit(10000) -or $app.ExitCode) { throw "Falha ao fechar o SAME." }
    } finally {
        if (!$app.HasExited) { $app.Kill() }
    }
    & $ISCC windows\SAME.iss
    if ($LASTEXITCODE) { throw "Falha ao gerar o instalador." }
} finally {
    Pop-Location
}
