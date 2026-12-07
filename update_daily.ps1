param(
    [string]$Keyword = "",
    [string]$Location = ""
)

$projectDir = $PSScriptRoot
function Test-MySqlPort {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $result = $client.BeginConnect('127.0.0.1', 3307, $null, $null)
        if (-not $result.AsyncWaitHandle.WaitOne(500)) { return $false }
        $client.EndConnect($result)
        return $true
    } catch {
        return $false
    } finally {
        $client.Close()
    }
}

$mysqlReady = Test-MySqlPort
if (-not $mysqlReady) {
    Start-Process -FilePath 'C:\xampp\mysql\bin\mysqld.exe' `
        -ArgumentList '--defaults-file=C:\xampp\mysql\bin\my.ini', '--standalone' `
        -WorkingDirectory 'C:\xampp' -WindowStyle Hidden
    for ($attempt = 0; $attempt -lt 15; $attempt++) {
        Start-Sleep -Seconds 1
        $mysqlReady = Test-MySqlPort
        if ($mysqlReady) { break }
    }
    if (-not $mysqlReady) {
        Write-Error 'XAMPP MariaDB did not start on port 3307.'
        exit 1
    }
}

$arguments = @(
    "$projectDir\job_hunter.py", "collect", "--new-output", "$projectDir\new_jobs.csv"
)
if ($Keyword) { $arguments += @("--keyword", $Keyword) }
if ($Location) { $arguments += @("--location", $Location) }

& "$projectDir\.venv\Scripts\python.exe" @arguments
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
