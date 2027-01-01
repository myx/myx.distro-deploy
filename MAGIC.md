# MAGIC.md — myx.distro-deploy

Team-owned notes for the magic-* team.

## Goal and where things live

- The package installs a built distro image onto SSH targets. It owns the `image-process` and `image-install` stages ([Formats](docs/formats.md)). `project.inf` requires `myx/myx.distro-source`.
- `sh-scripts/` holds the target tools (`ListSshTargets`, `ShellTo`, `Execute*`) and the deploy tools (`DeployProjectSsh`, `InstallPrepare*`).
- `sh-lib/lib.distro-image.include` defines `DistroSshConnect`, which the `ShellTo` and `Execute*` tools call.
- `sh-lib/ImageDeploy.{prefix,suffix}.include` and `sh-lib/ImagePrepareFiles.{prefix,suffix}.include` are the prefix and suffix parts of the generated scripts.
- `builders/` holds this package's pipeline builders. `make/` holds the `pack.*.inf` files.
- `sh-test/ImageDeployRemoteStatusCheck.test.sh` is the package's one test rig.

## Pick the narrowest tool that fits

- A narrow tool refuses a selector that matches more than it should. A fan-out tool executes against every target the selector matched.
- Which tool fits which job, and what each one returns: [Commands](docs/commands.md) and [Troubleshooting](docs/troubleshooting.md). Run `ListSshTargets.fn.sh` before acting on a selector.
- A single-host read is `ShellTo` work.
- A workspace may legitimately declare no deploy targets. A command that resolves nothing has found nothing to act on, which is not evidence of broken tooling.

## Argument order is load-bearing on the Execute* tools

- The option parser stops at the first token it does not recognise. Anything placed after the execute-type flag therefore leaks onto the end of the remote command line instead of being parsed. The user-facing rule: [Troubleshooting](docs/troubleshooting.md).

## `--execute-command` is quoted for the remote shell

- `ExecuteParallel.fn.sh:130`, `ExecuteSequence.fn.sh:120` and `ShellTo.fn.sh:89` pass the value through `printf '%q'` before it reaches the ssh line. The comment beside each states why: the local `eval` and `DistroSshConnect` each strip one layer, so only the remote shell parses the command.
- Keep both layers when changing any of these call sites. Removing one makes the local shell expand the command's metacharacters before ssh is reached.
- `--execute-stdin` and `--execute-script <local-path>` ship the body over the wire as stdin (`ExecuteParallel.fn.sh:157`, `:170`). They are the forms for anything multi-line.

## The `Deploy` verb reuses the function already loaded

- `Deploy <Tool>...` sources `sh-scripts/<Tool>.fn.sh` only when that function is not yet defined in the session. When it is defined, the loaded copy runs and nothing reports that the file was skipped. User-facing note: [Troubleshooting](docs/troubleshooting.md).

## `DeployConsole.include`'s prompt hook applies nothing

- The `--shell-prompt` arm reads `MDSC_INT_CD`, `cd`s to it and clears it, and cannot change the console's working directory. The `Deploy` wrapper sources this include inside `(…)`, and `PROMPT_COMMAND` calls that wrapper inside `$(…)`. Both statements therefore run two subshells below the interactive shell. The arm announces the change on stderr before applying nothing, which is why it reads as working.
- Full entry: `myx.distro-.local/MAGIC.md`, "The prompt hook announces a change it cannot apply" — read there, not duplicated here.

## Exit status is not a deploy result

- `DeployProjectSsh` reports a target that failed: it prints `⛔ ERROR: deploy failed`, goes on with the other targets of the project, and returns an error at the end.
- A console into which the command was piped returns its own status, so 0 there says nothing. The user-facing check: [Troubleshooting](docs/troubleshooting.md).
- The remote script checks `PIPESTATUS[0]` after each rsync, and the status of `bash ./exec`. Either ends it with an `⛔ ERROR:` line. Each install fragment runs as its own `set -e` subshell. When the log is the only evidence, look for `deploy fragment failed: <name>`.
- `ImageDeployRemoteStatusCheck` holds the remote half.

## Cross-workspace invocation and TTY requirements

- **A `Distro*Console.sh` honours an ambient `MMDAPP`, and derives one from its own location only when `MMDAPP` is unset or names no directory.** That guard is emitted by each per-package console generator, and reads as `DistroDeployConsole.sh:5` in a generated workspace root. An `MMDAPP` naming a real directory that is not a workspace fails loud instead, on the missing `.local`. Symptom and fix: [Troubleshooting](docs/troubleshooting.md).
- The `mcp__myx_distro__execute` MCP tool exports its own `MMDAPP`, so a `cd` prefix inside the command string moves nothing. Either pass that tool's own `workspace` argument, which starts a fresh process with `MMDAPP` moved and the index caches dropped. Otherwise clear the inherited environment as the troubleshooting page shows. Switching to a different execution tool does not change this behaviour.
- `ScreenTo` TTY needs and `ShellTo` argument positions: [Troubleshooting](docs/troubleshooting.md).
- Piping a script to `ShellTo <selector> -- bash` (or `sh`) as the remote command works. With no trailing command at all, `ShellTo` does not reach its own default — see the next entry.

## `ShellTo`'s `-t` default command never fires

- `ShellTo.fn.sh` builds `extraArguments` with `printf '%q ' "$@"`. With zero arguments bash still applies the format once, so the result is `''` followed by a space — three characters, not an empty string. `${extraArguments:-$defaultCommand}` therefore always takes the built value and the default is never reached.
- `-t` requests no remote pty of its own as a result. An interactive payload needs the tty requested through trailing ssh arguments; without one the remote side aborts on its own tty guard.
- `ScreenTo.fn.sh` builds the same variable with a `for` loop over `"$@"`, which yields a genuinely empty string for zero arguments. Its own `-t` default does therefore fire. The two tools differ in this one construction, and a statement about either is never a statement about both.
- Open, not yet fixed.

## The remote guard precedes the first filesystem touch

- The emitted payload runs its tty guard before it creates any directory, so a guard abort leaves the host untouched.
- The unpack directory is created before the cleanup trap is armed, so a failure in that window leaves the directory behind.

## The generated installer carries two inert shebangs

- `InstallPrepareScript.fn.sh:146-150` embeds each hooked body into the aggregate as `(set -e; eval "$(cat << '<hash>' …)")`. A shebang inside one of those bodies is data, never an interpreter line.
- `InstallPrepareScript.fn.sh:96` writes `#!/bin/sh` as the aggregate's own first line, and `DeployProjectSsh.fn.sh:335` emits `bash ./exec`, which overrides it. So both shebangs are inert, and the aggregate's own is the one a careful reader would otherwise trust.
- The real interpreter for those bodies is bash. `reference/shell.md` in `magic-developer` states which standard follows from that.
- The discriminator is the mechanism, not a count. A file installed as a real executable under `data/**` runs under its own shebang. A body hooked in through `image-install:exec-update-*:host/install/*.txt` does not. Read how a file is executed before deciding which standard it is held to.
- Open, not yet fixed: `DeployProjectSsh.fn.sh:335` emits `bash ./exec` unconditionally while the generated file declares `#!/bin/sh`, so a target carrying no bash fails at the last step.

## Tools that call `DistroDeployContext` load DeployContext twice ()


- `LocalTo`, `ScreenTo`, `ShellTo`, `ExecuteParallel`, `ExecuteSequence` and `DeployProjectSsh` call `DistroDeployContext` themselves. Only DeployContext defines it. SystemContext does not.
- Any console can call these functions, the source console included, where DeployContext was never loaded. So each one loads DeployContext inside its function.
- Each one also loads it in its `.fn.sh` arm, so a bare run sets it at the root. One comment line in the arm marks it as special.
- Moving that load out of the function, or swapping it for SystemContext, breaks every `--ssh-*` option with "command not found".

## `LocalTo` opens a deploy target locally

- `JumpTo` opens a project. `LocalTo` opens one deploy target. It resolves exactly one project with an ssh target through `ListSshTargets`, selects it, and starts a local console shell for it. `ShellTo` reaches the same target over ssh.
- Open, not yet fixed: `LocalTo` parses the `--ssh-*` options into `useSsh*`, and nothing reads them afterwards.

## `Rebuild*FromDistro` is the deploy stage of the source command

- `RebuildActionsFromDistro` and `RebuildKnownHostsFromDistro` run the same job as `RebuildActions` and `RebuildKnownHosts` in `myx.distro-source`, on the built distro instead of `source/`. They are two pipeline stages, not one meaning split across two packages.
- Each one loads the source package's script from `MDLT_ORIGIN` and runs it.

## A deploy from the Manager Console and the Hub

- Both start a deploy by one operation of `myx.distro-.local`, `--manager-deploy-start`, and read its facts by `--manager-deploy-project-read`. This package holds the deploy and knows nothing of either screen.
- The project read names each thing the project requires, without the project itself.
- The project read names each source file that git shows as not committed. It takes no lock in the checkout, so it writes nothing there. Such a file stops no deploy, as a deploy sends what was ingested.
- A sync of one project is `--manager-deploy-sync` of `myx.distro-.local`, for both screens. It works on the checkout in `source/`, never on the copy a build made of it. It runs `git/clonePull --on-conflict-stash`, because the default of that command discards. It runs it as a process of its own, because that function stops at a failed stash only where no caller tests its status.
- A sync refuses a branch other than `main` or `master`, because `git/clonePull` removes such a checkout whole.
- The Hub sends the uncommitted files a person was shown with the sync. Other files refuse it.
- The project read names the ssh key found or missing for each host, from the ssh home its settings name. Deploy is offered only where a key is found for every host. A start with a missing key is refused before it makes a task.
- Run again on a project opens the deploy dialog with the way its last deploy from here used; the same plan guard and typed name apply.
- Open the last output on a project goes to its last deploy task in Tasks and Lines, where the task and its output stand.
- A project whose last deploy from here failed stands in the Dashboard need Failed Deploys, which opens Deploy Projects at that project.
- Why the newest deploy failed is read from the end of its output by `LocalManagerDeployFaults.py` of `myx.distro-.local`. It depends on three lines a deploy prints: `using ssh, options:`, `deploy fragment failed:` and `deploy failed, options:`. A change of their text changes it too.
- The deploy runs as a task in the line `deploy` of the runner of `myx.distro-source`, one after another. It is refused while a build runs or waits.
- The program of that task is `LocalManagerDeployRun.sh` of `myx.distro-.local`. It runs the deploy, then `--manager-deploy-host-check` for the hosts of the plan, and ends as the deploy did. An install step may restart its host, so a host with no answer fails no deploy. What ssh says in that check stays out of the output, because the reader of a failed deploy would take it for the deploy.
- The plan that a person reads has a digest: hosts, folders, steps, and the names of settings. A start carries it, and a digest that differs starts nothing. A change inside a file is not in it.
- A deploy started from a screen keeps the plan rows and a manifest of the project source files it started from. The project read reports the hosts, folders, steps and setting names added or removed since that plan, and the source files added, changed or removed since that manifest. It reads no setting value.
- The project read also names each source file whose present state differs from what was ingested.
- The target list names each target project whose source differs from what was ingested.
- The Hosts root of the deploy console lists each ssh host with the projects that name it; its state is unknown until a check answers.
- Check now on a host runs its ssh and reports `host-check <host> reached|unknown <moment> <answered>`: when it was asked, and when it last answered. The row is kept in `.local/host-checks`, a file a host, and only `LocalTools.ManagerDeploy.include` of `myx.distro-.local` reads or writes it. The target list hands the kept rows out.
- A host that gave no answer to its last check stands in the Dashboard need Silent Hosts, which opens Hosts at that host. A host no project names any more is left out.
- The task counts as done only with exit 0 and with no `⛔ ERROR:` line in the output.
- A setting is shown by its name and by what is done with it, never by its value.
- A setting is changed by `--manager-deploy-setting-set` of `myx.distro-.local`, for both screens. It writes one `define` line in the `project.inf` of the project itself. The provides of a project come after those of what it requires, so that line wins.
- It takes only a setting whose every line sets one value (`create`, `change`, `define`, `re-set`, `upsert`, `delete`). The project read names them as `deploy-setting-free`. A list, a value from a file and a declared one stay with the source.
- A value comes on the standard input and stands in no word, answer, log or record. A value is refused that the index, the installer or the shell of the host would each read in its own way.
- The call takes the digest of the file that was shown, `deploy-setting-file`. Another file refuses it.
- The routing is read by `--manager-deploy-route-read` and applied by `--manager-deploy-route-apply` of `myx.distro-.local`, for both screens. The read asks no router, because no tool can show what an apply would change there. The difference is counted from the file of the last apply made here, kept as `output/deploy/<project>/route-applied.json`.
- An apply takes the plan of the read: a digest of the router, its host and the bytes of the file. The file is copied before the task is asked, and the task refuses where the source differs from that copy. The copy becomes the last one applied only after a clean end.
- A router with more than one ssh host is refused there. `DeployRouting.fn.sh --project` joins the lines of such hosts into one wrong command.
- An apply of the routing runs on the line `deploy` as the action `deploy-route`. The last deploys of a project leave it out.
- Names of the structure file are shown, never its values.
- Planned, in this order: the needs of deploys in the list of problems, host checks by declared checks, and the page of the assets.
