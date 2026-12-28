# Makes the folder runtime: Python and the packages of uv.lock. It can be moved together with the project.
# Nothing is downloaded unless -Online is given. Otherwise the parts have to be in .tools already.
# -Zip packs everything that other people need into one file.
param([switch]$Online, [switch]$Zip)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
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

# See g1\autoload.py. The first line is the way from the packages to the project.
[IO.File]::WriteAllText("$root\runtime\Lib\site-packages\hello_g1.pth", "..\..\..`nimport g1.autoload`n")
# A new Windows does not have the C++ library that MuJoCo and ONNX Runtime need. Qt brings it along.
Copy-Item "$root\runtime\Lib\site-packages\PySide6\msvcp140*.dll", "$root\runtime\Lib\site-packages\PySide6\vcruntime140*.dll" "$root\runtime" -Force

if ($Zip) {
    $version = [regex]::Match([IO.File]::ReadAllText("$root\pyproject.toml"), 'version = "(.+?)"').Groups[1].Value
    $name = "$root\hello-g1-$version.zip"
    if (Test-Path $name) { Remove-Item $name }
    Push-Location $root
    $parts = @('start.bat', 'README.md', 'LICENSE', 'docs', 'g1', 'lessons', 'files', 'runtime') | Where-Object { Test-Path $_ }
    & "$env:SystemRoot\System32\tar.exe" -a -c -f $name --exclude __pycache__ @parts
    $code = $LASTEXITCODE
    Pop-Location
    if ($code) { throw 'The ZIP could not be written.' }
    "{0}: {1:N0} MB, SHA-256 {2}" -f $name, ((Get-Item $name).Length / 1MB), (Get-FileHash $name).Hash.ToLower()
}
