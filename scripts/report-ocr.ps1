# Read a user-selected image from stdin. No paths, clipboard access or network calls.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Globalization.Language, Windows.Globalization, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Foundation, ContentType=WindowsRuntime]
$taskMethod = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
  $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and
  $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation'+[char]96+'1'
} | Select-Object -First 1
function Read-AsyncResult($Operation, [Type] $ResultType) {
  $task = $taskMethod.MakeGenericMethod($ResultType).Invoke($null, @($Operation))
  return $task.GetAwaiter().GetResult()
}
$eng = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new('en-US'))
if (!$eng) { $eng = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages() }
if (!$eng) { throw 'Windows OCR unavailable' }
$bytes = [Convert]::FromBase64String([Console]::In.ReadToEnd())
$stream = [Windows.Storage.Streams.InMemoryRandomAccessStream]::new()
$writer = [Windows.Storage.Streams.DataWriter]::new($stream)
$writer.WriteBytes($bytes)
$null = Read-AsyncResult $writer.StoreAsync() ([uint32])
$null = $writer.DetachStream()
$stream.Seek(0)
$decoder = Read-AsyncResult ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
if ([long]$decoder.PixelWidth * $decoder.PixelHeight -gt 36000000) {throw 'Image too large'}
$bitmap = Read-AsyncResult ($decoder.GetSoftwareBitmapAsync([Windows.Graphics.Imaging.BitmapPixelFormat]::Bgra8,[Windows.Graphics.Imaging.BitmapAlphaMode]::Premultiplied)) ([Windows.Graphics.Imaging.SoftwareBitmap])
$result = Read-AsyncResult ($eng.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
function Get-OcrRows($Recognition) {
  foreach ($line in $Recognition.Lines) {
    $words = @($line.Words)
    $x = [int]@($words[0].BoundingRect.X)[0]
    $end = [int]@($words[-1].BoundingRect.X)[0] + [int]@($words[-1].BoundingRect.Width)[0]
    [pscustomobject]@{x=$x;y=[int]@($words[0].BoundingRect.Y)[0];w=($end-$x);t=($words.Text -join ' ')}
  }
}
$rows = @(Get-OcrRows $result)
$anchor = $rows | Where-Object { $_.t -match 'Possible A.I? text detected' } | Select-Object -First 1
if ($anchor -and $anchor.w -gt 60 -and $bitmap.PixelHeight -lt 4500) {
  $crop = [Windows.Graphics.Imaging.BitmapBounds]::new()
  $crop.X = [uint32][Math]::Max(0, [int]$anchor.x - 14)
  $crop.Y = 0
  $crop.Width = [uint32][Math]::Min([int]$bitmap.PixelWidth - [int]$crop.X, [int]($anchor.w * 3.3))
  $crop.Height = $bitmap.PixelHeight
  $transform = [Windows.Graphics.Imaging.BitmapTransform]::new()
  $transform.ScaledWidth = $bitmap.PixelWidth * 2
  $transform.ScaledHeight = $bitmap.PixelHeight * 2
  $crop.X *= 2
  $crop.Width *= 2
  $crop.Height *= 2
  $transform.Bounds = $crop
  $scaled = Read-AsyncResult ($decoder.GetSoftwareBitmapAsync([Windows.Graphics.Imaging.BitmapPixelFormat]::Bgra8,[Windows.Graphics.Imaging.BitmapAlphaMode]::Premultiplied,$transform,[Windows.Graphics.Imaging.ExifOrientationMode]::IgnoreExifOrientation,[Windows.Graphics.Imaging.ColorManagementMode]::DoNotColorManage)) ([Windows.Graphics.Imaging.SoftwareBitmap])
  $more = Read-AsyncResult ($eng.RecognizeAsync($scaled)) ([Windows.Media.Ocr.OcrResult])
  $detail = @(Get-OcrRows $more)
  $scaled.Dispose()
  # A second reading of small type helps distinguish similar digits.
  $crop.X = [uint32]($crop.X / 2 * 3)
  $crop.Width = [uint32]($crop.Width / 2 * 3)
  $crop.Y = [uint32]([Math]::Max(0, [int]$anchor.y - [int]($anchor.w * 0.75)) * 3)
  $crop.Height = [uint32][Math]::Min(($bitmap.PixelHeight * 3 - [int]$crop.Y), [int]($anchor.w * 3))
  $transform.ScaledWidth = $bitmap.PixelWidth * 3
  $transform.ScaledHeight = $bitmap.PixelHeight * 3
  $transform.Bounds = $crop
  $transform.InterpolationMode = [Windows.Graphics.Imaging.BitmapInterpolationMode]::Cubic
  $large = Read-AsyncResult ($decoder.GetSoftwareBitmapAsync([Windows.Graphics.Imaging.BitmapPixelFormat]::Bgra8,[Windows.Graphics.Imaging.BitmapAlphaMode]::Premultiplied,$transform,[Windows.Graphics.Imaging.ExifOrientationMode]::IgnoreExifOrientation,[Windows.Graphics.Imaging.ColorManagementMode]::DoNotColorManage)) ([Windows.Graphics.Imaging.SoftwareBitmap])
  $smallType = Read-AsyncResult ($eng.RecognizeAsync($large)) ([Windows.Media.Ocr.OcrResult])
  $summary = @(Get-OcrRows $smallType)
  $large.Dispose()
}
[pscustomobject]@{lines=$rows;detail=$detail;summary=$summary} | ConvertTo-Json -Compress -Depth 4
$bitmap.Dispose()
$stream.Dispose()
