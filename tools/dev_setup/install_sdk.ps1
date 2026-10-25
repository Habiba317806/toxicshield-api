# Installs Android SDK packages one at a time with the new Android CLI, retrying on network failures.
# Installing a package means agreeing to the Android SDK License Agreement (the user agreed on 19 Oct 2026).
# Run: powershell -NoProfile -ExecutionPolicy Bypass -File tools\dev_setup\install_sdk.ps1
$env:JAVA_HOME = "F:\dev\jdk-17"
$a = "F:\dev\android-sdk\cmdline-tools\latest\bin\android.exe"
$packages = "platform-tools", "platforms/android-36", "build-tools/36.1.0"

function Installed($pkg) {
  [bool](& $a --sdk=F:\dev\android-sdk sdk list 2>&1 | Select-String -SimpleMatch "$pkg ")
}

foreach ($p in $packages) {
  for ($try = 1; $try -le 5; $try++) {
    if (Installed $p) { Write-Output "$(Get-Date -Format HH:mm:ss) $p : installed"; break }
    Write-Output "$(Get-Date -Format HH:mm:ss) $p : attempt $try"
    & $a --sdk=F:\dev\android-sdk sdk install $p 2>&1 | Where-Object { $_ -notmatch '\[\.*' } | Select-Object -Last 2 | ForEach-Object { "    $_" }
    if (-not (Installed $p)) { Start-Sleep -Seconds (15 * $try) }
  }
  if (-not (Installed $p)) { Write-Output "FAILED: $p after 5 attempts"; exit 1 }
}
Write-Output "ALL SDK PACKAGES INSTALLED"
