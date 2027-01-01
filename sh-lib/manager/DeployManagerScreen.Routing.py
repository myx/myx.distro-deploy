##
## DeployManagerScreen.Routing.py -- the root `Routing` of the deploy console: the routers of the workspace, what differs from the
## last apply of each, and the apply of one. Read by --manager-deploy-route-read.
## A part of the manager screen (LocalManagerScreen.py of myx.distro-.local, which executes it in its own namespace).
## It is plain text of the screen and is never run by itself.
##

CALLS["route-apply"] = ["--manager-deploy-route-apply", "{id}"]


## The words of what an apply would do to a router: the counts, or why there are none.
def routeChangeWords(one):
    if one["appliedAt"] == "none":
        return "not known"
    return ", ".join("%s %s" % (changeCount, changeKind) for changeCount, changeKind in zip(one["counts"], ("added", "changed", "removed")) if changeCount != "0") or "none"


def parseRouterRows(readKey, level, text):
    rows = []
    for printed in text.splitlines():
        fields = printed.split("\t")
        if fields[0] == "route-router" and len(fields) >= 8:
            rows.append(newRow(fields[1], fields[1], "route-router"))
            rows[-1]["routeRouter"] = {"id": fields[1], "host": fields[2], "file": fields[3], "appliedAt": fields[4], "counts": fields[5:8]}
    return {level: rows}


ROW_FORMS["route-routers"] = {"parse": parseRouterRows}
VIEW_FORMS["route-router-read"] = dict(formRow("route-router-read", parseDeployProjectRead, "always"), fills="info")


## The routers with what waits for each. None until the read has answered.
def routersSummary(state, path, row, form):
    rows = state.rows.get(levelKey(path))
    if rows is None:
        return None
    routers = [held["routeRouter"] for held in rows if held.get("routeRouter")]
    if not routers:
        return [looked("No project of this workspace is a router.", BOLD)]
    return tableSummaryLines(state, ("ROUTER", "HOST", "LAST APPLY FROM HERE", "CHANGES"), [
        [one["id"], one["host"], "none" if one["appliedAt"] == "none" else deployMoment(one["appliedAt"]), routeChangeWords(one)] for one in routers], ("key", "key", "text", "text")) + ["", "%d routers." % len(routers)]


## A router selected: its host and file, what an apply would change, and what the file holds, by name.
def routerFocus(state, row):
    if not row or not row.get("routeRouter"):
        return None
    one, read = row["routeRouter"], state.view["info"]
    lines = [looked(one["id"], BOLD)] + factLines([("host", one["host"]), ("structure file", one["file"]),
                                                   ("last apply", "none from here" if one["appliedAt"] == "none" else deployMoment(one["appliedAt"]))], state.viewWidth)
    if not read or read["route-router"][0][0] != one["id"]:
        readFailed = state.failed.get("view:" + viewKeyOf(state))
        return lines + ["", "its file could not be read: %s" % readFailed if readFailed else "its file is being read"]
    if one["appliedAt"] == "none":
        lines += ["", "Nothing was applied from here, so there is nothing to compare.", "An apply sends the whole file. What the file does not hold goes off the router."]
    elif "route-change" in read:
        lines += headingLines("What an apply changes") + tableSummaryLines(state, ("CHANGE", "SECTION", "NAME", "FIELDS"), read["route-change"], ("enum", "key", "key", "text"))
        if read["route-change"][0][0] == "removed":
            lines += ["", "What is removed goes off the router with the next apply."]
    else:
        lines += ["", "Nothing has changed in the file since the last apply from here."]
    return lines + headingLines("What the file holds") + tableSummaryLines(state, ("SECTION", "NAME"), read["route-entry"], ("key", "key")) + ["", "A value of the file is never shown here."]


## Why the router of the row cannot be applied from here, or "". Only a plan that is on the page can be applied.
def routeApplyRefusal(state, row):
    if not row or not row.get("routeRouter"):
        return "that is no router"
    read = state.view["info"]
    if not read or read["route-router"][0][0] != row["id"]:
        return "its file is not read yet"
    return ""


def askRouteApply(state, row):
    read = state.view["info"]
    openDialog(state, "route-apply", {
        "about": {"lines": [("router", row["id"]), ("host", row["routeRouter"]["host"]), ("changes", routeChangeWords(row["routeRouter"]))]
                  + ["goes off the router: %s %s" % (sectionName, entryName) for changeKind, sectionName, entryName, _ in read.get("route-change", ()) if changeKind == "removed"]
                  + ["It sends the whole structure file to this router alone, on the line `deploy`. What the file does not hold goes off the router."]},
        "word": {"label": "Type %s to apply it" % row["id"], "exactly": row["id"], "required": "nothing is applied: the name typed is not %s" % row["id"]},
    }, {"id": row["id"], "plan": read["route-plan"][0][0], "viewKey": viewKeyOf(state)})
    return ""


def submitRouteApply(state, dialog, button):
    about = dialog["about"]
    askCall(state, "route-apply", about["id"], callWords("route-apply", about["id"]) + [dialogValue(dialog, "word"), about["plan"]], None, {"viewKey": about["viewKey"]})
    return None


DIALOGS["route-apply"] = {"title": "Apply the routing", "feeds": "routeapply",
                          "controls": ({"name": "about", "kind": "text"},
                                       {"name": "word", "kind": "input", "label": "", "exactly": "", "required": ""}),
                          "buttons": (("ok", "Apply"), ("cancel", "Cancel"))}
ACTION_HANDLERS["route-apply"] = askRouteApply
ACTION_FITS["route-apply"] = lambda state, row: not routeApplyRefusal(state, row)
ACTION_REFUSALS["route-apply"] = routeApplyRefusal
DIALOG_HANDLERS["route-apply"] = submitRouteApply
ACTION_ANSWERS["route-apply"] = lambda text, about, width: ("the apply", [], "the apply is asked: Tasks and Lines, line deploy, task " + text.strip().partition("\t")[2])


## ---- the plugin: `Routing` ----

registerPlugin({
    "name": "deploy-routing",
    "apps": ("deploy",),
    "root": {"id": "routing", "label": "Routing", "group": "places"},
    "summaries": {"routing": {"lines": "routersSummary"}},
    "focus": {"routing": "routerFocus"},
    "reads": {
        "list:routing": {"operation": ["--manager-deploy-route-read"], "rows": "route-routers", "period": 60},
        "view:routing:route-router": {"operation": ["--manager-deploy-route-read", "{id}"], "rows": "route-router-read", "period": 30},
    },
    "integrates": {"list": {"alphabetical": ("routing",)}},
    "commands": (
        {"name": "routeapply", "keys": ("p",), "menu": ("view", 3), "label": "A~p~ply the routing...", "status": "Apply", "window": "list", "views": ("routing",),
         "for": "a router", "on": ("routing:route-router",), "says": "apply", "does": ("action", "route-apply"), "calls": ("route-apply",)},
    ),
})
