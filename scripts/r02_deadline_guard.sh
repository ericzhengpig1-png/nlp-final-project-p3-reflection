#!/usr/bin/env bash
# Refuse a campaign shard whose allocation starts too close to the approved cutoff.
set -euo pipefail
: "${JH_JOBID:?Requires an allocated Phase I job}"
[[ "${P3_EXPERIMENT:-}" == r02 && "${P3_MODE:-}" == shard ]] || exit 2
[[ "${P3_DEADLINE_EPOCH:-}" == 1796472000 ]] || exit 2
(( $(date +%s) + 390 <= P3_DEADLINE_EPOCH )) || {
    printf '%s\n' 'R02 allocation started after the last safe start time' >&2
    exit 124
}
exec bash "$(dirname -- "${BASH_SOURCE[0]}")/school_gpu_phase1.sh"
