#!/usr/bin/env bash
## Behavioural check: a failed image prepare syncs nothing and ends non-zero (sh-scripts/InstallPrepareFiles.fn.sh, --to-directory).
## The sync deletes what the built folder lacks, so a run that carried on emptied a live target.
## Offline: the script builder is a stub of this check's own; no index, no ssh, no host.
set -u
: "${MDLT_ORIGIN:?⛔ ERROR: MDLT_ORIGIN is not set}"
: "${MMDAPP:?⛔ ERROR: MMDAPP is not set}"
rigSource="$MDLT_ORIGIN/myx/myx.distro-deploy/sh-scripts/InstallPrepareFiles.fn.sh"
[ -f "$rigSource" ] || { echo "⛔ ERROR: the script is not at $rigSource -- refusing to report a result" >&2 ; exit 1 ; }

mkdir -p "$MMDAPP/.local/temp"
rigRoot="$( mktemp -d "$MMDAPP/.local/temp/ipf-check.XXXXXXXX" )" || exit 1
trap 'rm -rf -- "$rigRoot"' EXIT

rigPassCount=0
rigFailCount=0
rigAssert(){ ## what is asserted, got, want
	if [ "$2" = "$3" ] ; then
		printf '  PASS  %s\n' "$1" ; rigPassCount=$(( rigPassCount + 1 ))
	else
		printf '  FAIL  %s\n        got:  %s\n        want: %s\n' "$1" "$2" "$3" ; rigFailCount=$(( rigFailCount + 1 ))
	fi
}

## rigRun <builder body> [<words before --to-directory>...] -- status of the run; the target holds one file beforehand
rigRun(){
	local rigBody="$1" ; shift
	mkdir -p "$rigRoot/target"
	echo live > "$rigRoot/target/live.txt"
	(
		set +u ## the console runs the tool without it
		. "$rigSource" > /dev/null 2>&1 || exit 99
		eval "InstallPrepareFilesInternalPrintScript(){ $rigBody ; }"
		MDSC_DETAIL="" MDSC_PRJ_NAME=rig/project InstallPrepareFiles "$@" --to-directory "$rigRoot/target"
	) > "$rigRoot/out.txt" 2>&1
	echo "$?"
}
rigKept(){ [ -f "$rigRoot/target/live.txt" ] && echo kept || echo gone ; }

echo "-- 1. control: a good build replaces the target --"
rigAssert "status of a good run" "$( rigRun 'printf "%s\n" "echo new > new.txt" "exit 0"' )" 0
rigAssert "the good build reached the target" "$( [ -f "$rigRoot/target/new.txt" ] && echo there || echo absent )" there
rigAssert "the good sync removed the old file" "$( rigKept )" gone

echo "-- 2. the script build fails --"
rigAssert "a failed build ends non-zero" "$( [ "$( rigRun 'echo "exit 0" ; return 1' )" != 0 ] && echo nonzero || echo zero )" nonzero
rigAssert "a failed build leaves the target" "$( rigKept )" kept

echo "-- 3. the same with --save-script --"
rigAssert "a failed build ends non-zero" "$( [ "$( rigRun 'echo "exit 0" ; return 1' --save-script "$rigRoot/saved.txt" )" != 0 ] && echo nonzero || echo zero )" nonzero
rigAssert "a failed build leaves the target" "$( rigKept )" kept

echo "-- 4. the built script fails --"
rigAssert "a failed script ends non-zero" "$( [ "$( rigRun 'echo "exit 3"' )" != 0 ] && echo nonzero || echo zero )" nonzero
rigAssert "a failed script leaves the target" "$( rigKept )" kept

if [ "$rigFailCount" -ne 0 ] ; then
	echo "⛔ INSTALL PREPARE FILES FAIL STOPS CHECK FAILED: $rigFailCount of $(( rigPassCount + rigFailCount )) assertion(s)" >&2
	sed -n '1,20p' "$rigRoot/out.txt" >&2
	exit 1
fi
printf 'INSTALL_PREPARE_FAIL_STOPS: OK (%d assertions, offline)\n' "$rigPassCount"
