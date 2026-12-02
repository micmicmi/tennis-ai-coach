param()

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$destination = Join-Path $projectRoot 'data\incoming\youtube_additional'
$downloader = Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Packages\yt-dlp.yt-dlp_Microsoft.Winget.Source_8wekyb3d8bbwe\yt-dlp.exe'
$ffmpeg = Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin'

if (-not (Test-Path -LiteralPath $downloader -PathType Leaf)) {
    throw 'yt-dlp was not found at the expected location.'
}
if (-not (Test-Path -LiteralPath (Join-Path $ffmpeg 'ffmpeg.exe') -PathType Leaf)) {
    throw 'FFmpeg was not found at the expected location.'
}

$links = @()
foreach ($index in 1..2) {
    $link = (Read-Host "Paste YouTube video link $index and press Enter").Trim()
    $uri = $null
    if (-not [System.Uri]::TryCreate($link, [System.UriKind]::Absolute, [ref]$uri) -or
        $uri.Scheme -ne 'https' -or
        $uri.Host -notin @('youtube.com', 'www.youtube.com', 'm.youtube.com', 'youtu.be', 'www.youtu.be')) {
        throw "Video link $index is not a valid HTTPS YouTube link."
    }
    $links += $link
}

New-Item -ItemType Directory -Force -Path $destination | Out-Null
$outputTemplate = Join-Path $destination '%(id)s.%(ext)s'
& $downloader --no-playlist --no-overwrites --ffmpeg-location $ffmpeg `
    -f 'bv*[ext=mp4][vcodec^=avc1]+ba[ext=m4a]/bv*[ext=mp4]+ba[ext=m4a]/bv*+ba' `
    --merge-output-format mp4 -o $outputTemplate -- $links
if ($LASTEXITCODE -ne 0) {
    throw "Download failed with exit code $LASTEXITCODE. See the messages above."
}
Write-Host "Finished. Saved videos to: $destination"
