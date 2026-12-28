#!/usr/bin/env bash
## Offline check: the remote deploy script removes its scratch folder however it ends. The cleanup and its traps are cut
## out of sh-lib/ImageDeploy.prefix.include as they stand and run under the POSIX shell of the host, dash where it is
## installed, since the target runs the script under its own sh and a test under bash proves nothing about that.
## Held: the folder is gone after a failed step, after a hang-up, after a terminate signal and after an interrupt.
## RED RECIPE: with the EXIT trap alone, the hang-up and terminate rows fail under dash: a signal ends that shell with no EXIT trap run.
set -u

rigHere="$( cd "$( dirname "$0" )" && pwd -P )" || exit 1
rigPrefix="${rigHere%/sh-test}/sh-lib/ImageDeploy.prefix.include"
[ -f "$rigPrefix" ] || { echo "⛔ ERROR: no prefix include at $rigPrefix -- refusing to report a result" >&2 ; exit 1 ; }
rigWork="$( mktemp -d "$MMDAPP/.local/temp/image-deploy-cleanup-check.XXXXXX" )" || exit 1
trap 'rm -rf -- "$rigWork"' EXIT

rigShell="$( command -v dash 2> /dev/null )" || rigShell="$( command -v sh )"
awk '/^DeployTaskCleanup\(\)\{/ { cutOn = 1 ; } /^if case / { cutOn = 0 ; } cutOn' "$rigPrefix" > "$rigWork/cleanup.part"
[ -s "$rigWork/cleanup.part" ] || { echo "⛔ ERROR: the cleanup could not be cut out of $rigPrefix -- refusing to report a result" >&2 ; exit 1 ; }
grep -q '^trap DeployTaskCleanup EXIT' "$rigWork/cleanup.part" || { echo "⛔ ERROR: the cut holds no EXIT trap -- refusing to report a result" >&2 ; exit 1 ; }

rigPass=0
rigFail=0
rigCheck(){
	if [ "$2" = "$3" ] ; then
		rigPass=$(( rigPass + 1 ))
		printf '  PASS  %s\n' "$1"
	else
		rigFail=$(( rigFail + 1 ))
		printf '  FAIL  %s\n        expected: %s\n        actual:   %s\n' "$1" "$3" "$2"
	fi
}

## rigEnds <how the script ends, as shell text>: "gone" or "left", for the scratch folder of one run
rigEnds(){
	local endsDir
	endsDir="$( mktemp -d "$rigWork/mdsc-deploy-remote-XXXXXXXX" )" || return 1
	: > "$endsDir/unpacked.file"
	{
		printf 'MDSC_DETAIL="" ; IMAGE_USE_TEMPFS="" ; MDSC_IMAGE_UNPACK_DIR=%s\n' "$( printf '%q' "$endsDir" )"
		cat "$rigWork/cleanup.part"
		printf 'cd "$MDSC_IMAGE_UNPACK_DIR"\n%s\n' "$1"
	} > "$rigWork/run.sh"
	"$rigShell" "$rigWork/run.sh" > /dev/null 2>&1
	if [ -e "$endsDir" ] ; then printf left ; else printf gone ; fi
}

rigCheck "control: a run that ends well leaves no folder" "$( rigEnds 'exit 0' )" gone
rigCheck "a failed step leaves no folder" "$( rigEnds 'false ; exit 1' )" gone
rigCheck "a hang-up leaves no folder" "$( rigEnds 'kill -HUP $$ ; sleep 5' )" gone
rigCheck "a terminate signal leaves no folder" "$( rigEnds 'kill -TERM $$ ; sleep 5' )" gone
rigCheck "an interrupt leaves no folder" "$( rigEnds 'kill -INT $$ ; sleep 5' )" gone
rigCheck "the cleanup holds no glob inside quotes, which removes nothing" "$( grep -c 'UNPACK_DIR/\*"' "$rigWork/cleanup.part" )" 0

echo "IMAGE_DEPLOY_CLEANUP: $rigPass passed, $rigFail failed, under $rigShell"
[ "$rigFail" -eq 0 ]
