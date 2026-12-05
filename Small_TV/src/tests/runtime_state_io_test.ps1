#Requires -Version 7.5
<# Exercise the rename/probe race with real Windows reader handles. #>
[CmdletBinding()]
param(
    [string]$ModulePath = (Join-Path $PSScriptRoot '../tools/runtime_state_io.psm1'),
    [Parameter(Mandatory)][string]$OutputDirectory
)
$ErrorActionPreference = 'Stop'
if (!$IsWindows) {throw 'Windows filesystem semantics required.'}
if (Test-Path -LiteralPath $OutputDirectory) {throw 'Use a new evidence directory.'}
New-Item -ItemType Directory -Path $OutputDirectory | Out-Null
$OutputDirectory = [IO.Path]::GetFullPath($OutputDirectory)
Import-Module $ModulePath -Force
$module = Get-Module runtime_state_io
Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
public static class RuntimeStateReader {
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    private static extern IntPtr CreateFileW(string name, uint access, uint share,
        IntPtr security, uint mode, uint flags, IntPtr template);
    [DllImport("kernel32.dll")] public static extern bool CloseHandle(IntPtr handle);
    public static IntPtr Open(string path) {
        var handle=CreateFileW(path, 0x80000000, 3, IntPtr.Zero, 3, 0, IntPtr.Zero);
        if (handle == new IntPtr(-1)) throw new Win32Exception();
        return handle;
    }
}
'@
$target = Join-Path $OutputDirectory 'supervisor.json'
$original = '{"generation":0}'
[IO.File]::WriteAllText($target, $original)
$state = @{generation=1; deferred_state_writes=0}
$checks = [ordered]@{}
try {
    & $module {
        param($path)
        $script:originalProbe = (Get-Command Get-SmallTvRuntimeStateSharingError).ScriptBlock
        $script:raceTarget = $path
        $script:raceReader = [RuntimeStateReader]::Open($path)
        $script:raceProbes = 0
        function script:Get-SmallTvRuntimeStateSharingError([string]$Temporary, [string]$Target) {
            # The real rename failed. Release its reader before the real probe,
            # then install another reader before the caller could retry rename.
            [void][RuntimeStateReader]::CloseHandle($script:raceReader)
            $script:raceReader = [IntPtr]::Zero
            $code = & $script:originalProbe $Temporary $Target
            if ($code -ne 0) {throw "Unlocked paths rejected by actual access probe: $code"}
            $script:raceProbes++
            if ($script:raceProbes -eq 1) {$script:raceReader = [RuntimeStateReader]::Open($script:raceTarget)}
            return $code
        }
    } $target
    Write-SmallTvRuntimeState $state $OutputDirectory
    if ($state.deferred_state_writes -ne 1 -or [IO.File]::ReadAllText($target) -cne $original) {
        throw 'First rename race lost the old state or was not deferred.'
    }
    Write-SmallTvRuntimeState $state $OutputDirectory
    if ($state.deferred_state_writes -ne 2 -or [IO.File]::ReadAllText($target) -cne $original) {
        throw 'Repeated rename race lost the old state or was not deferred.'
    }
    $probes = & $module {$script:raceProbes}
    if ($probes -ne 2) {throw 'The actual ACCESS_DENIED/probe race was not exercised.'}
    & $module {Set-Item Function:script:Get-SmallTvRuntimeStateSharingError $script:originalProbe}
    Write-SmallTvRuntimeState $state $OutputDirectory
    $saved = [IO.File]::ReadAllText($target) | ConvertFrom-Json
    if ($saved.generation -ne 1 -or $saved.deferred_state_writes -ne 2) {throw 'Next heartbeat did not save state.'}
    $checks.repeated_reader_race_preserves_old_json = $true
    $checks.eventual_heartbeat_writes_new_json = $true

    [IO.File]::SetAttributes($target, [IO.FileAttributes]::ReadOnly)
    $rejected = $false
    try {Write-SmallTvRuntimeState $state $OutputDirectory} catch {$rejected = $true}
    if (!$rejected -or $state.deferred_state_writes -ne 2) {throw 'Read-only denial was deferred.'}
    $checks.readonly_denial_is_fatal = $true
    [IO.File]::SetAttributes($target, [IO.FileAttributes]::Normal)

    $reader = [RuntimeStateReader]::Open($target)
    try {
        $rejected = $false
        try {Write-SmallTvRuntimeState $state $OutputDirectory -Final} catch {$rejected = $true}
        if (!$rejected -or $state.deferred_state_writes -ne 2) {throw 'Final state was falsely accepted or deferred.'}
        $checks.blocked_final_state_is_fatal = $true
    } finally {[void][RuntimeStateReader]::CloseHandle($reader)}
    Write-SmallTvRuntimeState $state $OutputDirectory -Final
    $checks.unblocked_final_state_is_written = $true
} finally {
    & $module {
        if ($script:raceReader -ne [IntPtr]::Zero) {[void][RuntimeStateReader]::CloseHandle($script:raceReader)}
        Set-Item Function:script:Get-SmallTvRuntimeStateSharingError $script:originalProbe
    }
    [IO.File]::SetAttributes($target, [IO.FileAttributes]::Normal)
}
$result = @{passed=$true; checks=$checks; deferred_state_writes=$state.deferred_state_writes;
    scope='Real Windows reader race, read-only denial and final-state durability; no firmware or QEMU.'}
[IO.File]::WriteAllText((Join-Path $OutputDirectory 'report.json'), ($result | ConvertTo-Json -Depth 8)+"`n")
$result | ConvertTo-Json -Depth 8
