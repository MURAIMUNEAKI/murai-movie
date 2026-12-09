param(
    [string]$ScriptFile = 'script.json',
    [double]$SpeakingRate = 1.14,
    [string]$VoiceName = 'Microsoft Ichiro',
    [string[]]$SceneIds = @()
)
$ErrorActionPreference = 'Stop'
if ($SpeakingRate -lt 0.5 -or $SpeakingRate -gt 2) { throw 'SpeakingRate must be between 0.5 and 2.' }
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$synth = [Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows.Media.SpeechSynthesis, ContentType=WindowsRuntime]::new()
$voice = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices | Where-Object DisplayName -eq $VoiceName | Select-Object -First 1
if ($null -eq $voice) { $synth.Dispose(); throw "Required voice is not installed: $VoiceName" }
$synth.Voice = $voice
$synth.Options.SpeakingRate = $SpeakingRate
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
$scriptPath = if ([IO.Path]::IsPathRooted($ScriptFile)) { $ScriptFile } else { Join-Path $PSScriptRoot $ScriptFile }
$scenes = [IO.File]::ReadAllText($scriptPath) | ConvertFrom-Json
$output = Join-Path $PSScriptRoot 'public/narration'
[IO.Directory]::CreateDirectory($output) | Out-Null
$clips = 0
try {
    foreach ($scene in $scenes) {
        if ($scene.id -notmatch '^[A-Za-z0-9_-]+$') { throw "Unsafe scene id: $($scene.id)" }
        if ($SceneIds.Count -gt 0 -and $scene.id -notin $SceneIds) { continue }
        $index = 0
        foreach ($line in $scene.lines) {
            $text = if ($line.speak) { [string]$line.speak } else { [string]$line.text }
            if ([string]::IsNullOrWhiteSpace($text)) { throw "Empty narration: $($scene.id)-$index" }
            $operation = $synth.SynthesizeTextToStreamAsync($text)
            $task = $asTask.MakeGenericMethod([Windows.Media.SpeechSynthesis.SpeechSynthesisStream, Windows.Media.SpeechSynthesis, ContentType=WindowsRuntime]).Invoke($null, @($operation))
            $task.Wait()
            $speechStream = $task.Result
            $reader = [Windows.Storage.Streams.DataReader, Windows.Storage.Streams, ContentType=WindowsRuntime]::new($speechStream.GetInputStreamAt(0))
            try {
                $load = $asTask.MakeGenericMethod([uint32]).Invoke($null, @($reader.LoadAsync([uint32]$speechStream.Size)))
                $load.Wait()
                $bytes = New-Object byte[] $speechStream.Size
                $reader.ReadBytes($bytes)
                [IO.File]::WriteAllBytes((Join-Path $output ($scene.id + '-' + $index + '.wav')), $bytes)
            } finally { $reader.Dispose(); $speechStream.Dispose() }
            $index++
            $clips++
        }
        Write-Output ('Narration ready: ' + $scene.id + ' (' + $index + ' clips)')
    }
} finally { $synth.Dispose() }
[IO.File]::WriteAllText((Join-Path $output 'voice-settings.json'), (@{ voice=$VoiceName; speakingRate=$SpeakingRate; synthesis='Windows.Media.SpeechSynthesis'; clipsGenerated=$clips } | ConvertTo-Json))
Write-Output ('Voice: ' + $VoiceName + '; rate: ' + $SpeakingRate + '; clips: ' + $clips)
