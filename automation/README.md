# Scheduled Telegram automation

The scheduled workflow is isolated from the existing manual `main.py` flow. Manual runs do not read or write automation state.

## Schedule

All schedules use `Europe/Berlin` and therefore follow daylight-saving time automatically.

- Monday-Friday incremental runs: 07:07, 09:07, 11:07, 13:07, 15:07, 17:07
- Saturday-Sunday incremental runs: 07:07, 12:07, 17:07
- Every day full-day digest: 19:07

Incremental runs send only jobs not observed by an earlier scheduled run that day. The 19:07 digest ranks the complete set of jobs discovered during that local calendar day, including jobs already sent earlier.

## Telegram setup

Create these repository Actions secrets under **Settings -> Secrets and variables -> Actions**:

- `TELEGRAM_BOT_TOKEN`: token issued by BotFather
- `TELEGRAM_CHAT_ID`: destination private chat/group/channel ID

Do not commit either value to the repository.

Each successful run sends:

1. the ranked Excel workbook when at least one ranked job exists;
2. a Telegram message containing only `likely interested` jobs with title, company, location, score, posting date/time and job link.

If no ranked jobs are found, the bot sends a short no-new-jobs status instead of a blank workbook.

## Persistent state

The workflow checks out the dedicated `automation-state` branch and stores one CSV per Europe/Berlin calendar day under `automation_state/`. State is committed only after Telegram delivery succeeds. Files older than 30 days are pruned automatically.

The stable de-duplication key is source site + job ID where available, otherwise a canonicalized job URL, with a title/company/location/date fallback.

## Manual workflow test

The GitHub Actions workflow also supports `workflow_dispatch` with either `incremental` or `daily` mode. This tests the cloud automation path without changing the behavior of local/manual `python main.py` runs.
