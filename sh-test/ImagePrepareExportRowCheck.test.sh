#!/usr/bin/env bash
## Behavioural check: a sync-export-files row copies the export folder its source path names (sh-lib/lib.image-prepare.include).
## Offline: the project index is a stub of this check's own; no index, no ssh, no host.
set -u
: "${MDLT_ORIGIN:?⛔ ERROR: MDLT_ORIGIN is not set}"
: "${MMDAPP:?⛔ ERROR: MMDAPP is not set}"
rigSource="$MDLT_ORIGIN/myx/myx.distro-deploy/sh-lib/lib.image-prepare.include"
[ -f "$rigSource" ] || { echo "⛔ ERROR: the library is not at $rigSource -- refusing to report a result" >&2 ; exit 1 ; }

mkdir -p "$MMDAPP/.local/temp"
rigRoot="$( mktemp -d "$MMDAPP/.local/temp/ipe-check.XXXXXXXX" )" || exit 1
trap 'rm -rf -- "$rigRoot"' EXIT
mkdir -p "$rigRoot/export/rig/declaring" "$rigRoot/export/rig/packed/archives"

rigPassCount=0
rigFailCount=0
rigAssert(){ ## what is asserted, got, want
	if [ "$2" = "$3" ] ; then
		printf '  PASS  %s\n' "$1" ; rigPassCount=$(( rigPassCount + 1 ))
	else
		printf '  FAIL  %s\n        got:  %s\n        want: %s\n' "$1" "$2" "$3" ; rigFailCount=$(( rigFailCount + 1 ))
	fi
}

## rigRows <row words after the record name> -- the copy list for one row declared by rig/declaring
rigRows(){
	(
		set +u ## the console runs the library without it
		. "$rigSource" > /dev/null 2>&1 || exit 99
		rigRecord="rig/asking rig/declaring image-prepare:sync-export-files:$1"
		DistroSystemContext(){ shift 2 ; printf '%s\n' "$rigRecord" | "$@" ; }
		MMDAPP="$rigRoot" MDSC_DETAIL="" MDSC_PRJ_NAME=rig/asking ImagePrepareProjectSyncExportFiles
	) 2> "$rigRoot/err.txt"
}

rigAssert "control: a '.' row copies the declaring project's export" "$( rigRows '.:data/target' )" "rig/declaring data/target "
rigAssert "a row copies the export folder it names" "$( rigRows 'rig/packed/archives:data/target' )" "rig/packed/archives data/target "

if [ "$rigFailCount" -ne 0 ] ; then
	echo "⛔ IMAGE PREPARE EXPORT ROW CHECK FAILED: $rigFailCount of $(( rigPassCount + rigFailCount )) assertion(s)" >&2
	sed -n '1,20p' "$rigRoot/err.txt" >&2
	exit 1
fi
printf 'IMAGE_PREPARE_EXPORT_ROW: OK (%d assertions, offline)\n' "$rigPassCount"
