# Creates a throw-away Flutter app in F:\dev\sample_app and builds a release APK (proves the toolchain).
# Needs the NDK first (install_ndk.ps1).
# Run: powershell -NoProfile -ExecutionPolicy Bypass -File tools\dev_setup\test_build.ps1
$env:ANDROID_HOME = "F:\dev\android-sdk"; $env:ANDROID_SDK_ROOT = $env:ANDROID_HOME
$env:ANDROID_USER_HOME = "F:\dev\android-user"; $env:GRADLE_USER_HOME = "F:\dev\gradle-home"; $env:PUB_CACHE = "F:\dev\pub-cache"
$env:Path = "F:\dev\flutter\bin;F:\dev\android-sdk\platform-tools;" + $env:Path
$f = "F:\dev\flutter\bin\flutter.bat"
Set-Location F:\dev
if (-not (Test-Path F:\dev\sample_app\pubspec.yaml)) { & $f create --platforms=android --org com.toxicshield sample_app 2>&1 | Select-Object -Last 3 }
Set-Location F:\dev\sample_app
for ($try = 1; $try -le 3; $try++) {
  Write-Output "$(Get-Date -Format HH:mm:ss) build attempt $try"
  & $f build apk --release 2>&1 | Select-Object -Last 12
  if (Test-Path build\app\outputs\flutter-apk\app-release.apk) { break }
  Start-Sleep 20
}
$apk = "F:\dev\sample_app\build\app\outputs\flutter-apk\app-release.apk"
if (Test-Path $apk) { Write-Output ("TEST APK OK: {0:N1} MB" -f ((Get-Item $apk).Length / 1MB)) } else { Write-Output "TEST APK FAILED" }
