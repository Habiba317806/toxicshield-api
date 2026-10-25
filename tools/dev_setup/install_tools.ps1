# Extracts the verified downloads (see download_tools.ps1) into F:\dev and points all tool caches at F:.
# Run: powershell -NoProfile -ExecutionPolicy Bypass -File tools\dev_setup\install_tools.ps1
$ErrorActionPreference = "Stop"
$dev = "F:\dev"; $dl = "$dev\downloads"

# JDK 17 -> F:\dev\jdk-17
if (-not (Test-Path "$dev\jdk-17\bin\java.exe")) {
  tar -xf "$dl\jdk17.zip" -C $dev
  $j = Get-ChildItem $dev -Directory | Where-Object Name -like "jdk-17*" | Where-Object Name -ne "jdk-17" | Select-Object -First 1
  Rename-Item $j.FullName "jdk-17"
}
Write-Output "JDK:     $(Test-Path "$dev\jdk-17\bin\java.exe")"

# Android command-line tools -> F:\dev\android-sdk\cmdline-tools\latest (layout the tools expect)
$sdk = "$dev\android-sdk"
if (-not (Test-Path "$sdk\cmdline-tools\latest\bin\sdkmanager.bat")) {
  New-Item -ItemType Directory "$sdk\cmdline-tools" -Force | Out-Null
  $tmp = "$dev\downloads\cltmp"; if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
  New-Item -ItemType Directory $tmp | Out-Null
  tar -xf "$dl\cmdline-tools.zip" -C $tmp
  Move-Item "$tmp\cmdline-tools" "$sdk\cmdline-tools\latest"
  Remove-Item $tmp -Recurse -Force
}
Write-Output "Android: $(Test-Path "$sdk\cmdline-tools\latest\bin\sdkmanager.bat")"

# Flutter -> F:\dev\flutter
if (-not (Test-Path "$dev\flutter\bin\flutter.bat")) { tar -xf "$dl\flutter.zip" -C $dev }
Write-Output "Flutter: $(Test-Path "$dev\flutter\bin\flutter.bat")"

# User environment variables: every cache on F:, the system Java 20 left untouched
$vars = @{
  "ANDROID_HOME"      = $sdk
  "ANDROID_SDK_ROOT"  = $sdk
  "ANDROID_USER_HOME" = "$dev\android-user"
  "GRADLE_USER_HOME"  = "$dev\gradle-home"
  "PUB_CACHE"         = "$dev\pub-cache"
}
foreach ($k in $vars.Keys) {
  New-Item -ItemType Directory $vars[$k] -Force | Out-Null
  [Environment]::SetEnvironmentVariable($k, $vars[$k], "User")
}
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
$parts = @($userPath -split ";" | Where-Object { $_ })
foreach ($p in "$dev\flutter\bin", "$sdk\platform-tools", "$sdk\cmdline-tools\latest\bin") {
  if ($parts -notcontains $p) { $parts += $p }
}
[Environment]::SetEnvironmentVariable("Path", ($parts -join ";"), "User")
Write-Output "Environment variables set for user: $($vars.Keys -join ', '), Path"
# Afterwards: flutter config --jdk-dir F:\dev\jdk-17 --android-sdk F:\dev\android-sdk
