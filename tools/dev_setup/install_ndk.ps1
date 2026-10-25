# Downloads Android NDK 28.2.13676358 (713 MB) with resume + retries, verifies SHA1, unpacks into the SDK.
# Safe to run again after a dropped connection: it continues the partial download in F:\dev\downloads.
# Run: powershell -NoProfile -ExecutionPolicy Bypass -File tools\dev_setup\install_ndk.ps1
$ErrorActionPreference = "Stop"; $ProgressPreference = "SilentlyContinue"
$ver = "28.2.13676358"; $dest = "F:\dev\android-sdk\ndk\$ver"; $zip = "F:\dev\downloads\ndk-$ver.zip"
if (Test-Path "$dest\source.properties") { Write-Output "NDK already installed"; exit 0 }
New-Item -ItemType Directory (Split-Path $zip) -Force | Out-Null

$x = [xml](Invoke-WebRequest "https://dl.google.com/android/repository/repository2-3.xml" -UseBasicParsing).Content
$arc = ($x.SelectNodes("//remotePackage") | Where-Object { $_.path -eq "ndk;$ver" } | Select-Object -First 1).archives.archive |
       Where-Object { $_.'host-os' -eq "windows" } | Select-Object -First 1
$url = "https://dl.google.com/android/repository/$($arc.complete.url)"
$sha1 = $arc.complete.checksum.'#text'.ToUpper(); $size = [int64]$arc.complete.size

function Have { if (Test-Path $zip) { (Get-Item $zip).Length } else { 0 } }

for ($try = 1; $try -le 30 -and (Have) -lt $size; $try++) {
  Write-Output ("{0} attempt {1}: {2:N0} of {3:N0} MB so far" -f (Get-Date -Format HH:mm:ss), $try, ((Have) / 1MB), ($size / 1MB))
  & curl.exe -L --fail -C - -s --speed-limit 1000 --speed-time 60 -o $zip $url
  if ((Have) -lt $size) { Start-Sleep ([Math]::Min(120, 10 * $try)) }  # wait longer when the connection is down
}
if ((Have) -lt $size) {
  Write-Output ("DOWNLOAD NOT FINISHED ({0:N0} of {1:N0} MB). Check the internet connection and run this script again." -f ((Have) / 1MB), ($size / 1MB))
  exit 1
}
if ((Get-FileHash $zip -Algorithm SHA1).Hash -ne $sha1) {
  Remove-Item $zip -Force  # damaged file: start fresh next time
  Write-Output "CHECKSUM MISMATCH - the downloaded file was damaged and has been deleted. Run this script again."
  exit 1
}
Write-Output ("{0} downloaded {1:N0} MB, SHA1 verified" -f (Get-Date -Format HH:mm:ss), ((Get-Item $zip).Length / 1MB))

$tmp = "F:\dev\downloads\ndktmp"; if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
New-Item -ItemType Directory $tmp, (Split-Path $dest) -Force | Out-Null
tar -xf $zip -C $tmp
$inner = Get-ChildItem $tmp -Directory | Select-Object -First 1
Move-Item $inner.FullName $dest
Remove-Item $tmp -Recurse -Force
Write-Output "$(Get-Date -Format HH:mm:ss) NDK installed: $(Test-Path "$dest\source.properties")"
