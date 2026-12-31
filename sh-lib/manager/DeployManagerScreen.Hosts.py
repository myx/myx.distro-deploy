##
## DeployManagerScreen.Hosts.py -- the root `Hosts` of the deploy console: each ssh target its projects deploy to,
## and the projects that name it. Read by --manager-deploy-target-list.
## A part of the manager screen (LocalManagerScreen.py of myx.distro-.local, which executes it in its own namespace).
## It is plain text of the screen and is never run by itself.
##

HOST_CHECKS = {}
CALLS["host-check"] = ["--manager-deploy-host-check", "{id}"]


## What `--manager-deploy-target-list` printed: `deploy-target <project> <target> <ssh options>`, grouped by target.
def parseDeployHostRows(readKey, level, text):
    rows = []
    byHost = {}
    for printed in text.split("\n"):
        fields = printed.split("\t")
        if fields[0] != "deploy-target" or len(fields) < 4:
            continue
        if fields[2] not in byHost:
            byHost[fields[2]] = newRow(fields[2], fields[2], "deploy-host")
            byHost[fields[2]]["deployHost"] = {"id": fields[2], "projects": []}
            rows.append(byHost[fields[2]])
        if fields[1] not in byHost[fields[2]]["deployHost"]["projects"]:
            byHost[fields[2]]["deployHost"]["projects"].append(fields[1])
    return {level: rows}


ROW_FORMS["deploy-hosts"] = {"parse": parseDeployHostRows}


## The hosts named by the deploy targets, with how many projects name each. None until the read has answered.
def deployHostsSummary(state, path, row, form):
    rows = state.rows.get(levelKey(path))
    if rows is None:
        return None
    hosts = [held["deployHost"] for held in rows if held.get("deployHost")]
    if not hosts:
        return [looked("No deploy host is named by an ssh target in this workspace.", BOLD)]
    return tableSummaryLines(state, ("HOST", "PROJECTS", "STATE"), [
        [one["id"], str(len(one["projects"])), HOST_CHECKS.get(one["id"], "unknown")] for one in hosts], ("key", "text", "enum")) + ["", "%d hosts." % len(hosts)]


## A host selected: its projects, and what the last check now of this running console answered.
def deployHostFocus(state, row):
    if not row or not row.get("deployHost"):
        return None
    one = row["deployHost"]
    return [looked(one["id"], BOLD)] + factLines([("projects", ", ".join(one["projects"])), ("state", HOST_CHECKS.get(one["id"], "unknown (not checked)"))], state.viewWidth)


def deployHostCheckAnswer(text, about, width):
    checkLines = []
    checkSummary = ""
    for printed in text.splitlines():
        fields = printed.split("\t")
        if fields[0] == "host-check" and len(fields) >= 4:
            HOST_CHECKS[fields[1]] = fields[2]
            checkSummary = "host check: %s %s" % (fields[1], fields[2])
        else:
            checkLines.append(printed)
    return "the host check", checkLines, checkSummary or "the host check gave no answer"


def askDeployHostCheck(state, row):
    askCall(state, "host-check", row["id"], callWords("host-check", row["id"]), None, {"viewKey": viewKeyOf(state)})
    return ""


ACTION_HANDLERS["host-check"] = askDeployHostCheck
ACTION_ANSWERS["host-check"] = deployHostCheckAnswer


## ---- the plugin: `Hosts` ----

registerPlugin({
    "name": "deploy-hosts",
    "apps": ("deploy",),
    "root": {"id": "hosts", "label": "Hosts", "group": "places"},
    "summaries": {"hosts": {"lines": "deployHostsSummary"}},
    "focus": {"hosts": "deployHostFocus"},
    "reads": {
        "list:hosts": {"operation": ["--manager-deploy-target-list"], "rows": "deploy-hosts", "once": True},
    },
    "integrates": {
        "list": {"alphabetical": ("hosts",)},
    },
    "commands": (
        {"name": "hostcheck", "keys": ("c",), "menu": ("view", 3), "label": "~C~heck now", "status": "Check", "window": "list", "views": ("hosts",),
         "for": "a deploy host", "on": ("hosts:deploy-host",), "says": "check", "does": ("action", "host-check"), "calls": ("host-check",)},
    ),
})
