param(
    [string]$PythonPath = "C:\Users\tlsrl_5m\AppData\Local\Programs\Python\Python312\python.exe",
    [string]$ProjectRoot = "C:\Users\tlsrl_5m\Desktop\autoyoutube"
)

Set-Location $ProjectRoot
$env:PYTHONPATH = Join-Path $ProjectRoot "src"
& $PythonPath -m autoyoutube run --upload

