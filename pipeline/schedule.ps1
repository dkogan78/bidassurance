$ErrorActionPreference = "Stop"
$python = (py -3 -c "import sys; print(sys.executable)")
if (!$python) { throw "Install Python 3 and the py launcher first." }
$action = New-ScheduledTaskAction -Execute $python -Argument ('"' + (Join-Path $PSScriptRoot 'collect.py') + '"') -WorkingDirectory $PSScriptRoot
$trigger = New-ScheduledTaskTrigger -Daily -At 7am
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName BidAssuranceDaily -Action $action -Trigger $trigger -Settings $settings -Description 'Refresh local BidAssurance notices and send configured alerts'
