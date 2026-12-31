##
## DeployManagerScreen.Hosts.py -- the root `Hosts` of the deploy console: each ssh target its projects deploy to,
## and the projects that name it. Read by --manager-deploy-target-list.
## A part of the manager screen (LocalManagerScreen.py of myx.distro-.local, which executes it in its own namespace).
## It is plain text of the screen and is never run by itself.
##

## The last check of each host: its state, when it was asked, and when it last answered or "".
HOST_CHECKS = {}
CALLS["host-check"] = ["--manager-deploy-host-check", "{id}"]


## What `--manager-deploy-target-list` printed: `deploy-target <project> <target> <ssh options>`, grouped by target, and the kept `host-check` rows.
def parseDeployHostRows(readKey, level, text):
    rows = []
    byHost = {}
    for printed in text.split("\n"):
        fields = printed.split("\t")
        if fields[0] == "host-check" and len(fields) >= 5:
            HOST_CHECKS[fields[1]] = fields[2:5]
        if fields[0] != "deploy-target" or len(fields) < 4:
            continue
        if fields[2] not in byHost:
            byHost[fields[2]] = newRow(fields[2], fields[2], "deploy-host")
            byHost[fields[2]]["deployHost"] = {"id": fields[2], "projects": [], "sshOptions": {}}
            rows.append(byHost[fields[2]])
        if fields[1] not in byHost[fields[2]]["deployHost"]["projects"]:
            byHost[fields[2]]["deployHost"]["projects"].append(fields[1])
        byHost[fields[2]]["deployHost"]["sshOptions"][fields[1]] = fields[3]
    return {level: rows}


ROW_FORMS["deploy-hosts"] = {"parse": parseDeployHostRows}


## The words of the last check of a host: its state, when it was asked, and when it last answered.
def hostCheckWords(hostId):
    checkState, askedAt, answeredAt = HOST_CHECKS.get(hostId, ("unknown", "", ""))
    return [checkState, deployMoment(askedAt) if askedAt else "never", deployMoment(answeredAt) if answeredAt else "-"]


## The hosts named by the deploy targets, with how many projects name each. None until the read has answered.
def deployHostsSummary(state, path, row, form):
    rows = state.rows.get(levelKey(path))
    if rows is None:
        return None
    hosts = [held["deployHost"] for held in rows if held.get("deployHost")]
    if not hosts:
        return [looked("No deploy host is named by an ssh target in this workspace.", BOLD)]
    return tableSummaryLines(state, ("HOST", "PROJECTS", "STATE", "LAST CHECK", "LAST ANSWER"), [
        [one["id"], str(len(one["projects"]))] + hostCheckWords(one["id"]) for one in hosts], ("key", "text", "enum", "text", "text")) + ["", "%d hosts." % len(hosts)]


## The hosts that gave no answer to their last check, for the Dashboard box Needs Attention. None until the list read has answered.
def silentHostNeeds(state):
    rows = state.rows.get(pluginLevel("deploy-hosts"))
    if rows is None:
        return None
    silent = [row for row in rows if row["id"] in HOST_CHECKS and HOST_CHECKS[row["id"]][0] == "unknown"]
    if not silent:
        return []
    return [{"id": "deploy-hosts-silent", "label": "Silent Hosts", "level": "bad", "count": len(silent),
             "rows": silent, "place": "@deploy-hosts", "leaf": silent[0]["id"]}]


## A host selected: its projects, and what its last check gave.
def deployHostFocus(state, row):
    if not row or not row.get("deployHost"):
        return None
    one = row["deployHost"]
    checkState, askedWords, answeredWords = hostCheckWords(one["id"])
    return [looked(one["id"], BOLD)] + factLines([
        ("projects", ", ".join(one["projects"])),
        ("ssh options", "; ".join("%s: %s" % (project, one["sshOptions"].get(project, "-")) for project in one["projects"])),
        ("state", checkState),
        ("last check", askedWords),
        ("last answer", answeredWords),
    ], state.viewWidth)


def deployHostCheckAnswer(text, about, width):
    checkLines = []
    checkSummary = ""
    for printed in text.splitlines():
        fields = printed.split("\t")
        if fields[0] == "host-check" and len(fields) >= 5:
            HOST_CHECKS[fields[1]] = fields[2:5]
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
        "list:hosts": {"operation": ["--manager-deploy-target-list"], "rows": "deploy-hosts", "period": 60, "beside": "list:@dashboard"},
    },
    "integrates": {
        "dashboard": {"needs": ({"ids": ("deploy-hosts-silent",), "from": "silentHostNeeds"},)},
        "list": {"alphabetical": ("hosts",)},
    },
    "commands": (
        {"name": "hostcheck", "keys": ("c",), "menu": ("view", 3), "label": "~C~heck now", "status": "Check", "window": "list", "views": ("hosts",),
         "for": "a deploy host", "on": ("hosts:deploy-host",), "says": "check", "does": ("action", "host-check"), "calls": ("host-check",)},
    ),
})
