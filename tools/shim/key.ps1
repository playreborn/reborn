# One key press (Enter or Space) to the foreground window, sent only if that
# window belongs to a process with the given image name, so that a key meant
# for a game never reaches another program (for example the maintainer's
# browser). Input in games is allowed as a plan names it (ADR 0049, 0072).
# Prints "sent ..." or "not sent: ..." (exit code 1); never a window title.
param(
    [Parameter(Mandatory = $true)][string]$Image,
    [ValidateSet('Enter', 'Space')][string]$Key = 'Enter'
)
Add-Type -Name K -Namespace U -MemberDefinition @'
[DllImport("user32.dll")] public static extern System.IntPtr GetForegroundWindow();
[DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(System.IntPtr h, out uint pid);
[DllImport("user32.dll")] public static extern uint MapVirtualKey(uint code, uint type);
[DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, System.UIntPtr extra);
'@
[uint32]$owner = 0
[U.K]::GetWindowThreadProcessId([U.K]::GetForegroundWindow(), [ref]$owner) | Out-Null
$process = Get-Process -Id $owner -ErrorAction SilentlyContinue
$name = if ($process) { $process.ProcessName + '.exe' } else { '<none>' }
if ($name -ne $Image) {
    # -ne on strings ignores case in PowerShell.
    "not sent: the foreground window belongs to $name (pid $owner), not $Image"
    exit 1
}
$vk = @{ Enter = 0x0D; Space = 0x20 }[$Key]
$scan = [byte][U.K]::MapVirtualKey([uint32]$vk, 0)
[U.K]::keybd_event([byte]$vk, $scan, 0, [UIntPtr]::Zero)
Start-Sleep -Milliseconds 80
[U.K]::keybd_event([byte]$vk, $scan, 2, [UIntPtr]::Zero)
"sent $Key to $name (pid $owner)"
