# Offline voice commands. Prints "confidence|command" lines. Audio is never saved.
# With -Wav it reads a file instead of the microphone (for testing).
param([int]$ParentPid = 0, [string]$Wav = "", [double]$FilterWeight = 0)
Add-Type -AssemblyName System.Speech
$culture = New-Object System.Globalization.CultureInfo "en-US"
$engine = New-Object System.Speech.Recognition.SpeechRecognitionEngine $culture
$words = New-Object System.Speech.Recognition.Choices
$words.Add([string[]]@("go up", "fly up", "go down", "go left", "go right", "heal", "heal now",
                       "stop", "stop playing", "pause", "pause game", "resume", "keep going"))
$builder = New-Object System.Speech.Recognition.GrammarBuilder
$builder.Culture = $culture
$builder.Append($words)
$commands = New-Object System.Speech.Recognition.Grammar $builder
$commands.Name = "commands"; $commands.Priority = 10
$engine.LoadGrammar($commands)
# Optional: free dictation as a filter for ordinary talk. Off by default, because in
# tests it also swallowed real commands (24 of 24 heard without it, 15 with it).
$other = New-Object System.Speech.Recognition.DictationGrammar
$other.Name = "other"; $other.Weight = $FilterWeight
if ($FilterWeight -gt 0) { $engine.LoadGrammar($other) }

function Show-Result($r) {
    if ($r -and $r.Grammar.Name -eq "commands") {
        [Console]::Out.WriteLine(("{0:N2}|{1}" -f $r.Confidence, $r.Text))
    } elseif ($r -and $Wav) {
        [Console]::Out.WriteLine(("{0:N2}|(other) {1}" -f $r.Confidence, $r.Text))
    }
    [Console]::Out.Flush()
}

if ($Wav) {
    $engine.SetInputToWaveFile($Wav)
    while ($true) { try { $r = $engine.Recognize() } catch { break }; if (-not $r) { break }; Show-Result $r }
    exit
}
$engine.SetInputToDefaultAudioDevice()
Register-ObjectEvent $engine SpeechRecognized -SourceIdentifier heard | Out-Null
$engine.RecognizeAsync([System.Speech.Recognition.RecognizeMode]::Multiple)
[Console]::Out.WriteLine("1.00|ready"); [Console]::Out.Flush()
# Quit, and release the microphone, as soon as the helper is gone.
while (Get-Process -Id $ParentPid -ErrorAction SilentlyContinue) {
    $ev = Wait-Event -SourceIdentifier heard -Timeout 1
    if ($ev) { Show-Result $ev.SourceEventArgs.Result; Remove-Event -EventIdentifier $ev.EventIdentifier }
}
$engine.RecognizeAsyncCancel(); $engine.Dispose()
