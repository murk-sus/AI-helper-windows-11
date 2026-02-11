$ErrorActionPreference = "Stop"

Write-Host "[AI Helper] Проверка Python..."
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Error "Python не найден. Установите Python 3.10+ и попробуйте снова."
}

if (-not (Test-Path ".venv")) {
    Write-Host "[AI Helper] Создаю виртуальное окружение..."
    python -m venv .venv
}

Write-Host "[AI Helper] Устанавливаю пакеты..."
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -r requirements.txt

Write-Host "[AI Helper] Готово. Запуск: .\.venv\Scripts\python main.py"
