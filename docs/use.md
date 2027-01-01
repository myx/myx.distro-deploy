# Use

[Back to the README](../README.md)

## Getting started

Open the console first. [Installation](installation.md) shows how.

Inside the console, call a tool by its full name (`.fn.sh` included), or through
the `Deploy` or `Distro` dispatcher:

	ListSshTargets.fn.sh --all-targets
	Deploy ListSshTargets --all-targets

Run one command without an interactive session:

	echo "Deploy ListSshTargets --all-targets" | ./DistroDeployConsole.sh --non-interactive

## Common tasks

Always start by checking what a selector resolves to. This connects to nothing:

	ListSshTargets.fn.sh --all-targets
	ListSshTargets.fn.sh --select-projects <project-name-part>

Open a shell on exactly one target. It refuses a selector matching more than one,
without connecting:

	ShellTo.fn.sh <project-name-part>

Open a `screen` session on one target, falling back to a plain shell:

	ScreenTo.fn.sh <project-name-part>

Run one command across many targets, one after another:

	ExecuteSequence.fn.sh --select-projects <mask> --execute-command 'uname -a'

Run it across many targets at once:

	ExecuteParallel.fn.sh --select-projects <mask> --ssh-user root --no-sleep --execute-command 'uname -a'

Preview a project's deploy without touching a host:

	DeployProjectSsh.fn.sh --project <project> --print-ssh-targets
	DeployProjectSsh.fn.sh --project <project> --print-full-script

Deploy one project to its resolved targets:

	DeployProjectSsh.fn.sh --project <project> --deploy-full

A deploy sends the source as it was last ingested. Read its output for `⛔ ERROR:` before you call it done.

Regenerate deploy-side workspace files:

	RebuildActionsFromDistro.fn.sh
	RebuildKnownHostsFromDistro.fn.sh

Put every `--ssh-*`, `--no-sleep`, `--non-interactive` and `--execute-post-process`
option **before** `--execute-command` / `--execute-script` / `--execute-stdin` /
`--display-targets` — the option parser stops at the first token it does not
recognise, and anything after that leaks onto the remote command line.

## Deploy from a screen

The Manager Console lists the projects that go to a host in `Deploy Projects`, and the Hub in `Deploys`. The `Hosts` page names each ssh host and the projects that deploy to it; a host stays `unknown` until a check answers. `Check now`, key `c`, asks the selected host by ssh: an answer is `reached`, no answer is `unknown`. The page keeps when a host was last asked and when it last answered. A host that gave no answer to its last check stands in `Needs Attention` as `Silent Hosts`, and in the Hub on the Dashboard. No host is asked by itself. The page of a project shows what a deploy of it stands on:

- whether its source has changed since its ingest.
- its hosts, and what is uploaded to each folder.
- its ssh keys, found or missing for each host.
- its install steps, in the order they run.
- its settings by name, never by value.
- what it requires.
- its last deploys, each with its time, the person and how it ended.
- where the newest of them failed: each host that did not take it, the install step it stopped at, and the reason.
- what changed since its last deploy from here: the hosts, folders, steps and setting names added or removed, and the source files changed, added or removed.
- what source has changed but is not yet ingested.
- what source is not yet committed in git.

`Deploy...`, key `p`, starts one after you type the name of the project. It runs as a task in the line `deploy`, one after another. Nothing starts where a host, a folder, a step or a setting changed since the page was read. The console offers `Deploy...` only where a key is found for every host, and a start is refused where the ssh key of a host is not found. A deploy run by hand is not in the list. `Run again...`, key `g`, opens the same confirmation with the way its last deploy from here used. `Open the last output`, key `o`, opens the task of the last deploy from here and its output.

`Sync...`, key `s`, pulls the source of the project from its repository after you type the name of the project. Uncommitted files that are in the way go into a git stash. Commits that were not pushed then go to a branch `GitClonePull-backup/...`. A checkout on a branch other than `main` or `master` is refused. The Hub offers the same as `Sync the source`.

At its end a deploy asks each of its hosts by ssh whether it still answers. The last lines of its output say so, and `Hosts` shows it as the last check. A host that gives no answer stands in `Dashboard (Monitor)` under `Needs Attention`, as `Silent Hosts`. A step that restarts its host may leave it there until the next check.

A project whose last deploy from here failed stands in `Dashboard (Monitor)` under `Needs Attention`, as `Failed Deploys`.

### Change a setting from a screen

`Change the value of a setting...`, key `v`, gives one setting of the selected project a new value. The Hub offers the same to the owner, as `Change a setting`.

The dialog offers each setting that holds one value. The old value is not shown. A value takes no blank, quote, dollar sign or backslash.

The value goes into the `project.inf` of that project alone, also where a project it requires sets it. The hosts get it with a deploy, after you ingest the source. The change is not committed.

A list of values, and a value taken from a file, are not offered. Change them in the source.

### Apply the routing from a screen

`Routing` in the deploy console and in the Hub lists each router that takes a structure file from here. It names the last apply from here and the changes that wait for each.

The page of a router names what an apply adds, changes and removes since that last apply. It also names what the file holds. No value of the file is shown, and no router is asked.

`Apply the routing...`, key `p`, applies the file to that one router after you type its name. The Hub offers it to the owner. An apply sends the whole file, so what the file does not hold goes off the router. The dialog names each entry that goes.

It runs as a task in the line `deploy`. Nothing starts where the file changed since the page was read, or where no ssh key is found for the router. An apply run by hand is not known here, and the difference is then counted from the last one made on a screen.

A router with more than one ssh host is refused. Use `DeployRouting.fn.sh` for it.

## Selecting targets

`--select-projects <mask>` matches a substring of the project path, which is the
simplest way to reach a fixed fleet:

	Deploy ExecuteParallel --select-projects setup.host- --ssh-user root --no-sleep --execute-command 'uptime'

The full selector vocabulary — `--select-all`, `--select-changed`,
`--select-provides`, `--select-keywords`, and the matching `--filter-` and
`--remove-` forms — is the one `myx.distro-system` documents, and every command
prints it under `--help`.
