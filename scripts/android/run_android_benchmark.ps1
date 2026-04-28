param(
    [Parameter(Mandatory = $true)]
    [string]$Suffix,

    [int]$CaseCount = 0,
    [string]$DeviceLabel = "oneplus9r",
    [string]$RunName = "sft_v1_schema_forced",
    [string]$QuantLabel = "q4",
    [string]$PackageName = "com.datingassistant.benchmark",
    [string]$ActivityName = "com.datingassistant.benchmark/.MainActivity",
    [string]$RepoRoot = "",
    [string]$AdbPath = "",
    [string]$DeviceSerial = "",
    [string]$RuntimeModeFilter = "",
    [switch]$InstallApk,
    [int]$PollSeconds = 15,
    [int]$MaxPolls = 180,
    [int]$StalePollLimit = 36,
    [int]$MaxTempDeciC = 455,
    [int]$AdbReconnectGracePolls = 8,
    [int]$AdbReconnectPollSeconds = 10,
    [int]$PullRetryCount = 6,
    [int]$PullRetrySeconds = 5
)

$ErrorActionPreference = "Stop"

function Get-AdbState {
    $previousErrorActionPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = "SilentlyContinue"
        $state = ((& $AdbPath @AdbArgsPrefix get-state 2>$null) | Out-String).Trim()
        if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($state)) {
            return "unavailable"
        }
        return $state
    } catch {
        return "unavailable"
    } finally {
        $ErrorActionPreference = $previousErrorActionPreference
    }
}

function Wait-AdbDevice {
    param(
        [int]$Attempts = $PullRetryCount,
        [int]$SleepSeconds = $PullRetrySeconds
    )
    for ($attempt = 1; $attempt -le $Attempts; $attempt++) {
        $state = Get-AdbState
        if ($state -eq "device") {
            return $true
        }
        Write-Warning "adb not ready attempt=$attempt/$Attempts state=$state"
        Start-Sleep -Seconds $SleepSeconds
    }
    return $false
}

function Read-JsonOrNull {
    param([string]$Path)
    if (-not (Test-Path $Path)) {
        return $null
    }
    try {
        return Get-Content -Path $Path -Raw | ConvertFrom-Json
    } catch {
        return $null
    }
}

function Pull-AdbFileWithRetry {
    param(
        [string]$RemotePath,
        [string]$LocalPath,
        [switch]$Optional
    )
    for ($attempt = 1; $attempt -le $PullRetryCount; $attempt++) {
        if (Wait-AdbDevice -Attempts 1 -SleepSeconds 0) {
            & $AdbPath @AdbArgsPrefix pull $RemotePath $LocalPath *> $null
            if (Test-Path $LocalPath) {
                return $true
            }
        }
        Start-Sleep -Seconds $PullRetrySeconds
    }
    if (-not $Optional) {
        Write-Warning "failed to pull $RemotePath to $LocalPath"
    }
    return $false
}

function Push-AdbFileWithRetry {
    param(
        [string]$LocalPath,
        [string]$RemotePath
    )
    for ($attempt = 1; $attempt -le $PullRetryCount; $attempt++) {
        if (Wait-AdbDevice -Attempts 1 -SleepSeconds 0) {
            & $AdbPath @AdbArgsPrefix push $LocalPath $RemotePath | Write-Host
            if ($LASTEXITCODE -eq 0) {
                return $true
            }
        }
        Start-Sleep -Seconds $PullRetrySeconds
    }
    Write-Warning "failed to push $LocalPath to $RemotePath"
    return $false
}

function Invoke-AdbShellWithRetry {
    param([string]$Command)
    for ($attempt = 1; $attempt -le $PullRetryCount; $attempt++) {
        if (Wait-AdbDevice -Attempts 1 -SleepSeconds 0) {
            & $AdbPath @AdbArgsPrefix shell $Command | Out-Null
            if ($LASTEXITCODE -eq 0) {
                return $true
            }
        }
        Start-Sleep -Seconds $PullRetrySeconds
    }
    Write-Warning "failed adb shell command: $Command"
    return $false
}

function Write-LogcatWithRetry {
    param([string]$DestinationPath)
    for ($attempt = 1; $attempt -le $PullRetryCount; $attempt++) {
        if (Wait-AdbDevice -Attempts 1 -SleepSeconds 0) {
            $logcatOutput = & $AdbPath @AdbArgsPrefix logcat -d -v time 2>$null
            if ($LASTEXITCODE -eq 0) {
                $logcatOutput | Out-File -FilePath $DestinationPath -Encoding utf8
                return $true
            }
        }
        Start-Sleep -Seconds $PullRetrySeconds
    }
    Write-Warning "failed to capture logcat to $DestinationPath"
    return $false
}

function Get-CrashPatterns {
    param([string]$LogcatPath)
    if (-not (Test-Path $LogcatPath)) {
        return @()
    }
    $patterns = @(
        "Fatal signal",
        "SIGABRT",
        "SIGSEGV",
        "FATAL EXCEPTION",
        "libomp\.so",
        "ggml_vec_dot",
        "SuspendAll timeout"
    )
    $found = @()
    foreach ($pattern in $patterns) {
        if (Select-String -Path $LogcatPath -Pattern $pattern -Quiet) {
            $found += $pattern
        }
    }
    return $found
}

if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
    $RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
}
if ([string]::IsNullOrWhiteSpace($AdbPath)) {
    $AdbPath = Join-Path $env:LOCALAPPDATA "Android\Sdk\platform-tools\adb.exe"
}
if (-not (Test-Path $AdbPath)) {
    throw "adb not found at $AdbPath"
}
$AdbArgsPrefix = @()
if (-not [string]::IsNullOrWhiteSpace($DeviceSerial)) {
    $AdbArgsPrefix = @("-s", $DeviceSerial)
}

$runDir = Join-Path $RepoRoot "runs\training\$RunName"
$fullPack = Join-Path $runDir "android_benchmark_requests.jsonl"
$apk = Join-Path $RepoRoot "android_runtime\app\build\outputs\apk\debug\app-debug.apk"
$remoteDir = "/sdcard/Android/data/$PackageName/files/benchmark"

if (-not (Test-Path $fullPack)) {
    throw "Benchmark pack not found: $fullPack"
}

$requestArtifact = Join-Path $runDir "android_benchmark_requests_$Suffix.jsonl"
if ($CaseCount -gt 0 -or -not [string]::IsNullOrWhiteSpace($RuntimeModeFilter)) {
    $selectedLines = New-Object System.Collections.Generic.List[string]
    foreach ($line in Get-Content -Path $fullPack) {
        if ([string]::IsNullOrWhiteSpace($line)) {
            continue
        }
        if (-not [string]::IsNullOrWhiteSpace($RuntimeModeFilter)) {
            try {
                $request = $line | ConvertFrom-Json
            } catch {
                continue
            }
            if ($request.runtime_mode -ne $RuntimeModeFilter) {
                continue
            }
        }
        $selectedLines.Add($line)
        if ($CaseCount -gt 0 -and $selectedLines.Count -ge $CaseCount) {
            break
        }
    }
    if ($selectedLines.Count -eq 0) {
        throw "No benchmark requests matched CaseCount=$CaseCount RuntimeModeFilter='$RuntimeModeFilter'"
    }
    $selectedLines | Set-Content -Path $requestArtifact -Encoding utf8
} else {
    Copy-Item -LiteralPath $fullPack -Destination $requestArtifact -Force
}

$artifactPrefix = "${DeviceLabel}_${RunName}_${QuantLabel}_${Suffix}"
$sessionArtifact = Join-Path $runDir "benchmark_session_$artifactPrefix.json"
$hostProgressArtifact = Join-Path $runDir "benchmark_progress_$artifactPrefix.json"
$deviceProgressArtifact = Join-Path $runDir "benchmark_progress_device_$artifactPrefix.json"
$logcatArtifact = Join-Path $runDir "benchmark_logcat_$artifactPrefix.txt"
$runSummaryArtifact = Join-Path $runDir "benchmark_run_summary_$artifactPrefix.json"

$tmpSession = Join-Path $env:TEMP "benchmark_session_$Suffix.json"
$tmpDeviceProgress = Join-Path $env:TEMP "benchmark_progress_device_$Suffix.json"

foreach ($path in @($sessionArtifact, $hostProgressArtifact, $deviceProgressArtifact, $logcatArtifact, $runSummaryArtifact, $tmpSession, $tmpDeviceProgress)) {
    if (Test-Path $path) {
        Remove-Item -LiteralPath $path -Force
    }
}

if ($InstallApk) {
    if (-not (Test-Path $apk)) {
        throw "APK not found: $apk"
    }
    & $AdbPath @AdbArgsPrefix install -r $apk | Write-Host
}

if (-not (Wait-AdbDevice -Attempts $PullRetryCount -SleepSeconds $PullRetrySeconds)) {
    throw "adb device is not available before benchmark start"
}

Invoke-AdbShellWithRetry "am force-stop $PackageName" | Out-Null
Invoke-AdbShellWithRetry "mkdir -p $remoteDir" | Out-Null
Invoke-AdbShellWithRetry "rm -f $remoteDir/benchmark_autorun.flag $remoteDir/benchmark_session_latest.json $remoteDir/benchmark_progress_latest.json" | Out-Null
Push-AdbFileWithRetry $requestArtifact "$remoteDir/android_benchmark_requests.jsonl" | Out-Null
Invoke-AdbShellWithRetry "echo run > $remoteDir/benchmark_autorun.flag" | Out-Null
& $AdbPath @AdbArgsPrefix logcat -c | Out-Null
& $AdbPath @AdbArgsPrefix shell am start -n $ActivityName | Write-Host

$hostProgress = @()
$lastProgressKey = ""
$stalePolls = 0
$stopReason = "max_polls"
$consecutiveAdbUnavailablePolls = 0
$adbUnavailableEvents = 0

for ($poll = 1; $poll -le $MaxPolls; $poll++) {
    $adbState = Get-AdbState
    if ($adbState -ne "device") {
        $consecutiveAdbUnavailablePolls++
        $adbUnavailableEvents++
        $cachedSession = Read-JsonOrNull $tmpSession
        $hostProgress += [pscustomobject]@{
            poll = $poll
            pid_active = $false
            pid = ""
            session_present = Test-Path $tmpSession
            in_progress = if ($cachedSession) { $cachedSession.in_progress } else { $null }
            completed_cases = if ($cachedSession) { $cachedSession.completed_cases } else { $null }
            total_cases = if ($cachedSession) { $cachedSession.total_cases } else { $null }
            current_case_id = if ($cachedSession) { $cachedSession.current_case_id } else { $null }
            current_runtime_mode = if ($cachedSession) { $cachedSession.current_runtime_mode } else { $null }
            cases_count = if ($cachedSession -and $cachedSession.cases) { @($cachedSession.cases).Count } else { 0 }
            updated = if ($cachedSession) { $cachedSession.progress_updated_at_epoch_ms } else { $null }
            temperature_deci_c = $null
            battery_level = $null
            adb_state = $adbState
        }
        Write-Host "poll=$poll adb_state=$adbState reconnect=$consecutiveAdbUnavailablePolls/$AdbReconnectGracePolls"
        if ($consecutiveAdbUnavailablePolls -ge $AdbReconnectGracePolls) {
            $stopReason = "adb_unavailable_timeout"
            break
        }
        Start-Sleep -Seconds $AdbReconnectPollSeconds
        continue
    }

    $consecutiveAdbUnavailablePolls = 0
    $appPidRaw = & $AdbPath @AdbArgsPrefix shell pidof $PackageName
    $appPid = (($appPidRaw | Out-String).Trim())
    & $AdbPath @AdbArgsPrefix pull "$remoteDir/benchmark_session_latest.json" $tmpSession *> $null
    $sessionPresent = Test-Path $tmpSession
    $session = Read-JsonOrNull $tmpSession

    $batteryLines = & $AdbPath @AdbArgsPrefix shell dumpsys battery
    $tempLine = $batteryLines | Select-String -Pattern "temperature" | Select-Object -First 1
    $levelLine = $batteryLines | Select-String -Pattern "level" | Select-Object -First 1
    $tempDeciC = if ($tempLine) { [int](($tempLine.ToString()) -replace "[^0-9]", "") } else { $null }
    $level = if ($levelLine) { [int](($levelLine.ToString()) -replace "[^0-9]", "") } else { $null }

    $completedCases = if ($session) { $session.completed_cases } else { $null }
    $totalCases = if ($session) { $session.total_cases } else { $null }
    $currentCaseId = if ($session) { $session.current_case_id } else { $null }
    $currentRuntimeMode = if ($session) { $session.current_runtime_mode } else { $null }
    $inProgress = if ($session) { $session.in_progress } else { $null }
    $casesCount = if ($session -and $session.cases) { @($session.cases).Count } else { 0 }
    $updated = if ($session) { $session.progress_updated_at_epoch_ms } else { $null }

    $hostProgress += [pscustomobject]@{
        poll = $poll
        pid_active = -not [string]::IsNullOrWhiteSpace($appPid)
        pid = $appPid
        session_present = $sessionPresent
        in_progress = $inProgress
        completed_cases = $completedCases
        total_cases = $totalCases
        current_case_id = $currentCaseId
        current_runtime_mode = $currentRuntimeMode
        cases_count = $casesCount
        updated = $updated
        temperature_deci_c = $tempDeciC
        battery_level = $level
        adb_state = $adbState
    }

    $progressKey = "$completedCases/$totalCases|$currentCaseId|$casesCount|$appPid"
    if ($progressKey -eq $lastProgressKey) {
        $stalePolls++
    } else {
        $stalePolls = 0
        $lastProgressKey = $progressKey
    }

    Write-Host "poll=$poll appPid=$appPid completed=$completedCases/$totalCases current=$currentCaseId cases=$casesCount temp_dC=$tempDeciC level=$level"

    if ($session -and $completedCases -eq $totalCases -and -not $inProgress) {
        $stopReason = "completed"
        break
    }
    if ($sessionPresent -and [string]::IsNullOrWhiteSpace($appPid)) {
        $stopReason = "process_dead"
        break
    }
    if ($tempDeciC -and $tempDeciC -ge $MaxTempDeciC) {
        $stopReason = "temp_high"
        break
    }
    if ($sessionPresent -and $stalePolls -ge $StalePollLimit) {
        $stopReason = "stale_progress"
        break
    }
    Start-Sleep -Seconds $PollSeconds
}

$hostProgress | ConvertTo-Json -Depth 10 | Set-Content -Path $hostProgressArtifact -Encoding utf8

$sessionPulled = Pull-AdbFileWithRetry "$remoteDir/benchmark_session_latest.json" $sessionArtifact
if ((-not $sessionPulled) -and (Test-Path $tmpSession)) {
    Copy-Item -LiteralPath $tmpSession -Destination $sessionArtifact -Force
    Write-Warning "using cached local session copy: $tmpSession"
}

Pull-AdbFileWithRetry "$remoteDir/benchmark_progress_latest.json" $deviceProgressArtifact -Optional | Out-Null
if (-not (Test-Path $deviceProgressArtifact)) {
    Write-Warning "Device progress file was not pulled: $deviceProgressArtifact"
}

Write-LogcatWithRetry $logcatArtifact | Out-Null

if (Wait-AdbDevice -Attempts $PullRetryCount -SleepSeconds $PullRetrySeconds) {
    Invoke-AdbShellWithRetry "am force-stop $PackageName" | Out-Null
    Invoke-AdbShellWithRetry "rm -f $remoteDir/benchmark_autorun.flag" | Out-Null
    Push-AdbFileWithRetry $fullPack "$remoteDir/android_benchmark_requests.jsonl" | Out-Null
} else {
    Write-Warning "adb unavailable during cleanup; app may still be running and full pack may not be restored"
}

$finalSession = Read-JsonOrNull $sessionArtifact
$crashPatternsFound = Get-CrashPatterns $logcatArtifact
$tempSamples = @($hostProgress | Where-Object { $null -ne $_.temperature_deci_c } | Select-Object -ExpandProperty temperature_deci_c)
$maxTemperatureDeciC = if ($tempSamples.Count -gt 0) { ($tempSamples | Measure-Object -Maximum).Maximum } else { $null }
$pass1TimeoutCases = if ($finalSession -and $finalSession.cases) { @($finalSession.cases | Where-Object { $_.stage_used -eq "pass1_timeout" }).Count } else { $null }
$pass2TimeoutCases = if ($finalSession -and $finalSession.cases) { @($finalSession.cases | Where-Object { $_.stage_used -eq "pass2_timeout" }).Count } else { $null }

$runSummary = [pscustomobject]@{
    stop_reason = $stopReason
    completed_cases = if ($finalSession) { $finalSession.completed_cases } else { $null }
    total_cases = if ($finalSession) { $finalSession.total_cases } else { $null }
    parse_pass_rate = if ($finalSession -and $finalSession.aggregate) { $finalSession.aggregate.parse_pass_rate } else { $null }
    pass1_timeout_cases = $pass1TimeoutCases
    pass2_timeout_cases = $pass2TimeoutCases
    crash_patterns_found = $crashPatternsFound
    adb_unavailable_events = $adbUnavailableEvents
    max_temperature_deci_c = $maxTemperatureDeciC
    artifact_paths = [pscustomobject]@{
        request_pack = $requestArtifact
        session = $sessionArtifact
        host_progress = $hostProgressArtifact
        device_progress = $deviceProgressArtifact
        logcat = $logcatArtifact
        run_summary = $runSummaryArtifact
    }
}
$runSummary | ConvertTo-Json -Depth 10 | Set-Content -Path $runSummaryArtifact -Encoding utf8

Write-Host "stop_reason=$stopReason"
Write-Host "session=$sessionArtifact"
Write-Host "host_progress=$hostProgressArtifact"
Write-Host "device_progress=$deviceProgressArtifact"
Write-Host "logcat=$logcatArtifact"
Write-Host "run_summary=$runSummaryArtifact"
