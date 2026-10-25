# Dot-source this in a PowerShell window to use Flutter with all caches on F:
#   . "F:\Hate Speech Classifier\tools\dev_setup\flutter_env.ps1"
$env:ANDROID_HOME = "F:\dev\android-sdk"; $env:ANDROID_SDK_ROOT = $env:ANDROID_HOME
$env:ANDROID_USER_HOME = "F:\dev\android-user"; $env:GRADLE_USER_HOME = "F:\dev\gradle-home"; $env:PUB_CACHE = "F:\dev\pub-cache"
$env:Path = "F:\dev\flutter\bin;F:\dev\android-sdk\platform-tools;" + (($env:Path -split ';' | Where-Object { $_ -notlike 'F:\dev\flutter\bin' }) -join ';')
