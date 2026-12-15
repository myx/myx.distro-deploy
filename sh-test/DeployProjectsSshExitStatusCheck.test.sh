#!/usr/bin/env bash
## Behavioural check on the exit status of DeployProjectsSsh (sh-scripts/DeployProjectSsh.fn.sh), the multi-target path. Before it runs its targets it sets
## a trap that kills its own process group, so an interrupt ends the ssh pipelines. That trap read EXIT as well, so every normal end killed the group
## the script itself is in, and a deploy that went well, or one that printed nothing but a list of targets, ended non-zero. Held:
##   1. THE TRAP LINE OF THE SOURCE, set in a process alone in its group, then a normal end: the status is 0.
##   2. THE SAME WITH THE WORK ENDING 3: the status is 3, the work's own.
##   3. CONTROL: the line as it stood, with EXIT, ends a good run non-zero. A check that cannot catch it is broken.
## The line is taken from the source, so a rename of its text is a refusal and not a pass.
## Offline: a small shell of this check's own; no ssh, no host.
set -u
: "${MDLT_ORIGIN:?⛔ ERROR: MDLT_ORIGIN is not set}"
rigSource="$MDLT_ORIGIN/myx/myx.distro-deploy/sh-scripts/DeployProjectSsh.fn.sh"
rigRefuse(){
	echo "⛔ ERROR: $1 -- refusing to report a result" >&2 ; exit 1
}
[ -f "$rigSource" ] || rigRefuse "the script is not at $rigSource"
rigLine="$( LC_ALL=C grep -m1 -F 'trap "trap - SIGTERM && kill -- -$$ >/dev/null 2>&1"' "$rigSource" )"
[ -n "$rigLine" ] || rigRefuse "no line of the script sets the group-kill trap"
rigOld='trap "trap - SIGTERM && kill -- -$$ >/dev/null 2>&1" SIGINT SIGTERM EXIT'
rigPassCount=0
rigFailCount=0
rigAssert(){ ## what is asserted, got, want
	if [ "$2" = "$3" ] ; then
		printf '  PASS  %s\n' "$1" ; rigPassCount=$(( rigPassCount + 1 ))
	else
		printf '  FAIL  %s\n        got:  %s\n        want: %s\n' "$1" "$2" "$3" ; rigFailCount=$(( rigFailCount + 1 ))
	fi
}
rigEnd(){ ## the trap line, the status the work ends with -- the status of a shell alone in its process group that sets the line and then ends
	{ ( set -m ; /bin/bash -c "$1"$'\n'"exit $2" > /dev/null 2>&1 ; echo "$?" ) ; } 2> /dev/null
}

echo "-- 1. a normal end --"
rigAssert "the status of a good run is 0" "$( rigEnd "$rigLine" 0 )" 0

echo "-- 2. a failing end --"
rigAssert "the status is the work's own, 3" "$( rigEnd "$rigLine" 3 )" 3

echo "-- 3. control: the line as it stood --"
rigAssert "a good run ends non-zero, and this check says so" "$( [ "$( rigEnd "$rigOld" 0 )" != 0 ] && echo caught || echo missed )" caught

if [ "$rigFailCount" -ne 0 ] ; then
	echo "⛔ DEPLOY PROJECTS SSH EXIT STATUS CHECK FAILED: $rigFailCount of $(( rigPassCount + rigFailCount )) assertion(s)" >&2 ; exit 1
fi
printf 'DEPLOY_EXIT_STATUS: OK (%d assertions, offline)\n' "$rigPassCount"
