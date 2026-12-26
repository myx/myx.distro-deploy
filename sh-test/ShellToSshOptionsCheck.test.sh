#!/usr/bin/env bash
## Behavioural check: an ssh option written before the project reaches the target lister, which may run as its own
## process and then sees no shell variable of ShellTo.
rigSource="$( cd "$( dirname "$0" )/../../.." && pwd -P )" || exit 1
rigHere="$( cd "$( dirname "$0" )" && pwd -P )" || exit 1
rigRoot="$( mktemp -d "$rigHere/.rig-shell-to.XXXXXX" )" || exit 1
trap 'rm -rf -- "$rigRoot"' EXIT

export MDLT_ORIGIN="$rigSource" MMDAPP="$rigRoot"
unset useSshHost useSshPort useSshUser useSshHome useSshArgs

rigFail=0
rigShell(){
	(
		. "$rigSource/myx/myx.distro-deploy/sh-scripts/ShellTo.fn.sh" > /dev/null 2>&1 || exit 1
		DistroImage(){ : ; }
		DistroDeployContext(){ case "$2" in --ssh-user) useSshUser="$3" ;; --ssh-port) useSshPort="$3" ;; esac ; }
		## stands for the lister as its own process: it reads its arguments only
		Distro(){
			local rigUser=declared rigPort=22
			while [ $# -gt 0 ] ; do
				case "$1" in
					ListSshTargets|--no-project-column|--no-target-column) shift ;;
					--select-projects|--line-prefix) shift 2 ;;
					--ssh-user) rigUser="$2" ; shift 2 ;;
					--ssh-port) rigPort="$2" ; shift 2 ;;
					*) break ;; ## the lister takes every later word as an ssh argument
				esac
			done
			echo "DistroSshConnect --ssh-host rig --ssh-port $rigPort --ssh-user $rigUser"
		}
		DistroSshConnect(){ echo "$4 $6" ; }
		ShellTo "$@" 2> /dev/null
	)
}
rigAssert(){
	if [ "$2" = "$3" ] ; then echo "ok   $1" ; else echo "FAIL $1: got $2, want $3" ; rigFail=1 ; fi
}
rigAssert "a leading user reaches the target" "$( rigShell --ssh-user root rig/one true )" "22 root"
rigAssert "with a leading port beside it" "$( rigShell --ssh-port 2222 --ssh-user root rig/one true )" "2222 root"
rigAssert "a user written after --execute-stdin reaches it too" "$( rigShell rig/one --execute-stdin --ssh-user root < /dev/null )" "22 root"
rigAssert "while no option leaves the declared values" "$( rigShell rig/one true )" "22 declared"

[ "$rigFail" = 0 ] || exit 1
echo "SHELL_TO_SSH_OPTIONS: OK"
