##
## DeployManagerScreen.Hosts.py -- the root `Hosts` of the deploy console: each ssh target its projects deploy to,
## and the projects that name it. Read by --manager-deploy-target-list.
## A part of the manager screen (LocalManagerScreen.py of myx.distro-.local, which executes it in its own namespace).
## It is plain text of the screen and is never run by itself.
##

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
        [one["id"], str(len(one["projects"])), "unknown"] for one in hosts], ("key", "text", "enum")) + ["", "%d hosts." % len(hosts)]


## A host selected: its projects. The host checks and acts of the deploy pages are not built yet.
def deployHostFocus(state, row):
    if not row or not row.get("deployHost"):
        return None
    one = row["deployHost"]
    return [looked(one["id"], BOLD)] + factLines([("projects", ", ".join(one["projects"])), ("state", "unknown (not checked)")], state.viewWidth)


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
})
