#!/usr/bin/env bash
#
# A context variable can take its words from what the required projects declare:
#   image-install:context-variable:<name>:declared:<key-token>:<value-token>
# gives the variable one word <key>=<value> for each project that declares both tokens. So a fact a project
# states once, such as the mail address of an account, reaches a deploy with no second copy of it.
# The index is a stand-in here: no workspace, no project and no host is read.

set -eu

packageRoot="$( cd "$( dirname "$0" )/.." && pwd )"
checkLib="$packageRoot/sh-lib/lib.distro-image.include"
failCount=0

checkAssert() {
	if [ "$2" = "$3" ] ; then
		echo "ok   $1"
	else
		echo "FAIL $1"
		echo "     got:    $2"
		echo "     wanted: $3"
		failCount=$(( failCount + 1 ))
	fi
}

# The library loads its context only where none is loaded: these two stand in for it.
MDLT_ORIGIN="$packageRoot/../.." ; MDSC_DETAIL= ; MDSC_PRJ_NAME=rig/instance
DistroDeployContext() { : ; }
# The index answers with the rows of the case, piped to the reader the caller names, as the real one does.
DistroSystemContext() { shift 2 ; printf '%s\n' "$checkRows" | "$@" ; }
. "$checkLib"

# $1 the variable to print, one word a line joined by |; the rows of the case are in checkRows
checkValue() {
	# the builder reads variables it has not set yet, so the strict modes of this check stay outside the subshell
	( set +eu ; eval "$( DistroImageProjectContextVariables --install --export 2> "$checkErr" )" ; eval "printf '%s\n' \"\${$1-<unset>}\"" | tr '\n' '|' )
}
checkErr="$( mktemp "${TMPDIR:-/tmp}/ContextVariableDeclaredCheck.XXXXXX" )"
trap 'rm -f -- "$checkErr"' EXIT

checkRows='rig/instance rig/role image-install:context-variable:RIG_MAIL_LIST:declared:install-user-username:install-user-email
rig/instance rig/user-one install-user-username:one
rig/instance rig/user-one install-user-email:one@rig.example
rig/group rig/user-one install-user-username:one
rig/group rig/user-one install-user-email:one@rig.example
rig/instance rig/user-two install-user-username:two
rig/instance rig/user-three install-user-email:three@rig.example
rig/instance rig/user-four install-user-email:four@rig.example
rig/instance rig/user-four install-user-username:four
rig/instance rig/user-four install-user-username-note:not-a-name
rig/instance rig/role image-install:context-variable:RIG_PLAIN:ensure:kept'

checkAssert "one word for each project that declares both tokens, in the order the projects come, a project counted once" \
	"$( checkValue RIG_MAIL_LIST )" "one=one@rig.example|four=four@rig.example|"
checkAssert "a project with one token of the two gives no word, and says nothing" "$( grep -c . "$checkErr" || : )" "0"
checkAssert "a variable set in the plain way beside it is still set" "$( checkValue RIG_PLAIN )" "kept|"

checkRows='rig/instance rig/role image-install:context-variable:RIG_MAIL_LIST:ensure:zero=zero@rig.example
rig/instance rig/role image-install:context-variable:RIG_MAIL_LIST:declared:install-user-username:install-user-email
rig/instance rig/user-one install-user-username:one
rig/instance rig/user-one install-user-email:one@rig.example
rig/instance rig/role image-install:context-variable:RIG_MAIL_LIST:ensure:one=one@rig.example'
checkAssert "the words join what the variable holds already, and a word it holds is not added again" \
	"$( checkValue RIG_MAIL_LIST )" "zero=zero@rig.example|one=one@rig.example|"

checkRows='rig/instance rig/role image-install:context-variable:RIG_MAIL_LIST:declared:install-user-username:install-user-email
rig/instance rig/user-two install-user-username:two'
checkAssert "with no project declaring both tokens the variable is empty" "$( checkValue RIG_MAIL_LIST )" "|"

checkRows='rig/instance rig/role image-install:context-variable:RIG_MAIL_LIST:declared:install-user-username
rig/instance rig/user-one install-user-username:one
rig/instance rig/user-one install-user-email:one@rig.example'
checkAssert "a row that names one token alone gives no word" "$( checkValue RIG_MAIL_LIST )" "|"
checkAssert "and it is reported as a row that names no pair of tokens" "$( grep -c 'WARNING: .*declared.* needs two tokens' "$checkErr" || : )" "1"

[ "$failCount" -eq 0 ] || { echo "$failCount check(s) failed" ; exit 1 ; }
echo "all checks passed"
