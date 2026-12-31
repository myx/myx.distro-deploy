##
## DeployManagerScreen.Projects.py -- the root `Deploy Projects` of the deploy console: the projects of this
## workspace that declare at least one ssh deploy target, with how many they declare. It is the same
## --manager-deploy-target-list read the deploy console uses, grouped by project. A project selected shows
## what a deploy of it stands on, read by --manager-deploy-project-read, and is deployed by --manager-deploy-start.
## A part of the manager screen (LocalManagerScreen.py of myx.distro-.local, which executes it in its own namespace).
## It is plain text of the screen and is never run by itself.
##

## What `--manager-deploy-target-list` printed, grouped by project: a `deploy-project` row a project, its target
## count, and its last deploy from its `deploy-last` line. A line of another name is left out. The order is the one the
## operation gave the projects in.
def parseDeployProjectRows(readKey, level, text):
    rows = []
    byProject = {}
    for printed in text.split("\n"):
        fields = printed.split("\t")
        if fields[0] == "deploy-last" and fields[1] in byProject:
            byProject[fields[1]]["deployProject"]["last"] = fields[2:]
        if fields[0] == "deploy-source-changed" and fields[1] in byProject:
            byProject[fields[1]]["deployProject"]["changed"] = True
        if fields[0] == "deploy-key-missing" and len(fields) >= 3 and fields[1] in byProject:
            missing = byProject[fields[1]]["deployProject"].setdefault("missingKeys", [])
            if fields[2] not in missing:
                missing.append(fields[2])
        if fields[0] != "deploy-target" or len(fields) < 4:
            continue
        if fields[1] not in byProject:
            byProject[fields[1]] = newRow(fields[1], fields[1], "deploy-project")
            byProject[fields[1]]["deployProject"] = {"id": fields[1], "targets": 0}
            rows.append(byProject[fields[1]])
        byProject[fields[1]]["deployProject"]["targets"] += 1
    return {level: rows}


ROW_FORMS["deploy-projects"] = {"parse": parseDeployProjectRows}


## A moment in epoch seconds, for the eye, in the time of this host.
def deployMoment(epochText):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(int(epochText)))


## The left pane while the root or its row is selected: the project, its count of targets, how its last deploy ended and
## when, and how many projects.
## None until the read has answered.
def deployProjectsSummary(state, path, row, form):
    rows = state.rows.get(levelKey(path))
    if rows is None:
        return None
    projects = [held["deployProject"] for held in rows if held.get("deployProject")]
    if not projects:
        return [looked("No deploy project declares an ssh target in this workspace.", BOLD)]
    return tableSummaryLines(state, ("PROJECT", "TARGETS", "SOURCE CHANGED", "LAST DEPLOY FROM HERE"), [
        [one["id"], str(one["targets"]), "yes" if one.get("changed") else "-", "%s %s" % (one["last"][1], deployMoment(one["last"][2])) if "last" in one else "-"] for one in projects], ("key", "text", "enum", "enum")) + ["", "%d deploy projects." % len(projects)]


## What `--manager-deploy-project-read` printed: the fields of its rows, by the kind each begins with.
def parseDeployProjectRead(text):
    read = {}
    for printed in text.splitlines():
        rowKind, *fields = printed.split("\t")
        read.setdefault(rowKind, []).append(fields)
    return read


VIEW_FORMS["deploy-project-read"] = dict(formRow("deploy-project-read", parseDeployProjectRead, "always"), fills="info")


## A project selected: its hosts and the scripts last made for it, its last deploys, what it uploads, its
## install steps in the order they run, and its settings by name. Until its read has come, its target count.
def deployProjectFocus(state, row):
    if not row or not row.get("deployProject"):
        return None
    one, read = row["deployProject"], state.view["info"]
    lines = [looked(one["id"], BOLD)]
    if not read or read["deploy-project"] != [[one["id"]]]:
        readFailed = state.failed.get("view:" + viewKeyOf(state))
        return lines + factLines([("targets", str(one["targets"]))], state.viewWidth) + [
            "", "what it deploys could not be read: %s" % readFailed if readFailed else "what it deploys is being read"]
    lines += factLines([("hosts", ", ".join(host for host, in read.get("deploy-host", ())))] + [
        ("last script", "%s, made here %s" % (scriptKind, deployMoment(madeAt))) for scriptKind, madeAt in read.get("deploy-script", ())], state.viewWidth)
    if "deploy-fault" in read:
        lines += headingLines("Why its last deploy failed") + tableSummaryLines(state, ("HOST", "STOPPED AT", "WHY"), [[hostName or "-", stepName or "-", reasonText or "-"] for hostName, stepName, reasonText in read["deploy-fault"]], ("key", "key", "text"))
    if "deploy-key" in read:
        lines += headingLines("Its ssh keys") + tableSummaryLines(state, ("HOST", "KEY", "WHERE"), read["deploy-key"], ("key", "enum", "key"))
    if "deploy-run" in read:
        lines += headingLines("Its last deploys, from here") + tableSummaryLines(state, ("WHEN", "WAY", "STATE", "BY"), [
            [deployMoment(lastAt), runWay, runState, runBy] for _, runWay, runState, lastAt, runBy in read["deploy-run"]], ("key", "text", "enum", "text"))
    compareState = read.get("deploy-compare", [[""]])[0][0]
    if compareState == "changed":
        changedRows = list(read.get("deploy-change", ())) + [[change, "file", path] for change, path in read.get("deploy-file", ())]
        lines += headingLines("What changed since its last deploy from here") + tableSummaryLines(state, ("CHANGE", "KIND", "WHAT"), changedRows, ("enum", "key", "text"))
    elif compareState == "same":
        lines += ["", "Nothing has changed in what it deploys since its last deploy from here."]
    elif compareState == "none":
        lines += ["", "No deploy has been started from here, so there is nothing to compare."]
    if "deploy-not-ingested" in read:
        lines += headingLines("Not yet ingested") + tableSummaryLines(state, ("FILE",), read["deploy-not-ingested"], ("key",))
    if "deploy-uncommitted" in read:
        lines += headingLines("Not yet committed") + tableSummaryLines(state, ("CHANGE", "FILE"), read["deploy-uncommitted"], ("enum", "key"))
    elif read.get("deploy-commit") == [["same"]]:
        lines += ["", "Everything in its source is committed."]
    elif "deploy-commit" in read:
        lines += ["", "Its source is in no git checkout that can be read here."]
    for rowKind, heading, heads, kinds in (("deploy-folder", "What it uploads", ("FOLDER", "ON THE HOST", "FROM"), ("key", "text", "text")),
                                           ("deploy-step", "Its install steps, in the order they run", ("#", "SCRIPT", "FROM"), ("enum", "key", "text")),
                                           ("deploy-setting", "Its settings", ("NAME", "DOES", "FROM"), ("key", "enum", "text"))):
        rows = read.get(rowKind)
        if rows:
            lines += headingLines(heading) + tableSummaryLines(state, heads, [[str(number)] + fields for number, fields in enumerate(rows, 1)] if rowKind == "deploy-step" else rows, kinds)
    if "deploy-require" in read:
        lines += factLines([("requires", ", ".join(requireName for requireName, in read["deploy-require"]))], state.viewWidth)
    return lines + (["", "The value of a setting is never shown here."] if "deploy-setting" in read else [])


## The projects whose last deploy from here failed, and those whose deploy hosts have no ssh key, for the
## Dashboard box Needs Attention. None until the list read has answered.
def deployNeeds(state):
    rows = state.rows.get(pluginLevel("deploy-projects"))
    if rows is None:
        return None
    failed = []
    for row in rows:
        one = row.get("deployProject") or {}
        if len(one.get("last", ())) > 1 and one["last"][1] == "failed":
            failed.append(row)
    missingKeys = [row for row in rows if (row.get("deployProject") or {}).get("missingKeys")]
    needs = []
    if failed:
        needs.append({"id": "deploy-failed", "label": "Failed Deploys", "level": "bad", "count": len(failed),
                      "rows": failed, "place": "@deploy-projects", "leaf": failed[0]["id"]})
    if missingKeys:
        needs.append({"id": "deploy-key-missing", "label": "Deploy Needs", "level": "bad", "count": len(missingKeys),
                      "rows": missingKeys, "place": "@deploy-projects", "leaf": missingKeys[0]["id"]})
    return needs


## ---- the start of a deploy ----

CALLS["deploy-start"] = ["--manager-deploy-start", "{id}"]
DIALOGS["deploy-start"] = {"title": "Deploy", "feeds": "deploystart",
                           "controls": ({"name": "about", "kind": "text"},
                                        {"name": "part", "kind": "radios", "label": "What of it"},
                                        {"name": "word", "kind": "input", "label": "", "exactly": "", "required": ""}),
                           "buttons": (("ok", "Deploy"), ("cancel", "Cancel"))}


## Why the project of the row cannot be deployed from here, or "". Only a plan that is on the page can be started.
def deployStartRefusal(state, row):
    if not row or not row.get("deployProject"):
        return "that is no project to deploy"
    read = state.view["info"]
    if not read or read["deploy-project"] != [[row["id"]]]:
        return "what it deploys is not read yet"
    if "deploy-plan" not in read:
        return "it names no host to deploy to"
    missingKeys = [target for target, keyState, keyWhere in read.get("deploy-key", ()) if keyState != "found"]
    if missingKeys:
        return "it has no ssh key for: " + ", ".join(missingKeys)
    return ""


def askDeployStart(state, row, startPart=""):
    read = state.view["info"]
    openDialog(state, "deploy-start", {
        "about": {"lines": [("project", row["id"]), ("hosts", ", ".join(host for host, in read["deploy-host"])),
                            "It is made and sent to every host of the project, one deploy after another on the line `deploy`. It goes on when this console ends."]},
        "part": {"options": [("full", "The files and the install steps"), ("files", "The files alone"), ("steps", "The install steps alone")], "value": startPart},
        "word": {"label": "Type %s to deploy it" % row["id"], "exactly": row["id"], "required": "nothing is deployed: the name typed is not %s" % row["id"]},
    }, {"id": row["id"], "plan": read["deploy-plan"][0][0], "viewKey": viewKeyOf(state)}, "Deploy " + row["id"])
    return ""


def submitDeployStart(state, dialog, button):
    about = dialog["about"]
    askCall(state, "deploy-start", about["id"], callWords("deploy-start", about["id"]) + [dialogValue(dialog, "part"), about["plan"]], None, {"viewKey": about["viewKey"]})
    return None


ACTION_HANDLERS["deploy-start"] = askDeployStart
ACTION_FITS["deploy-start"] = lambda state, row: not deployStartRefusal(state, row)
ACTION_REFUSALS["deploy-start"] = deployStartRefusal
DIALOG_HANDLERS["deploy-start"] = submitDeployStart
ACTION_ANSWERS["deploy-start"] = lambda text, about, width: ("the deploy", [], "the deploy is asked: Tasks and Lines, line deploy, task " + text.strip().partition("\t")[2])


def deployAgainRefusal(state, row):
    read = state.view["info"]
    if not read or read["deploy-project"] != [[row["id"]]]:
        return "what it deploys is not read yet"
    if not read.get("deploy-run"):
        return "it has no deploy from here to run again"
    return deployStartRefusal(state, row)


def askDeployAgain(state, row):
    return askDeployStart(state, row, state.view["info"]["deploy-run"][0][1])


ACTION_HANDLERS["deploy-start-again"] = askDeployAgain
ACTION_FITS["deploy-start-again"] = lambda state, row: not deployAgainRefusal(state, row)
ACTION_REFUSALS["deploy-start-again"] = deployAgainRefusal


def deployOutputRefusal(state, row):
    read = state.view["info"]
    if not read or read["deploy-project"] != [[row["id"]]]:
        return "what it deploys is not read yet"
    return "" if read.get("deploy-run") else "it has no deploy from here to open"


def deployOpenOutput(state, row):
    return goLink(state, {"link": "@workspace/tasks/deploy", "leaf": state.view["info"]["deploy-run"][0][0]})


ACTION_HANDLERS["deploy-open-output"] = deployOpenOutput
ACTION_FITS["deploy-open-output"] = lambda state, row: not deployOutputRefusal(state, row)
ACTION_REFUSALS["deploy-open-output"] = deployOutputRefusal


## ---- syncing the source of a project ----

CALLS["deploy-sync"] = ["--manager-deploy-sync", "{id}"]
DIALOGS["deploy-sync"] = {"title": "Sync", "feeds": "deploysync",
                          "controls": ({"name": "about", "kind": "text"},
                                       {"name": "word", "kind": "input", "label": "", "exactly": "", "required": ""}),
                          "buttons": (("ok", "Sync"), ("cancel", "Cancel"))}


## Why the project of the row cannot be synced from here, or "". Only a project whose source is a git checkout.
def deploySyncRefusal(state, row):
    read = state.view["info"]
    if not read or read["deploy-project"] != [[row["id"]]]:
        return "what it deploys is not read yet"
    if read.get("deploy-commit") == [["none"]]:
        return "its source is in no git checkout that can be read here"
    return ""


def askDeploySync(state, row):
    read = state.view["info"]
    uncommitted = read.get("deploy-uncommitted", ())
    lines = [("project", row["id"])]
    if uncommitted:
        lines.append("Uncommitted work, stashed where it is in the way:")
        lines += ["%s %s" % (change, path) for change, path in uncommitted]
    else:
        lines.append("Nothing is uncommitted.")
    lines.append("A sync pulls this project's source from its origin.")
    openDialog(state, "deploy-sync", {
        "about": {"lines": lines},
        "word": {"label": "Type %s to sync it" % row["id"], "exactly": row["id"], "required": "nothing is synced: the name typed is not %s" % row["id"]},
    }, {"id": row["id"], "viewKey": viewKeyOf(state)})
    return ""


def submitDeploySync(state, dialog, button):
    about = dialog["about"]
    askCall(state, "deploy-sync", about["id"], callWords("deploy-sync", about["id"]) + [dialogValue(dialog, "word")], None, {"viewKey": about["viewKey"]})
    return None


ACTION_HANDLERS["deploy-sync"] = askDeploySync
ACTION_FITS["deploy-sync"] = lambda state, row: not deploySyncRefusal(state, row)
ACTION_REFUSALS["deploy-sync"] = deploySyncRefusal
DIALOG_HANDLERS["deploy-sync"] = submitDeploySync
ACTION_ANSWERS["deploy-sync"] = lambda text, about, width: ("the sync", [], "synced: " + about["id"])


## ---- the plugin: `Deploy Projects` ----

registerPlugin({
    "name": "deploy-projects",
    "apps": ("deploy",),
    "root": {"id": "projects", "label": "Deploy Projects", "group": "places"},
    "summaries": {"projects": {"lines": "deployProjectsSummary"}},
    "focus": {"projects": "deployProjectFocus"},
    "reads": {
        ## The projects that declare an ssh deploy target, and how many: the target list read, grouped here by project.
        "list:projects": {"operation": ["--manager-deploy-target-list"], "rows": "deploy-projects", "period": 60, "beside": "list:@dashboard"},
        ## What a deploy of one project stands on, read when the project is selected, and again while a deploy may go on.
        "view:projects:deploy-project": {"operation": ["--manager-deploy-project-read", "{id}"], "rows": "deploy-project-read", "period": 30},
    },
    "commands": (
        {"name": "deploystart", "keys": ("p",), "menu": ("view", 3), "label": "De~p~loy...", "status": "Deploy", "window": "list", "views": ("projects",),
         "for": "a project with a host", "on": ("projects:deploy-project",), "says": "deploy", "does": ("action", "deploy-start"), "calls": ("deploy-start",)},
        {"name": "deployagain", "keys": ("g",), "menu": ("view", 3), "label": "Run a~g~ain...", "status": "Deploy", "window": "list", "views": ("projects",),
         "for": "a project deployed from here", "on": ("projects:deploy-project",), "says": "deploy", "does": ("action", "deploy-start-again"), "calls": ("deploy-start",)},
        {"name": "deployoutput", "keys": ("o",), "menu": ("view", 3), "label": "~O~pen the last output", "status": "Open", "window": "list", "views": ("projects",),
         "for": "a project deployed from here", "on": ("projects:deploy-project",), "says": "open", "does": ("action", "deploy-open-output")},
        {"name": "deploysync", "keys": ("s",), "menu": ("view", 3), "label": "~S~ync...", "status": "Sync", "window": "list", "views": ("projects",),
         "for": "a project in a git checkout", "on": ("projects:deploy-project",), "says": "sync", "does": ("action", "deploy-sync"), "calls": ("deploy-sync",)},
    ),
    "integrates": {
        "dashboard": {"needs": ({"ids": ("deploy-failed", "deploy-key-missing"), "from": "deployNeeds"},)},
        "list": {"alphabetical": ("projects",)},
    },
})
