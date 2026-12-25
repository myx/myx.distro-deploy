##
## DeployManagerScreen.Targets.py -- the root `Deploy Targets` of the deploy console: the ssh deploy targets the
## projects of this workspace declare, as ListSshTargets --all-targets names them: one row a target, its project
## and its ssh options. Read by --manager-deploy-target-list.
## A part of the manager screen (LocalManagerScreen.py of myx.distro-.local, which executes it in its own namespace).
## It is plain text of the screen and is never run by itself.
##

## What `--manager-deploy-target-list` printed: `deploy-target <project> <target> <ssh options>`, a line a target.
def parseDeployTargetRows(readKey, level, text):
    rows = []
    for printed in text.split("\n"):
        fields = printed.split("\t")
        if fields[0] != "deploy-target" or len(fields) < 4:
            continue
        row = newRow(fields[1] + "/" + fields[2], fields[2], "deploy-target", False, fields)
        row["deployTarget"] = {"project": fields[1], "target": fields[2], "options": fields[3]}
        rows.append(row)
    return {level: rows}


ROW_FORMS["deploy-targets"] = {"parse": parseDeployTargetRows}


## The left pane while the root or its row is selected: the project and the ssh target, and how many targets there are.
## None until the read has answered.
def deployTargetsSummary(state, path, row, form):
    rows = state.rows.get(levelKey(path))
    if rows is None:
        return None
    targets = [held["deployTarget"] for held in rows if held.get("deployTarget")]
    if not targets:
        return [looked("No deploy target is declared in this workspace.", BOLD)]
    return tableSummaryLines(state, ("PROJECT", "TARGET"), [[one["project"], one["target"]] for one in targets], ("key", "text")) + ["", "%d targets." % len(targets)]


## A target selected: its project and the ssh options it was declared with.
def deployTargetFocus(state, row):
    if not row or not row.get("deployTarget"):
        return None
    one = row["deployTarget"]
    return [looked(one["target"], BOLD)] + factLines([
        ("project", one["project"]),
        ("ssh options", one["options"]),
    ], state.viewWidth)


## ---- the plugin: `Deploy Targets` ----

registerPlugin({
    "name": "deploy-targets",
    "apps": ("deploy",),
    "root": {"id": "targets", "label": "Deploy Targets", "group": "places"},
    "summaries": {"targets": {"lines": "deployTargetsSummary"}},
    "focus": {"targets": "deployTargetFocus"},
    "reads": {
        ## The ssh deploy targets of this workspace, as ListSshTargets --all-targets names them, in its order.
        "list:targets": {"operation": ["--manager-deploy-target-list"], "rows": "deploy-targets", "once": True},
    },
    "integrates": {
        "list": {"alphabetical": ("targets",)},
    },
})
