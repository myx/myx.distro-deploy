#!/usr/bin/env bash
## Behavioural check: a failed embedded script stops the generated run (sh-lib/lib.distro-image.include, DistroImageEmbedScript).
## A run that carried on synced or installed what the failed script never finished.
## Offline: the generated text is run here; no index, no ssh, no host.
set -u
: "${MDLT_ORIGIN:?⛔ ERROR: MDLT_ORIGIN is not set}"
: "${MMDAPP:?⛔ ERROR: MMDAPP is not set}"
rigSource="$MDLT_ORIGIN/myx/myx.distro-deploy/sh-lib/lib.distro-image.include"
[ -f "$rigSource" ] || { echo "⛔ ERROR: the library is not at $rigSource -- refusing to report a result" >&2 ; exit 1 ; }

mkdir -p "$MMDAPP/.local/temp"
rigRoot="$( mktemp -d "$MMDAPP/.local/temp/embed-check.XXXXXXXX" )" || exit 1
trap 'rm -rf -- "$rigRoot"' EXIT

rigFailCount=0
rigAssert(){ ## what is asserted, got, want
	[ "$2" = "$3" ] || { echo "⛔ FAIL: $1 -- got '$2', want '$3'" >&2 ; rigFailCount=$(( rigFailCount + 1 )) ; }
}

## the script's body, the working folder, the status the run must end with, whether the next line must run
for rigCase in "true|$rigRoot|0|AFTER" "exit 3|$rigRoot|1|" "true|$rigRoot/absent|1|" ; do
	IFS='|' read -r rigBody rigFolder rigWantStatus rigWantNext <<< "$rigCase"
	printf '%s\n' "$rigBody" > "$rigRoot/patch.sh"
	bash -c '. "$1" >/dev/null 2>&1 ; DistroImageEmbedScript "$2" "$3"' rig "$rigSource" "$rigRoot/patch.sh" "$rigFolder" > "$rigRoot/run.sh" \
		|| { echo "⛔ ERROR: no script was generated for '$rigBody' -- refusing to report a result" >&2 ; exit 1 ; }
	echo 'echo AFTER' >> "$rigRoot/run.sh"
	rigStatus=0
	rigNext="$( bash "$rigRoot/run.sh" 2>/dev/null )" || rigStatus=$?
	rigAssert "status for '$rigBody' in $rigFolder" "$rigStatus" "$rigWantStatus"
	rigAssert "next line for '$rigBody' in $rigFolder" "$rigNext" "$rigWantNext"
done

[ "$rigFailCount" = 0 ] || { echo "IMAGE_EMBED_SCRIPT_STOPS: FAIL ($rigFailCount)" >&2 ; exit 1 ; }
echo "IMAGE_EMBED_SCRIPT_STOPS: OK (offline)"
