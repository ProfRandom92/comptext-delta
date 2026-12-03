# Render document-style banners around an unchanged archival image.
# Windows PowerShell / .NET System.Drawing. Never writes the master file.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$brand = $PSScriptRoot
$master = Join-Path $brand 'master/comptext-delta-compy-infinity.png'
$expected = '18b2240cd3e889614dad301eabda794e9c2d365fa476af7dc66272ce23517d41'
if ((Get-FileHash -LiteralPath $master -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected) {
    throw 'Brand master checksum changed'
}
$art = [Drawing.Image]::FromFile($master)
function Color($value) { [Drawing.ColorTranslator]::FromHtml($value) }
function Render-Banner([int]$width, [int]$height, [string]$name, [bool]$hero) {
    $out = Join-Path $brand "banners/$name"
    if (Test-Path -LiteralPath $out) { throw "Output already exists: $name" }
    $canvas = [Drawing.Bitmap]::new($width, $height)
    $g = [Drawing.Graphics]::FromImage($canvas)
    $bg = [Drawing.Drawing2D.LinearGradientBrush]::new(
        [Drawing.Rectangle]::new(0,0,$width,$height), (Color '#151031'), (Color '#051B2A'), [single]35
    )
    $ink = [Drawing.SolidBrush]::new((Color '#F4F7FF'))
    $muted = [Drawing.SolidBrush]::new((Color '#A8B5D3'))
    $gold = [Drawing.SolidBrush]::new((Color '#FFCF82'))
    $edge = [Drawing.Pen]::new((Color '#3A4965'), [single]1)
    $display = [Drawing.Font]::new('Segoe UI', [single]18, [Drawing.FontStyle]::Bold, [Drawing.GraphicsUnit]::Pixel)
    $body = [Drawing.Font]::new('Segoe UI', [single]15, [Drawing.FontStyle]::Regular, [Drawing.GraphicsUnit]::Pixel)
    $format = [Drawing.StringFormat]::new()
    $encoder = [Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'
    $params = [Drawing.Imaging.EncoderParameters]::new(1)
    $params.Param[0] = [Drawing.Imaging.EncoderParameter]::new([Drawing.Imaging.Encoder]::Quality, [long]92)
    try {
        $g.SmoothingMode = [Drawing.Drawing2D.SmoothingMode]::AntiAlias
        $g.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $g.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
        $g.FillRectangle($bg,0,0,$width,$height)
        if ($hero) { $artWidth=1320; $top=24 }
        else { $artWidth=1086; $top=14 }
        $artHeight=[int][Math]::Round($artWidth*$art.Height/$art.Width)
        $left=[int](($width-$artWidth)/2)
        $g.DrawImage($art,[Drawing.Rectangle]::new($left,$top,$artWidth,$artHeight))
        $g.DrawRectangle($edge,$left-1,$top-1,$artWidth+1,$artHeight+1)
        if ($hero) {
            $g.DrawString('COMPTEXT Δ', $display, $ink, [single]$left, [single]787)
            $g.DrawString('The Infinite Context', $body, $muted, [single]$left, [single]811)
            $format.Alignment = [Drawing.StringAlignment]::Far
            $g.DrawString('COMPY ∞', $display, $ink, [single]($width-$left), [single]787, $format)
            $g.DrawString('Guardian of Knowledge', $body, $muted, [single]($width-$left), [single]811, $format)
            $center=[int]($width/2)
            $g.FillPolygon($gold,[Drawing.Point[]]@([Drawing.Point]::new($center,792),
                [Drawing.Point]::new($center+7,799),[Drawing.Point]::new($center,806),[Drawing.Point]::new($center-7,799)))
        }
        $stream = [IO.File]::Open($out,[IO.FileMode]::CreateNew)
        try { $canvas.Save($stream,$encoder,$params) } finally { $stream.Dispose() }
    } finally {
        $params.Dispose(); $format.Dispose(); $body.Dispose(); $display.Dispose(); $edge.Dispose()
        $gold.Dispose(); $muted.Dispose(); $ink.Dispose(); $bg.Dispose(); $g.Dispose(); $canvas.Dispose()
    }
}
try {
    Render-Banner 1440 840 'readme-hero.jpg' $true
    Render-Banner 1280 640 'github-social-preview.jpg' $false
} finally { $art.Dispose() }
