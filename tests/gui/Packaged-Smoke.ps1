param(
    [Parameter(Mandatory = $true)][int]$TargetProcessId,
    [Parameter(Mandatory = $true)][string]$CsvPath,
    [Parameter(Mandatory = $true)][string]$ReportPath,
    [Parameter(Mandatory = $true)][string]$OutputDir
)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public struct RECT {
    public int Left;
    public int Top;
    public int Right;
    public int Bottom;
}
public static class SubwatchNative {
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
    [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr hWnd, int x, int y, int width, int height, bool repaint);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    [DllImport("user32.dll")] public static extern void mouse_event(uint flags, uint dx, uint dy, uint data, UIntPtr extraInfo);
}
"@

$script:Shell = New-Object -ComObject WScript.Shell

function Get-MainWindow {
    param([int]$Id)
    for ($attempt = 0; $attempt -lt 80; $attempt++) {
        $candidates = Get-Process -Name "Subwatch" -ErrorAction SilentlyContinue | Where-Object {
            $_.MainWindowHandle -ne [IntPtr]::Zero
        }
        if ($candidates) {
            $script:GuiProcessId = $candidates[0].Id
            return $candidates[0].MainWindowHandle
        }
        Start-Sleep -Milliseconds 500
    }
    throw "The packaged application did not expose a main window."
}

function Activate-Window {
    param([IntPtr]$Handle)
    $script:Shell.AppActivate($script:GuiProcessId) | Out-Null
    [void][SubwatchNative]::SetForegroundWindow($Handle)
    Start-Sleep -Milliseconds 500
}

function Move-AppWindow {
    param([IntPtr]$Handle, [int]$Width, [int]$Height, [int]$X = 10, [int]$Y = 10)
    if (-not [SubwatchNative]::MoveWindow($Handle, $X, $Y, $Width, $Height, $true)) {
        throw "Unable to resize the application window."
    }
    Start-Sleep -Milliseconds 700
}

function Get-AppRect {
    param([IntPtr]$Handle)
    $rect = New-Object RECT
    if (-not [SubwatchNative]::GetWindowRect($Handle, [ref]$rect)) {
        throw "Unable to read the window rectangle."
    }
    return $rect
}

function Capture-AppWindow {
    param([IntPtr]$Handle, [string]$Name)
    $rect = Get-AppRect $Handle
    $width = $rect.Right - $rect.Left
    $height = $rect.Bottom - $rect.Top
    $screen = [System.Windows.Forms.SystemInformation]::VirtualScreen
    if ($width -lt 320 -or $height -lt 200) {
        throw "Invalid packaged capture dimensions: ${width}x${height}"
    }
    if ($rect.Left -lt $screen.Left -or $rect.Top -lt $screen.Top -or $rect.Right -gt $screen.Right -or $rect.Bottom -gt $screen.Bottom) {
        throw "The packaged window extends beyond the desktop."
    }

    $bitmap = New-Object System.Drawing.Bitmap $width, $height
    $graphics = $null
    try {
        $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
        $graphics.CopyFromScreen($rect.Left, $rect.Top, 0, 0, $bitmap.Size)
        $samples = New-Object 'System.Collections.Generic.HashSet[int]'
        $stepX = [Math]::Max(1, [int]($width / 40))
        $stepY = [Math]::Max(1, [int]($height / 30))
        for ($row = 0; $row -lt $height; $row += $stepY) {
            for ($column = 0; $column -lt $width; $column += $stepX) {
                [void]$samples.Add($bitmap.GetPixel($column, $row).ToArgb())
            }
        }
        if ($samples.Count -lt 8) {
            throw "The packaged capture is blank or uniform."
        }
        $outputPath = Join-Path $OutputDir $Name
        $bitmap.Save($outputPath, [System.Drawing.Imaging.ImageFormat]::Png)
        @{
            width = $width
            height = $height
            sampled_colors = $samples.Count
            synthetic_data = $true
            packaged_application = $true
        } | ConvertTo-Json | Set-Content -Path ([System.IO.Path]::ChangeExtension($outputPath, ".json")) -Encoding UTF8
    }
    finally {
        if ($null -ne $graphics) {
            $graphics.Dispose()
        }
        $bitmap.Dispose()
    }
}

function Send-PathAndEnter {
    param([string]$Path)
    Set-Clipboard -Value $Path
    [System.Windows.Forms.SendKeys]::SendWait("^v")
    Start-Sleep -Milliseconds 300
    [System.Windows.Forms.SendKeys]::SendWait("{ENTER}")
}

New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
$main = Get-MainWindow $TargetProcessId
Move-AppWindow $main 960 700
Activate-Window $main
Capture-AppWindow $main "01-packaged-main.png"

[System.Windows.Forms.SendKeys]::SendWait("^o")
Start-Sleep -Milliseconds 1500
Send-PathAndEnter $CsvPath
Start-Sleep -Milliseconds 3000

$dialog = [SubwatchNative]::GetForegroundWindow()
if ($dialog -eq [IntPtr]::Zero) {
    throw "The import dialog did not become active."
}
Move-AppWindow $dialog 1024 768 0 0
Activate-Window $dialog
Capture-AppWindow $dialog "02-packaged-import-dialog.png"
$dialogRect = Get-AppRect $dialog
[void][SubwatchNative]::SetCursorPos($dialogRect.Right - 95, $dialogRect.Bottom - 32)
[SubwatchNative]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
[SubwatchNative]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 2500
[System.Windows.Forms.SendKeys]::SendWait("{ENTER}")
Start-Sleep -Milliseconds 2500

$main = Get-MainWindow $TargetProcessId
Move-AppWindow $main 960 700
Activate-Window $main
Capture-AppWindow $main "03-packaged-imported.png"
[System.Windows.Forms.SendKeys]::SendWait("^e")
Start-Sleep -Milliseconds 1500
Send-PathAndEnter $ReportPath
Start-Sleep -Milliseconds 3000
Activate-Window $main
Capture-AppWindow $main "04-packaged-exported.png"
[System.Windows.Forms.SendKeys]::SendWait("%{F4}")
Start-Sleep -Milliseconds 1000
