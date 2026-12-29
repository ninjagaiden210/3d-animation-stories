# Installs everything inside this folder. No administrator rights, no changes to Windows.
# Downloads only from official sites and checks the SHA256 of each file before opening it.
param([switch]$Full, [switch]$ReportOnly)
$ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'
$Kit = Split-Path -Parent $PSScriptRoot; $script:passo = 0
function Diz($m, $c = 'White') { Write-Host $m -ForegroundColor $c }
function Passo($m) { $script:passo++; Diz ''; Diz "[$($script:passo) of 6] $m" 'Cyan' }

function Relatorio {
    Set-Location -LiteralPath $Kit
    if (Get-ChildItem 'programs\python\cpython-3.12.*\python.exe' -ErrorAction SilentlyContinue) { & "$Kit\run.bat" report | Out-Host; if ($LASTEXITCODE -eq 0) { return } }
    $tmp = Join-Path $Kit 'programs\_relatorio'; New-Item -ItemType Directory -Force $tmp | Out-Null
    $so = Get-CimInstance Win32_OperatingSystem; $pc = @("Windows: $($so.Caption) $($so.Version)", "Memory GB: $([math]::Round($so.TotalVisibleMemorySize / 1MB))") + @(Get-CimInstance Win32_VideoController | ForEach-Object { "Video: $($_.Name) $($_.DriverVersion)" })
    $pc | Out-File "$tmp\computer.txt" -Encoding utf8
    foreach ($l in @(Get-ChildItem 'programs\*.log' -ErrorAction SilentlyContinue)) {
        $x = [IO.File]::ReadAllText($l.FullName)
        foreach ($n in @($Kit, $env:USERPROFILE, $env:USERNAME, $env:COMPUTERNAME)) { if ($n -and $n.Length -gt 2) { $x = [regex]::Replace($x, [regex]::Escape($n), '<name>', 'IgnoreCase') } }
        [IO.File]::WriteAllText("$tmp\$($l.Name)", $x)
    }
    Compress-Archive -Path "$tmp\*" -DestinationPath REPORT.zip -Force; Remove-Item -Recurse -Force $tmp
    Diz 'Created REPORT.zip, without your user name or folders. Attach it to an issue.' 'Yellow'
}

function Certo($arq, $sha) { (Test-Path -LiteralPath $arq) -and ((Get-FileHash -LiteralPath $arq -Algorithm SHA256).Hash -eq $sha) }
function Baixa($nome, $url, $arq, $sha) {
    $part = "$arq.part"
    if (Certo $arq $sha) { return }
    foreach ($vez in 1, 2) {
        if (-not (Certo $part $sha)) {
            Diz "  downloading $nome"
            & curl.exe -L --fail --retry 6 --retry-delay 4 --connect-timeout 30 -C - -# -o $part $url
            if ($LASTEXITCODE -notin 0, 22, 33) { throw "could not download $nome (code $LASTEXITCODE). Check the internet and open INSTALL.bat again: it continues where it stopped." }
        }
        if (Certo $part $sha) { Move-Item -LiteralPath $part $arq -Force; return }
        Diz '  the file arrived damaged; downloading again' 'Yellow'; if (Test-Path -LiteralPath $part) { Remove-Item -LiteralPath $part }
    }
    throw "$nome arrived damaged twice. Try again later."
}
function Abre($zip, $dest) { New-Item -ItemType Directory -Force $dest | Out-Null; & "$env:SystemRoot\System32\tar.exe" -xf $zip -C $dest; if ($LASTEXITCODE) { throw "could not open $zip" } }

if ($ReportOnly) { Relatorio; exit 0 }
try {
    # Accents, very long paths and cloud folders break the voice and image programs: use C:\Stories3D
    if (($Kit -match '[^\x20-\x7E]') -or ($Kit.Length -gt 100) -or ($Kit -match 'OneDrive|Google Drive|Dropbox') -or ($Kit -match "[%!&^;,']")) {
        $novo = 'C:\Stories3D'; if (Test-Path $novo) { throw "this folder has accents, a path that is too long, or is in the cloud, and $novo already exists. If it is this program, open INSTALL.bat there." }
        Diz "This folder has accents, a path that is too long, or is in the cloud. Installing in $novo." 'Yellow'
        & robocopy.exe $Kit $novo /E /NFL /NDL /NJH /NJS /NP /XD programs | Out-Null
        if ($LASTEXITCODE -ge 8) { throw "could not copy to $novo. Extract the ZIP directly to C:\Stories3D." }
        $Kit = $novo
    }
    Set-Location -LiteralPath $Kit; New-Item -ItemType Directory -Force 'programs\_downloads' | Out-Null
    try { Start-Transcript -Path "$Kit\programs\install.log" -Append | Out-Null } catch {}
    $P = "$Kit\programs"; $D = "$P\_downloads"

    Passo 'Checking the computer'
    if (-not [Environment]::Is64BitOperatingSystem -or [Environment]::OSVersion.Version.Build -lt 17763) { throw 'needs 64-bit Windows 10 (late 2018 or newer) or 11.' }
    $livre = [math]::Round((Get-PSDrive $Kit.Substring(0, 1)).Free / 1GB, 1); $video = @(Get-CimInstance Win32_VideoController | ForEach-Object Name)
    Diz "  graphics card: $($video -join ', ')"; Diz "  free space: $livre GB"
    if ($livre -lt 5) { throw "only $livre GB free. Free up at least 5 GB." }
    if (-not ($video -match 'NVIDIA|AMD|Radeon|Intel')) { Diz '  Unknown graphics card. Going on, but it may be slow.' 'Yellow' }

    Passo 'Python and packages (about 200 MB)'
    if (-not (Test-Path "$P\uv\uv.exe")) { Baixa 'uv' 'https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-pc-windows-msvc.zip' "$D\uv.zip" '4599e5fcab7f4eb1c1524c2ead0a95f825971b5d32015cdc22477193b4b7e27f'; Abre "$D\uv.zip" "$P\uv" }
    $env:UV_PYTHON_INSTALL_DIR = "$P\python"; $env:UV_CACHE_DIR = "$P\_cache"; $env:UV_PYTHON_PREFERENCE = 'only-managed'; $env:UV_PYTHON_INSTALL_BIN = '0'; $env:UV_PYTHON_INSTALL_REGISTRY = '0'; $env:UV_NO_CONFIG = '1'; $env:UV_LINK_MODE = 'copy'; $env:PYTHONNOUSERSITE = '1'
    foreach ($v in 'PYTHONHOME', 'PYTHONPATH', 'VIRTUAL_ENV') { [Environment]::SetEnvironmentVariable($v, $null) }
    $acha = { Get-ChildItem "$P\python\cpython-3.12.*\python.exe" -ErrorAction SilentlyContinue | Select-Object -First 1 }
    $py = & $acha
    if (-not $py) { & "$P\uv\uv.exe" python install 3.12; if ($LASTEXITCODE) { throw 'could not install Python.' }; $py = & $acha }
    & "$P\uv\uv.exe" pip install --python $py.FullName --break-system-packages -r "$Kit\installer\requirements.txt"; if ($LASTEXITCODE) { throw 'could not install the Python packages. Check the internet.' }

    Passo 'Blender (425 MB)'
    $b = Get-ChildItem "$P\blender*\blender.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $b -and -not $Full) { $b = Get-ChildItem "$env:ProgramFiles\Blender Foundation\Blender 5.3\blender.exe" -ErrorAction SilentlyContinue | Select-Object -First 1; if ($b) { Diz '  you already have Blender 5.3: using yours' } }
    if (-not $b) { Baixa 'Blender 5.3' 'https://download.blender.org/release/Blender5.3/blender-5.3.0-windows-x64.zip' "$D\blender.zip" '3ac567a63d59d9934f7b9213bfb27ba05760e1fb366f8f55c381573ec3eabfa8'; Diz '  extracting'; Abre "$D\blender.zip" "$P\_abrindo"; Move-Item "$P\_abrindo\blender-5.3.0-windows-x64" "$P\blender-5.3"; Remove-Item "$P\_abrindo" }

    Passo 'FFmpeg (120 MB)'
    if (-not (Get-ChildItem "$P\ffmpeg*\bin\ffmpeg.exe" -ErrorAction SilentlyContinue)) { Baixa 'FFmpeg' 'https://www.gyan.dev/ffmpeg/builds/packages/ffmpeg-9.1-essentials_build.zip' "$D\ffmpeg.zip" 'b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd'; Abre "$D\ffmpeg.zip" $P }

    Passo 'Voice (354 MB)'
    New-Item -ItemType Directory -Force "$P\voice" | Out-Null; $u = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0'
    Baixa 'the voice' "$u/kokoro-v1.0.onnx" "$P\voice\kokoro-v1.0.onnx" '7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5'
    Baixa 'the voice styles' "$u/voices-v1.0.bin" "$P\voice\voices-v1.0.bin" 'bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d'

    Passo 'Making a test video (a few minutes)'
    & "$Kit\run.bat" test; if ($LASTEXITCODE) { throw 'the test video failed.' }
    foreach ($x in "$P\_downloads", "$P\_cache") { if (Test-Path $x) { Remove-Item -Recurse -Force $x } }   # only what this installer downloaded
    Diz ''; Diz "INSTALLED in $Kit" 'Green'; Diz 'Now open this folder in Claude Code and ask for your video.' 'Green'
    try { Stop-Transcript | Out-Null } catch {}; exit 0
} catch {
    Diz ''; Diz "STOPPED: $($_.Exception.Message)" 'Red'; Diz "(line $($_.InvocationInfo.ScriptLineNumber))"; try { Stop-Transcript | Out-Null } catch {}
    try { Relatorio } catch { Diz "The report failed too: $($_.Exception.Message). Take a picture of this screen." 'Yellow' }
    exit 1
}
