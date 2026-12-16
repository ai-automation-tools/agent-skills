# Scheduling the rebuild

The library is a mirror, so it only follows the Markdown if something reruns the build. A nightly
run is enough for a personal library; a full rebuild of a few thousand docs takes under a minute.

## What every scheduler needs

- **The command:** `pwsh -NoProfile -File <skill>/scripts/Build-DocsHtmlLibrary.ps1 -Source <docs> -Destination <out>`.
  The venv lives outside the skill folder, so reinstalling the skill doesn't break the job.
- **The success test:** exit code 0 *and* the last line matching `^RUN SUMMARY: .* 0 issue\(s\)`.
  Any line starting `ERROR ` or `WARNING ` names the doc or path that failed.
- **Alerting:** notify only when the test fails. A clean nightly run should be silent.
- **A time limit** (an hour is generous) so a hung run doesn't stack up behind the next one.
- **A description** on the task saying what it does, why, and where its logs are.

## Windows Task Scheduler

```powershell
$script   = '<skill>\scripts\Build-DocsHtmlLibrary.ps1'
$argLine  = "-NoProfile -File `"$script`" -Source `"<docs>`" -Destination `"<out>`""
$action   = New-ScheduledTaskAction -Execute (Get-Command pwsh).Source -Argument $argLine
$trigger  = New-ScheduledTaskTrigger -Daily -At 01:30
$settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Hours 1) -StartWhenAvailable
Register-ScheduledTask -TaskName 'Docs HTML Library (daily)' -TaskPath '\Docs\' `
  -Action $action -Trigger $trigger -Settings $settings `
  -Description 'Rebuilds the HTML mirror of <docs> into <out> from the Markdown. Script: <script>.'
Start-ScheduledTask -TaskPath '\Docs\' -TaskName 'Docs HTML Library (daily)'   # test once
```

- Runs as the current user, only while they are logged on, which is what a library in their own
  folders needs. `-StartWhenAvailable` runs a missed night at next logon; without it a PC that is
  asleep at the trigger time skips that night.
- Task Scheduler keeps no output. To keep logs, wrap the call:
  `pwsh -NoProfile -Command "& '<script>' -Source '<docs>' -Destination '<out>' *>> '<log>'"`.
- If the user already runs a job framework (a maintenance runner that emails on failure, Cronsole,
  n8n), register it there instead and give it the success test above.

## cron (Linux, macOS)

```cron
30 1 * * * pwsh -NoProfile -File "<skill>/scripts/Build-DocsHtmlLibrary.ps1" -Source "<docs>" -Destination "<out>" >> "<log>" 2>&1
```

cron mails non-empty output when `MAILTO` is set; to mail only failures, wrap the command in a
script that prints only when the exit code is non-zero or the summary lacks `0 issue(s)`. The cron
file must use LF line endings.

## launchd (macOS)

A `~/Library/LaunchAgents/<label>.plist` with `ProgramArguments` set to the `pwsh` command above and
`StartCalendarInterval` (`Hour` 1, `Minute` 30); load it with `launchctl bootstrap gui/$(id -u) <plist>`.
launchd runs a missed job at wake, unlike cron.

## After scheduling

Trigger it once by hand and read the summary line: page count, `0 stale removed` on a second run
with no edits, `0 issue(s)`. Tell the user the task name, the time, where logs go, and that runs
are skipped while the machine is off (unless the scheduler catches up, as above).
