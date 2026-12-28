#!/usr/bin/env bash
# May `main` be pushed now? Run it joined to the push, so a refusal stops the push:
#
#   scripts/push-window.sh && git push origin main
#
# Exit 0: clear. Exit 1: a Railway job is due, and the next clear minute is printed.
# Exit 2: the script could not tell, which is not clear either.
#
# Why (STATUS.md gotcha 38, DECISIONS.md #459, #464): every push to `main` redeploys all five
# Railway jobs, and a job whose redeploy is under way at its time is skipped with no log line.
# On 25 Dec that cost the 08:00 job.
#
# The margin is ten minutes each side because Railway starts a job late. Measured on 27 Dec:
# 1,107 eBay runs began a median of 152 seconds after :20 and at most 302, and 26 disc specs
# runs a median of 199 seconds after 02:00 and at most 295. Two minutes after the job's time
# was not enough.
#
# Everything here is UTC, as Railway's schedules are, so nothing moves with the clocks.
#
# Usage: push-window.sh [seconds since 1970]   (a time to ask about, for the tests)
#        push-window.sh --schedules            (the schedules it knows, one per line)

set -euo pipefail

MARGIN=10 # minutes; both ends of a window are inside it

# "<cronSchedule>|<service>", one for each job in .railway/railway.ts. A test
# (apps/api/tests/test_push_window.py) fails when the two differ.
SCHEDULES=(
  '0 2 * * *|cron-specs'
  '0 3 * * *|cron-scrape'
  '0 8 * * *|cron-reminders'
  '20 */2 * * *|cron-ebay'
  '0 4 1,2,15,16 * *|cron-values'
)

fail() {
  echo "push-window: $1. Do not push until this is fixed." >&2
  exit 2
}

if [[ ${1:-} == --schedules ]]; then
  for entry in "${SCHEDULES[@]}"; do echo "${entry%|*}"; done
  exit 0
fi

now=${1:-$(date -u +%s)}
[[ $now =~ ^[0-9]+$ ]] || fail "'$now' is not a time in seconds since 1970"

# The fields are split once. A form `matches` cannot read is refused here rather than
# passed over, since a job it skipped would look like a clear window.
list='^[0-9]+(,[0-9]+)*$'
step='^\*/[1-9][0-9]*$'
MINUTES=() HOURS=() DAYS=() NAMES=()
for entry in "${SCHEDULES[@]}"; do
  schedule=${entry%|*}
  read -r minute hour day month weekday rest <<<"$schedule"
  [[ $month == '*' && $weekday == '*' && -z $rest ]] || fail "cannot read the schedule '$schedule'"
  for field in "$minute" "$hour"; do
    [[ $field == '*' || $field =~ $step || $field =~ $list ]] || fail "cannot read the schedule '$schedule'"
  done
  [[ $day == '*' || $day =~ $list ]] || fail "cannot read the schedule '$schedule'"
  MINUTES+=("$minute") HOURS+=("$hour") DAYS+=("$day") NAMES+=("${entry#*|}")
done

# matches <field> <value>
matches() {
  local field=$1 value=$2 part
  [[ $field == '*' ]] && return 0
  if [[ $field == '*/'* ]]; then
    ((value % ${field#??} == 0))
    return
  fi
  local IFS=,
  for part in $field; do
    ((10#$part == value)) && return 0
  done
  return 1
}

# day_of_month <days since 1970> sets DAY (Howard Hinnant's civil_from_days), so that the
# script needs neither GNU's nor BSD's date to read a time it was handed.
day_of_month() {
  local z=$(($1 + 719468))
  local doe=$((z % 146097))
  local yoe=$(((doe - doe / 1460 + doe / 36524 - doe / 146096) / 365))
  local doy=$((doe - (365 * yoe + yoe / 4 - yoe / 100)))
  local mp=$(((5 * doy + 2) / 153))
  DAY=$((doy - (153 * mp + 2) / 5 + 1))
}

clock() {
  printf '%02d:%02d' $(($1 / 60 % 24)) $(($1 % 60))
}

# blocked <minutes since 1970> succeeds when a job is due within the margin, and sets BLOCKER.
blocked() {
  local at i
  for ((at = $1 - MARGIN; at <= $1 + MARGIN; at++)); do
    for i in "${!NAMES[@]}"; do
      matches "${MINUTES[$i]}" $((at % 60)) || continue
      matches "${HOURS[$i]}" $((at / 60 % 24)) || continue
      day_of_month $((at / 1440))
      matches "${DAYS[$i]}" "$DAY" || continue
      BLOCKER="${NAMES[$i]} ($(clock "$at") UTC)"
      return 0
    done
  done
  return 1
}

minute_now=$((now / 60))
if ! blocked "$minute_now"; then
  echo "Clear to push main: $(clock "$minute_now") UTC."
  exit 0
fi

blocker=$BLOCKER
next=$minute_now
# Windows run into one another (02:00's ends as the 02:20 pass's begins), so walk forward.
while blocked "$next"; do
  next=$((next + 1))
  ((next - minute_now < 1440)) || fail 'no clear minute in the next 24 hours'
done
echo "Do not push main: $(clock "$minute_now") UTC is within $MARGIN minutes of $blocker." \
  "Next clear minute: $(clock "$next") UTC."
exit 1
