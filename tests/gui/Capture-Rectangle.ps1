param(
    [Parameter(Mandatory = $true)][int]$X,
    [Parameter(Mandatory = $true)][int]$Y,
    [Parameter(Mandatory = $true)][int]$Width,
    [Parameter(Mandatory = $true)][int]$Height,
    [Parameter(Mandatory = $true)][string]$OutputPath,
    [Parameter(Mandatory = $true)][string]$MetadataPath
)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms

if ($Width -lt 320 -or $Height -lt 200) {
    throw "Invalid capture rectangle: ${Width}x${Height}"
}

$bitmap = New-Object System.Drawing.Bitmap $Width, $Height
$graphics = $null
try {
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.CopyFromScreen($X, $Y, 0, 0, $bitmap.Size)

    $samples = New-Object 'System.Collections.Generic.HashSet[int]'
    $stepX = [Math]::Max(1, [int]($Width / 40))
    $stepY = [Math]::Max(1, [int]($Height / 30))
    for ($row = 0; $row -lt $Height; $row += $stepY) {
        for ($column = 0; $column -lt $Width; $column += $stepX) {
            [void]$samples.Add($bitmap.GetPixel($column, $row).ToArgb())
        }
    }
    if ($samples.Count -lt 8) {
        throw "Capture appears blank or uniform (only $($samples.Count) sampled colors)."
    }

    $directory = Split-Path -Parent $OutputPath
    [System.IO.Directory]::CreateDirectory($directory) | Out-Null
    $bitmap.Save($OutputPath, [System.Drawing.Imaging.ImageFormat]::Png)
    @{
        width = $Width
        height = $Height
        sampled_colors = $samples.Count
        screen_bounds = [System.Windows.Forms.SystemInformation]::VirtualScreen.ToString()
        synthetic_data = $true
    } | ConvertTo-Json | Set-Content -Path $MetadataPath -Encoding UTF8
}
finally {
    if ($null -ne $graphics) {
        $graphics.Dispose()
    }
    $bitmap.Dispose()
}
