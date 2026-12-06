#!/usr/bin/env bash

if [ -z "$MMDAPP" ] ; then
	set -e
	export MMDAPP="$( cd "$( dirname "$0" )/../../../.." && pwd )"
	echo "$0: Working in: $MMDAPP" >&2
	[ -d "$MMDAPP/.local" ] || ( echo "⛔ ERROR: expecting '.local' directory." >&2 && exit 1 )
fi

type RebuildKnownHosts >/dev/null 2>&1 || \
	. "$MDLT_ORIGIN/myx/myx.distro-source/sh-scripts/RebuildKnownHosts.fn.sh"


RebuildKnownHostsFromDistro(){
	case "$1" in
		--help|--help-syntax)
			. "$MDLT_ORIGIN/myx/myx.distro-deploy/sh-lib/help/Help.RebuildKnownHostsFromDistro.include"
			return 0
		;;
	esac

	if [ "$MDSC_INMODE" = "deploy" ] ; then
		RebuildKnownHosts "$@"
	else
		(
			. "$MDLT_ORIGIN/myx/myx.distro-system/sh-lib/SystemContext.include" 
			DistroSystemContext --distro-path-auto
			RebuildKnownHosts "$@"
		)
	fi
}

case "$0" in
	*/sh-scripts/RebuildKnownHostsFromDistro.fn.sh) 

		. "${MDLT_ORIGIN:-$( dirname $0 )/../../..}/myx/myx.distro-system/sh-lib/SystemContext.include"
		DistroSystemContext --distro-path-auto
		
		RebuildKnownHostsFromDistro "$@"
	;;
esac
