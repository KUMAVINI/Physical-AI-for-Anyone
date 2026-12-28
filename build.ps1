# Makes the folder runtime: Python and the packages of uv.lock. It can be moved together with the project.
# Nothing is downloaded unless -Online is given. Otherwise the parts have to be in .tools already.
# -Zip packs everything that other people need into one file.
# -Rust does something else: it builds robots\fast.dll again from the folder fast, without the internet.
param([switch]$Online, [switch]$Zip, [switch]$Rust)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
if ($Rust) {
    & cargo build --release --offline --manifest-path "$root\fast\Cargo.toml"
    if ($LASTEXITCODE) { throw 'The folder fast could not be built.' }
    Copy-Item "$root\fast\target\release\fast.dll" "$root\robots" -Force
    return
}
$uv = if (Test-Path "$root\.tools\uv\uv.exe") { "$root\.tools\uv\uv.exe" } else { (Get-Command uv).Source }
$env:UV_PYTHON_INSTALL_DIR = "$root\.tools\python"
$env:UV_CACHE_DIR = "$root\.tools\cache"
$env:UV_PYTHON_PREFERENCE = 'only-managed'
$env:UV_LINK_MODE = 'copy'
$env:UV_NO_PROGRESS = '1'
$env:UV_OFFLINE = if ($Online) { '0' } else { '1' }

function Get-Python { Get-ChildItem "$root\.tools\python" -Directory -Filter 'cpython-3.12.*' -ErrorAction SilentlyContinue | Select-Object -First 1 }
if (-not (Get-Python)) { & $uv python install 3.12; if ($LASTEXITCODE) { throw 'Python is missing. Try again with -Online.' } }
if (Test-Path "$root\runtime") { Remove-Item "$root\runtime" -Recurse -Force }
Copy-Item (Get-Python).FullName "$root\runtime" -Recurse
& $uv export --project $root --frozen --no-hashes --no-emit-project --quiet --output-file "$root\.tools\packages.txt"
if ($LASTEXITCODE) { throw 'uv.lock cannot be read.' }
& $uv pip sync --quiet --python "$root\runtime\python.exe" --break-system-packages "$root\.tools\packages.txt"
if ($LASTEXITCODE) { throw 'Packages are missing. Try again with -Online.' }

# Of Qt only what the window needs. That halves the size, and leaves out parts under the GPL that nothing here uses.
$qt = "$root\runtime\Lib\site-packages\PySide6"
$need = '(__init__|_config|_git_pyside_version)\.py', 'Qt(Core|Gui|Widgets)\.pyd', 'Qt6(Core|Gui|Widgets)\.dll', 'pyside6\.abi3\.dll', '(msvcp|vcruntime)140\w*\.dll',
        'plugins\\platforms\\qwindows\.dll', 'plugins\\styles\\qmodernwindowsstyle\.dll'
Get-ChildItem $qt -Recurse -File | Where-Object { $_.FullName.Substring($qt.Length + 1) -notmatch "^($($need -join '|'))$" } | Remove-Item -Force
Get-ChildItem $qt -Recurse -Directory | Sort-Object FullName -Descending | Where-Object { -not (Get-ChildItem $_.FullName) } | Remove-Item
Remove-Item "$root\runtime\Scripts\pyside6-*.exe"

# See robots\autoload.py. The first line is the way from the packages to the project.
[IO.File]::WriteAllText("$root\runtime\Lib\site-packages\robots.pth", "..\..\..`nimport robots.autoload`n")
# A new Windows does not have the C++ library that MuJoCo and ONNX Runtime need. Qt brings it along.
Copy-Item "$root\runtime\Lib\site-packages\PySide6\msvcp140*.dll", "$root\runtime\Lib\site-packages\PySide6\vcruntime140*.dll" "$root\runtime" -Force

if ($Zip) {
    $about = [IO.File]::ReadAllText("$root\pyproject.toml")
    $name = "$root\" + (('name', 'version' | ForEach-Object { [regex]::Match($about, "(?m)^$_ = `"(.+?)`"").Groups[1].Value }) -join '-') + '.zip'
    if (Test-Path $name) { Remove-Item $name }
    Push-Location $root
    $parts = 'start.bat', 'README.md', 'README.ko.md', 'README.zh.md', 'LICENSE', 'licenses', 'docs', 'robots', 'fast', 'lessons', 'files', 'runtime'
    & "$env:SystemRoot\System32\tar.exe" -a -c -f $name --exclude __pycache__ --exclude fast/target @parts
    $code = $LASTEXITCODE
    Pop-Location
    if ($code) { throw 'The ZIP could not be written.' }
    "{0}: {1:N0} MB, SHA-256 {2}" -f $name, ((Get-Item $name).Length / 1MB), (Get-FileHash $name).Hash.ToLower()
}
