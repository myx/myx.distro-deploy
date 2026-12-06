#!/usr/bin/env bash

##
## NOTE:
## Designed to be able to run without distro context. Used to install required parts.
##

if [ -z "$MMDAPP" ] ; then
	set -e
	export MMDAPP="$( cd "$( dirname "$0" )/../../../.." && pwd )"
	echo "$0: Working in: $MMDAPP" >&2
	[ -d "$MMDAPP/.local" ] || ( echo "⛔ ERROR: expecting '.local' directory." >&2 && exit 1 )
fi

DistroDeployTools(){

	set -e

	local MDSC_CMD='DistroDeployTools'
	[ -z "$MDSC_DETAIL" ] || echo "> $MDSC_CMD" $MDSC_NO_CACHE $MDSC_NO_INDEX "$@" >&2

	. "$MDLT_ORIGIN/myx/myx.distro-system/sh-lib/SystemContext.UseStandardOptions.include"

	case "$1" in
		--make-*)
			. "$MDLT_ORIGIN/myx/myx.distro-deploy/sh-lib/DeployTools.Make.include"
			return 0
		;;
		--*-config-option)
			. "$MDLT_ORIGIN/myx/myx.distro-.local/sh-lib/LocalTools.Config.include"
			return 0
		;;
		--manager)
			## The console's manager screen: the shared start of the sibling consoles (LocalTools.InternManager.include).
			. "$MDLT_ORIGIN/myx/myx.distro-.local/sh-lib/manager/LocalTools.InternManager.include"
			return $?
		;;
		--manager-*)
			## The manager operations of the screen this console starts, answered by .local (LocalTools.Manager.include).
			. "$MDLT_ORIGIN/myx/myx.distro-.local/sh-lib/manager/LocalTools.Manager.include"
			return $?
		;;
		--upgrade-deploy-tools)
			shift
			bash "$MDLT_ORIGIN/myx/myx.distro-.local/sh-scripts/DistroLocalTools.fn.sh" --install-distro-deploy
			return 0
		;;
		''|--help|--help-syntax)
			. "$MDLT_ORIGIN/myx/myx.distro-deploy/sh-lib/help/Help.DistroDeployTools.include"
			return 0
		;;
		*)
			echo "$MDSC_CMD: ⛔ ERROR: invalid option: $1" >&2
			set +e ; return 1
		;;
	esac
}

case "$0" in
	*/myx/myx.distro-deploy/sh-scripts/DistroDeployTools.fn.sh)
		set -e

		if [ -z "$MDLT_ORIGIN" ] || ! type DistroSystemContext >/dev/null 2>&1 ; then
			. "${MDLT_ORIGIN:=$MMDAPP/.local}/myx/myx.distro-deploy/sh-lib/DeployContext.include"
		fi
		DistroSystemContext --distro-path-auto

		if [ -z "$1" ] || [ "$1" = "--help" ] ; then
			DistroDeployTools "${1:-"--help-syntax"}"
			exit 1
		fi

		DistroDeployTools "$@"
	;;
esac
