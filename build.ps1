$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
.\.venv\Scripts\python.exe -m PyInstaller --windowed --onedir --add-data "art:art" --name Eva --collect-all faster_whisper --collect-all ctranslate2 --collect-all av --collect-all pyttsx3 --collect-all huggingface_hub --copy-metadata huggingface-hub --copy-metadata tqdm --copy-metadata tokenizers --log-level WARN main.py
exit $LASTEXITCODE
