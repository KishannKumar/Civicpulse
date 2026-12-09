# Phase 6 PostgreSQL rollout

Use an approved local database session. Confirm the host, port, database name and database owner from the operational setup. The commands below prompt for a password in the terminal. Keep credentials out of command arguments, transcripts and files in the repository.

## Read-only compatibility check

In PowerShell, set these variables for the target confirmed by the database owner. Set `$pgBin` to the installed PostgreSQL `bin` directory and run the commands from the repository root.

```powershell
$pgBin = 'C:\Program Files\PostgreSQL\17\bin'
$dbHost = '127.0.0.1'
$dbPort = '5432'
$dbName = '<verified database name>'
$dbOwner = '<database owner or migration role>'
$dbArgs = @('-h', $dbHost, '-p', $dbPort, '-U', $dbOwner, '-d', $dbName, '-W')
& "$pgBin\psql.exe" @dbArgs -X -v ON_ERROR_STOP=1 -f database/complaint_activity_preflight.sql
```

Confirm the database identity and all compatibility flags. The foreign keys require a single-column primary or unique key on `public.complaints(complaint_id)` and `public.users(user_id)`. Check that the complaint status column accepts the five supported values. If either Phase 6 table already exists, compare its definition and indexes with the migration before proceeding. `IF NOT EXISTS` leaves an existing definition intact.

## Back up locally

Choose an access-restricted, encrypted local directory outside the repository and outside synced folders. The backup contains resident records, notes if already present, and authentication hashes. Verify directory permissions before writing it. Back up the complaint upload directory to equally protected storage if you need a full application recovery point, since PostgreSQL stores only photo references.

```powershell
$backupDir = '<approved private backup directory>'
$backupPath = Join-Path $backupDir ("civicpulse-before-phase6-{0:yyyyMMdd-HHmmss}.dump" -f (Get-Date))
if (Test-Path -LiteralPath $backupPath) { throw 'Choose a new backup filename.' }
& "$pgBin\pg_dump.exe" @dbArgs --format=custom --file=$backupPath
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL backup failed.' }
& "$pgBin\pg_restore.exe" --list $backupPath | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'The backup archive could not be read.' }
Get-FileHash -Algorithm SHA256 -LiteralPath $backupPath
```

Keep the checksum with the backup. A restore rehearsal belongs in a separate empty database. Use a PostgreSQL client version compatible with the server.

## Apply after explicit operational approval

Apply the migration before exposing Phase 6 to users. Until the history table exists, the status endpoint preserves the Phase 5 update behavior. Once the table exists, a failed history insert rolls back the status change. The migration runs in one transaction, sets a short lock timeout, and leaves older complaints without history entries.

```powershell
& "$pgBin\psql.exe" @dbArgs -X -v ON_ERROR_STOP=1 -f database/complaint_notes_and_history.sql
if ($LASTEXITCODE -ne 0) { throw 'Phase 6 migration failed. Check the error before restarting CivicPulse.' }
& "$pgBin\psql.exe" @dbArgs -X -v ON_ERROR_STOP=1 -f database/complaint_activity_preflight.sql
```

If the migration role and application role differ, confirm that the application role has `SELECT` and `INSERT` on both new tables. Keep privileges for residents and officers enforced through the API. Preserve the new tables if application rollback is needed to retain any activity already recorded.
