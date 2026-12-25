##
## DeployManagerScreen.Projects.py -- the root `Deploy Projects` of the deploy console: the projects of this
## workspace that declare at least one ssh deploy target, with how many they declare. It is the same
## --manager-deploy-target-list read the `Deploy Targets` root uses, grouped by project.
## A part of the manager screen (LocalManagerScreen.py of myx.distro-.local, which executes it in its own namespace).
## It is plain text of the screen and is never run by itself.
##

## What `--manager-deploy-target-list` printed, grouped by project: a `deploy-project` row a project, its target
## count. A line of another name is left out. The order is the one the operation gave the projects in.
def parseDeployProjectRows(readKey, level, text):
    rows = []
    byProject = {}
    for printed in text.split("\n"):
        fields = printed.split("\t")
        if fields[0] != "deploy-target" or len(fields) < 4:
            continue
        if fields[1] not in byProject:
            byProject[fields[1]] = newRow(fields[1], fields[1], "deploy-project")
            byProject[fields[1]]["deployProject"] = {"id": fields[1], "targets": 0}
            rows.append(byProject[fields[1]])
        byProject[fields[1]]["deployProject"]["targets"] += 1
    return {level: rows}


ROW_FORMS["deploy-projects"] = {"parse": parseDeployProjectRows}


## The left pane while the root or its row is selected: the project, its count of targets, and how many projects.
## None until the read has answered.
def deployProjectsSummary(state, path, row, form):
    rows = state.rows.get(levelKey(path))
    if rows is None:
        return None
    projects = [held["deployProject"] for held in rows if held.get("deployProject")]
    if not projects:
        return [looked("No deploy project declares an ssh target in this workspace.", BOLD)]
    return tableSummaryLines(state, ("PROJECT", "TARGETS"), [[one["id"], str(one["targets"])] for one in projects], ("key", "text")) + ["", "%d deploy projects." % len(projects)]


## A project selected: its target count.
def deployProjectFocus(state, row):
    if not row or not row.get("deployProject"):
        return None
    one = row["deployProject"]
    return [looked(one["id"], BOLD)] + factLines([("targets", str(one["targets"]))], state.viewWidth)


## ---- the plugin: `Deploy Projects` ----

registerPlugin({
    "name": "deploy-projects",
    "apps": ("deploy",),
    "root": {"id": "projects", "label": "Deploy Projects", "group": "places"},
    "summaries": {"projects": {"lines": "deployProjectsSummary"}},
    "focus": {"projects": "deployProjectFocus"},
    "reads": {
        ## The projects that declare an ssh deploy target, and how many: the target list read, grouped here by project.
        "list:projects": {"operation": ["--manager-deploy-target-list"], "rows": "deploy-projects", "once": True},
    },
    "integrates": {
        "list": {"alphabetical": ("projects",)},
    },
})
