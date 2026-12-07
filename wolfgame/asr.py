"""Speech-to-text using the Windows recognizer (System.Speech) - offline."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import threading
import wave

SAMPLE_RATE = 16000

PS_SCRIPT = r"""
param([string]$WavPath, [int]$MaxSeconds = 12, [string]$Culture = "")
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Speech
$recognizers = [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers()
if ($null -eq $recognizers -or $recognizers.Count -eq 0) {
    Write-Output '{"text":"","error":"no_recognizer"}'
    exit 0
}
$pick = $null
if ($Culture -ne "") {
    foreach ($r in $recognizers) { if ($r.Culture.Name -like ($Culture + "*")) { $pick = $r; break } }
}
if ($null -eq $pick) { $pick = $recognizers[0] }
$rec = New-Object System.Speech.Recognition.SpeechRecognitionEngine -ArgumentList $pick.Id
$rec.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar))
$rec.SetInputToWaveFile($WavPath)
$rec.InitialSilenceTimeout = [TimeSpan]::FromSeconds(3)
$rec.BabbleTimeout = [TimeSpan]::FromSeconds(1)
$rec.EndSilenceTimeout = [TimeSpan]::FromSeconds(0.5)
$rec.EndSilenceTimeoutAmbiguous = [TimeSpan]::FromSeconds(0.7)
$sb = New-Object System.Text.StringBuilder
$deadline = [DateTime]::UtcNow.AddSeconds($MaxSeconds)
while ([DateTime]::UtcNow -lt $deadline) {
    try { $r = $rec.Recognize([TimeSpan]::FromSeconds(1.0)) } catch { break }
    if ($null -eq $r) { break }
    [void]$sb.Append($r.Text)
}
$rec.Dispose()
$obj = @{ text = $sb.ToString(); culture = $pick.Culture.Name }
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Write-Output ($obj | ConvertTo-Json -Compress)
"""

_lock = threading.Lock()
_status: dict = {"checked": False, "ok": False, "culture": ""}


def _powershell() -> str:
    root = os.environ.get("SystemRoot", r"C:\Windows")
    return os.path.join(root, "System32", "WindowsPowerShell", "v1.0", "powershell.exe")


def probe() -> dict:
    """Check whether a recognizer is installed (cached)."""
    if _status["checked"]:
        return dict(_status)
    _status["checked"] = True
    if os.name != "nt" or not os.path.exists(_powershell()):
        return dict(_status)
    try:
        proc = subprocess.run(
            [
                _powershell(),
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                "Add-Type -AssemblyName System.Speech;"
                "[System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers()"
                "|ForEach-Object{$_.Culture.Name}",
            ],
            capture_output=True,
            timeout=20,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        out = proc.stdout.decode("utf-8", "ignore").strip().splitlines()
        out = [line.strip() for line in out if line.strip()]
        if out:
            _status["ok"] = True
            _status["culture"] = out[0]
    except (OSError, subprocess.SubprocessError):
        pass
    return dict(_status)


def record_wav(path: str, seconds: float = 6.0) -> bool:
    try:
        import numpy as np  # noqa: F401
        import sounddevice as sd
    except Exception:  # noqa: BLE001
        return False
    frames = int(SAMPLE_RATE * seconds)
    try:
        data = sd.rec(frames, samplerate=SAMPLE_RATE, channels=1, dtype="int16")
        sd.wait()
    except Exception:  # noqa: BLE001
        return False
    try:
        with wave.open(path, "wb") as fh:
            fh.setnchannels(1)
            fh.setsampwidth(2)
            fh.setframerate(SAMPLE_RATE)
            fh.writeframes(data.tobytes())
        return True
    except OSError:
        return False


def transcribe(path: str, seconds: float = 12.0) -> str:
    if os.name != "nt":
        return ""
    script_dir = tempfile.mkdtemp(prefix="wolfhall_asr_")
    script_path = os.path.join(script_dir, "asr.ps1")
    try:
        with open(script_path, "w", encoding="utf-8-sig") as fh:
            fh.write(PS_SCRIPT)
        culture = _status.get("culture") or ""
        proc = subprocess.run(
            [
                _powershell(),
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                script_path,
                "-WavPath",
                path,
                "-MaxSeconds",
                str(int(seconds)),
                "-Culture",
                culture,
            ],
            capture_output=True,
            timeout=60,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        text = proc.stdout.decode("utf-8", "ignore").strip()
        for line in reversed(text.splitlines()):
            line = line.strip()
            if line.startswith("{"):
                try:
                    payload = json.loads(line)
                except ValueError:
                    continue
                return str(payload.get("text") or "").strip()
        return ""
    except (OSError, subprocess.SubprocessError):
        return ""
    finally:
        try:
            os.remove(script_path)
            os.rmdir(script_dir)
        except OSError:
            pass


def listen(seconds: float = 5.0) -> str:
    """Record then transcribe; returns '' on failure."""
    with _lock:
        tmp = tempfile.mkdtemp(prefix="wolfhall_rec_")
        wav = os.path.join(tmp, "mic.wav")
        try:
            if not record_wav(wav, seconds):
                return ""
            return transcribe(wav)
        finally:
            try:
                os.remove(wav)
                os.rmdir(tmp)
            except OSError:
                pass
