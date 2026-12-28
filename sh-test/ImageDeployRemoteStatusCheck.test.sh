#!/usr/bin/env bash
## Behavioural check on the remote deploy script DeployProjectSsh.fn.sh generates: a failing exec script or a failing rsync ends the run
## non-zero with the failure named, without "task finished" or the "Settings applied" note. The lines the generator emits are taken from
## its own source, put into a small remote script with a fake rsync and a fake exec, and run. The control runs the same script built
## from the source with the status lines removed and must be caught. Offline: no ssh, no host, temp files only.
set -u
: "${MDLT_ORIGIN:?⛔ ERROR: MDLT_ORIGIN is not set}"
rigSource="$MDLT_ORIGIN/myx/myx.distro-deploy/sh-scripts/DeployProjectSsh.fn.sh"

rigRefuse(){
	echo "⛔ ERROR: $1 -- refusing to report a result" >&2 ; exit 1
}
[ -f "$rigSource" ] || rigRefuse "the generator is not at $rigSource"
rigTmp="$( mkdir -p "${MMDAPP:?⛔ ERROR: MMDAPP is not set}/.local/temp" && mktemp -d "$MMDAPP/.local/temp/ImageDeployRemoteStatusCheck.XXXXXX" )" || exit 1
trap 'rm -rf -- "$rigTmp"' EXIT

rigPassCount=0
rigFailCount=0
rigAssert(){ ## what is asserted, got, want
	if [ "$2" = "$3" ] ; then
		printf '  PASS  %s\n' "$1" ; rigPassCount=$(( rigPassCount + 1 ))
	else
		printf '  FAIL  %s\n        got:  %s\n        want: %s\n' "$1" "$2" "$3" ; rigFailCount=$(( rigFailCount + 1 ))
	fi
}

## The two emitted line shapes, read out of the generator source and evaluated the way it evaluates them.
rigExecEcho="$( LC_ALL=C grep -m1 -F "echo 'bash ./exec" "$rigSource" )"
rigRsyncEcho="$( LC_ALL=C grep -m1 -F 'mdscRsyncRc=' "$rigSource" )"
[ -n "$rigExecEcho" ] || rigRefuse "no line of the generator emits the exec call"
rigExecLine="$( eval "${rigExecEcho#"${rigExecEcho%%echo*}"}" )"
sourcePath=os-commands
rigRsyncLine=""
[ -z "$rigRsyncEcho" ] || rigRsyncLine="$( eval "${rigRsyncEcho#"${rigRsyncEcho%%echo*}"}" )"

## One remote script around those lines, run in a directory holding the fake rsync and exec.
rigRun(){ ## name, exec exit, rsync exit, exec line, rsync line
	local runDir="$rigTmp/$1"
	mkdir -p "$runDir/bin"
	printf '#!/bin/sh\nexit %s\n' "$3" > "$runDir/bin/rsync"
	printf 'exit %s\n' "$2" > "$runDir/exec"
	chmod +x "$runDir/bin/rsync"
	{
		printf '%s\n' '#!/bin/sh' 'echo "ImageDeploy: syncing files..." >&2'
		printf '%s\n' "rsync -i a b 2>&1 | ( grep --line-buffered -v zzz 2>&1 | tee -a host-files-rsync.log >&2 || : )"
		printf '%s\n' "$5"
		printf '%s\n' 'echo "ImageDeploy: executing scripts..." >&2' "$4"
		printf '%s\n' 'echo "ImageDeploy: task finished." >&2' 'echo "Settings applied"' 'exit 0'
	} > "$runDir/remote.sh"
	( cd "$runDir" && PATH="$runDir/bin:$PATH" bash ./remote.sh > out 2> err ) ; printf '%s' "$?" > "$runDir/rc"
}
rigHas(){ ## file, text
	grep -q -F -- "$2" "$1" && printf yes || printf no
}

echo "-- the generated lines hold up --"
rigRun ok 0 0 "$rigExecLine" "$rigRsyncLine"
rigAssert "everything succeeds: exit 0"                   "$( cat "$rigTmp/ok/rc" )" 0
rigAssert "and the task finishes"                         "$( rigHas "$rigTmp/ok/err" 'task finished' )" yes
rigRun execfail 3 0 "$rigExecLine" "$rigRsyncLine"
rigAssert "a failing exec script: its own exit status"    "$( cat "$rigTmp/execfail/rc" )" 3
rigAssert "the failure is named"                          "$( rigHas "$rigTmp/execfail/err" 'ImageDeploy: ⛔ ERROR: the exec script failed (exit 3)' )" yes
rigAssert "no task finished"                              "$( rigHas "$rigTmp/execfail/err" 'task finished' )" no
rigAssert "no Settings applied note"                      "$( rigHas "$rigTmp/execfail/out" 'Settings applied' )" no
rigRun rsyncfail 0 23 "$rigExecLine" "$rigRsyncLine"
rigAssert "a failing rsync: exit 1"                       "$( cat "$rigTmp/rsyncfail/rc" )" 1
rigAssert "the failure is named with its exit status"     "$( rigHas "$rigTmp/rsyncfail/err" 'ImageDeploy: ⛔ ERROR: rsync of os-commands failed (exit 23)' )" yes
rigAssert "no task finished after it"                     "$( rigHas "$rigTmp/rsyncfail/err" 'task finished' )" no
rigAssert "no Settings applied note after it"             "$( rigHas "$rigTmp/rsyncfail/out" 'Settings applied' )" no

echo "-- control: the old generator text is caught --"
rigRun oldexec 3 0 "bash ./exec" ""
rigAssert "old exec line: the failed run still reports finished" "$( rigHas "$rigTmp/oldexec/err" 'task finished' )" yes
rigAssert "old exec line: and exits 0"                    "$( cat "$rigTmp/oldexec/rc" )" 0
rigRun oldrsync 0 23 "bash ./exec" ""
rigAssert "old rsync handling: a failed rsync still exits 0" "$( cat "$rigTmp/oldrsync/rc" )" 0

echo "-- a script that cannot be built is no successful deploy --"
rigInclude="$MDLT_ORIGIN/myx/myx.distro-deploy/sh-lib/lib.image-install.include"
## the sync tasks of a project that declares one folder, run with or without that folder prepared
rigTasks(){ ## name, folder prepared
	mkdir -p "$rigTmp/$1/output/deploy/rig-prj/sync/$2"
	(
		## stands in for the image library, which would load the caller’s own context
		DistroImage(){ : ; }
		MDSC_DETAIL=""
		. "$rigInclude"
		DistroSystemContext(){ shift 2 ; printf 'rig-prj rig-at image-install:deploy-sync-files:rig-folder:/rig/target\n' | "$@" ; }
		MMDAPP="$rigTmp/$1" MDSC_PRJ_NAME=rig-prj MDSC_DETAIL="" ImageInstallProjectSyncTasks > "$rigTmp/$1/out" 2> "$rigTmp/$1/err"
	)
	printf '%s' "$?"
}
rigAssert "a prepared folder: status 0"                    "$( rigTasks tasks-ok rig-folder )" 0
rigAssert "and its task is printed"                        "$( cat "$rigTmp/tasks-ok/out" )" "rig-folder /rig/target"
rigAssert "a declared folder that is absent: status 1"     "$( rigTasks tasks-absent other-folder )" 1
rigAssert "the generator stops on that status" \
	"$( rigHas "$rigSource" 'deploySyncFilesTasks="$( ImageInstallProjectSyncTasks )" || { set +e ; return 1 ; }' )" yes

## the patch scripts of a project that declares one prefix script, with or without that file in the source
rigPatch(){ ## name, file present
	mkdir -p "$rigTmp/$1/source/rig-prj"
	: > "$rigTmp/$1/source/rig-prj/$2"
	(
		DistroImage(){ : ; }
		MDSC_DETAIL=""
		. "$rigInclude"
		. "$MDLT_ORIGIN/myx/myx.distro-source/sh-lib/DistroSource.CheckSourcePath.include"
		DistroSystemContext(){ [ "$1" != --project-index-provides-merged ] || { shift 2 ; printf 'rig-prj rig-prj image-install:deploy-patch-script-prefix:.:rig-script:rig-match\n' | "$@" ; } ; }
		MDSC_SOURCE="$rigTmp/$1/source" MDSC_PRJ_NAME=rig-prj ImageInstallProjectDeployPatchScripts --prefix > "$rigTmp/$1/out" 2> "$rigTmp/$1/err"
	)
	printf '%s' "$?"
}
rigAssert "a declared patch script that is there: status 0" "$( rigPatch patch-ok rig-script )" 0
rigAssert "and it is printed"                             "$( cat "$rigTmp/patch-ok/out" )" "rig-prj rig-script rig-match"
rigAssert "a declared patch script that is absent: status 1" "$( rigPatch patch-absent other-script )" 1

## one loop of the generator source and the line after it, run with a failing patch list and the given sync tasks
rigLoopBlock(){ ## text that opens the loop, sync tasks
	(
		MDSC_CMD=rig MDSC_DETAIL="" MATCH_SCRIPT_FILTER="" cacheFolder="$rigTmp" deploySyncFilesTasks="$2" deploySourcePatchScripts="" deployTargetPatchScripts=""
		ImageInstallProjectDeployPatchScripts(){ return 1 ; }
		eval "rigBlock(){
$( LC_ALL=C awk -v opening="$1" 'index($0, opening) { seen = 1 ; } seen { print ; } seen && /^[\t]*done$/ { getline ; print ; exit ; }' "$rigSource" )
:
}"
		set -e
		rigBlock
	) > /dev/null 2>&1
	printf '%s' "$?"
}
rigAssert "the prefix loop stops the generator"           "$( rigLoopBlock 'ImageInstallProjectDeployPatchScripts --prefix' "" )" 1
rigAssert "the suffix loop stops the generator"           "$( rigLoopBlock 'ImageInstallProjectDeployPatchScripts --suffix' "" )" 1
rigAssert "the after-deploy loop stops the generator"     "$( rigLoopBlock 'ImageInstallProjectDeployPatchScripts --commit' "" )" 1
rigAssert "a plain sync path: the loop goes on"           "$( rigLoopBlock '[ -z "${deploySyncFilesTasks:0:1}" ]' 'rig-folder /rig/target' )" 0
rigAssert "no sync task at all: the loop goes on"         "$( rigLoopBlock '[ -z "${deploySyncFilesTasks:0:1}" ]' "" )" 0
rigAssert "a sync path with an apostrophe stops it"       "$( rigLoopBlock '[ -z "${deploySyncFilesTasks:0:1}" ]' "rig-folder /rig/owner's" )" 1

## the ssh loop of the generator source, with a stand-in build that ends with the given status
rigSsh(){ ## build status
	(
		set -e
		projectSshTargets="rig rig rig-options" cacheFolder="$rigTmp" deployType=full MDSC_CMD=rig
		compressDeflate=cat compressInflate=cat
		DeployProjectSshInternalPrintRemoteScript(){ return "$rigBuild" ; }
		DistroSshConnect(){ cat > /dev/null ; }
		rigBuild="$1"
		eval "rigLoop(){
$( awk '/echo "\$projectSshTargets" \\$/ { seen = 1 ; } seen { print ; } seen && /^[\t]*return/ { exit ; }' "$rigSource" )
}"
		rigLoop
	) > /dev/null 2>&1
	printf '%s' "$?"
}
rigAssert "a script that builds: the deploy exits 0"       "$( rigSsh 0 )" 0
rigAssert "a script that fails to build: the deploy exits 1" "$( rigSsh 1 )" 1

## the print and save branches of the generator source, with the same stand-in build
rigBranch(){ ## case label, option, build status
	(
		cacheFolder="$rigTmp/branch" MDSC_CMD=rig MDSC_DETAIL=""
		mkdir -p "$cacheFolder"
		set +u
		## midway: a command inside the build fails, and the lines after it would still succeed
		DeployProjectSshInternalPrintRemoteScript(){ [ "$rigBuild" != midway ] || false ; echo built ; [ "$rigBuild" != 1 ] ; }
		rigBuild="$3"
		eval "rigArm(){
$( LC_ALL=C awk -v label="$1" 'index($0, label) { seen = 1 ; next ; } seen && /^[\t]*;;/ { exit ; } seen { print ; }' "$rigSource" )
}"
		set -e
		rigArm "$2"
	) > /dev/null 2>&1
	printf '%s' "$?"
}
rigAssert "a printed script that builds: status 0"            "$( rigBranch '|--print-full-script)' --print-full-script 0 )" 0
rigAssert "a printed script that fails to build: status 1"    "$( rigBranch '|--print-full-script)' --print-full-script 1 )" 1
rigAssert "a saved script that builds: status 0"              "$( rigBranch '|--save-full-script)' --save-full-script 0 )" 0
rigAssert "a saved script that fails to build: status 1"      "$( rigBranch '|--save-full-script)' --save-full-script 1 )" 1
rigAssert "a saved script whose build fails midway: status 1" "$( rigBranch '|--save-full-script)' --save-full-script midway )" 1

if [ "$rigFailCount" -ne 0 ] ; then
	echo "⛔ IMAGE DEPLOY REMOTE STATUS CHECK FAILED: $rigFailCount of $(( rigPassCount + rigFailCount )) assertion(s)" >&2 ; exit 1
fi
printf 'IMAGE_DEPLOY_REMOTE_STATUS: OK (%d assertions, offline)\n' "$rigPassCount"
