# Downloads Flutter 3.47.7, the Android command-line tools and JDK 17 into F:\dev\downloads and verifies checksums.
# Run: powershell -NoProfile -ExecutionPolicy Bypass -File tools\dev_setup\download_tools.ps1
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$dl = "F:\dev\downloads"
New-Item -ItemType Directory $dl -Force | Out-Null

# Expected checksums from the official sources
$fr = Invoke-RestMethod "https://storage.googleapis.com/flutter_infra_release/releases/releases_windows.json"
$flutter = $fr.releases | Where-Object { $_.version -eq "3.47.7" -and $_.channel -eq "stable" } | Select-Object -First 1
$x = [xml](Invoke-WebRequest "https://dl.google.com/android/repository/repository2-3.xml" -UseBasicParsing).Content
$cl = ($x.SelectNodes("//remotePackage") | Where-Object { $_.path -eq "cmdline-tools;latest" } | Select-Object -First 1).archives.archive |
      Where-Object { $_.'host-os' -eq "windows" } | Select-Object -First 1
$j = (Invoke-RestMethod "https://api.adoptium.net/v3/assets/latest/17/hotspot?architecture=x64&image_type=jdk&os=windows&vendor=eclipse")[0].binary.package

$items = @(
  @{ name = "JDK 17";        url = $j.link;   file = "jdk17.zip";            algo = "SHA256"; sum = $j.checksum },
  @{ name = "Android tools"; url = "https://dl.google.com/android/repository/$($cl.complete.url)"; file = "cmdline-tools.zip"; algo = "SHA1"; sum = $cl.complete.checksum.'#text' },
  @{ name = "Flutter";       url = "$($fr.base_url)/$($flutter.archive)"; file = "flutter.zip"; algo = "SHA256"; sum = $flutter.sha256 }
)
foreach ($it in $items) {
  $out = Join-Path $dl $it.file
  Write-Output "$(Get-Date -Format HH:mm:ss) downloading $($it.name) ..."
  & curl.exe -L --fail --retry 5 --retry-delay 5 -C - -s -o $out $it.url
  if ($LASTEXITCODE -ne 0) { throw "$($it.name): download failed (curl exit $LASTEXITCODE)" }
  $hash = (Get-FileHash $out -Algorithm $it.algo).Hash
  if ($hash -ne $it.sum.ToUpper()) { throw "$($it.name): CHECKSUM MISMATCH (got $hash, expected $($it.sum))" }
  Write-Output ("$(Get-Date -Format HH:mm:ss) {0}: OK, {1:N0} MB, {2} verified" -f $it.name, ((Get-Item $out).Length / 1MB), $it.algo)
}
Write-Output "ALL DOWNLOADS VERIFIED"
