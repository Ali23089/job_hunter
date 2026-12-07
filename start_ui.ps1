$projectDir = $PSScriptRoot
$pythonExe = Join-Path $projectDir '.venv\Scripts\python.exe'
$dashboard = Join-Path $projectDir 'dashboard.py'
$url = 'http://127.0.0.1:8765/'

if (-not (Test-Path -LiteralPath $pythonExe)) {
    Write-Error 'Project Python environment is missing. See README.md setup instructions.'
    exit 1
}

function Test-Port([int]$Port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $result = $client.BeginConnect('127.0.0.1', $Port, $null, $null)
        if (-not $result.AsyncWaitHandle.WaitOne(500)) { return $false }
        $client.EndConnect($result)
        return $true
    } catch {
        return $false
    } finally {
        $client.Close()
    }
}

if (-not (Test-Port 3307)) {
    Start-Process -FilePath 'C:\xampp\mysql\bin\mysqld.exe' `
        -ArgumentList '--defaults-file=C:\xampp\mysql\bin\my.ini', '--standalone' `
        -WorkingDirectory 'C:\xampp' -WindowStyle Hidden
    for ($attempt = 0; $attempt -lt 15 -and -not (Test-Port 3307); $attempt++) {
        Start-Sleep -Seconds 1
    }
    if (-not (Test-Port 3307)) {
        Write-Error 'XAMPP MySQL did not start on port 3307.'
        exit 1
    }
}

if (-not (Test-Port 8765)) {
    Start-Process -FilePath $pythonExe -ArgumentList @($dashboard, '--port', '8765') `
        -WorkingDirectory $projectDir -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $projectDir 'ui_server.log') `
        -RedirectStandardError (Join-Path $projectDir 'ui_server_error.log')
}

for ($attempt = 0; $attempt -lt 15; $attempt++) {
    try {
        $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -eq 200 -and $response.Content -match 'Job Hunter') {
            Write-Output "UI ready: $url"
            exit 0
        }
    } catch { }
    Start-Sleep -Seconds 1
}

Write-Error "UI did not start. Check ui_server_error.log or whether port 8765 is already in use."
exit 1
