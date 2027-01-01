##
## DeployManagerScreen.Settings.py -- the act `Change a setting` of a deploy project: one setting gets a new value in the source of the project.
## A part of the manager screen (LocalManagerScreen.py of myx.distro-.local, which executes it in its own namespace).
## It is plain text of the screen and is never run by itself.
##

CALLS["deploy-setting"] = ["--manager-deploy-setting-set", "{id}"]


## Why no setting of the project of the row can be changed from here, or "". The rows that a form takes stand on the page of the project.
def deploySettingRefusal(state, row):
    if not row or not row.get("deployProject"):
        return "that is no project to deploy"
    read = state.view["info"]
    if not read or read["deploy-project"] != [[row["id"]]]:
        return "what it deploys is not read yet"
    return "" if "deploy-setting-free" in read else "it has no setting that takes a value here"


def askDeploySetting(state, row):
    read = state.view["info"]
    settingNames = [settingName for settingName, in read["deploy-setting-free"]]
    openDialog(state, "deploy-setting", {
        "about": {"lines": ["The value goes into the source of this project. It reaches the hosts with a deploy, once the source is ingested.",
                            "It takes no blank, quote, dollar sign or backslash. A list, and a value kept in a file, are changed in the source itself."]},
        "which": {"options": [(settingName, settingName) for settingName in settingNames], "value": settingNames[0]},
    }, {"id": row["id"], "file": read["deploy-setting-file"][0][0], "viewKey": viewKeyOf(state)}, "Change a setting of " + row["id"])
    return ""


## The value goes on the standard input alone: words of a call are seen in the list of processes.
def submitDeploySetting(state, dialog, button):
    about = dialog["about"]
    askCall(state, "deploy-setting", about["id"], callWords("deploy-setting", about["id"]) + [dialogValue(dialog, "which"), about["file"]], dialogValue(dialog, "value"),
            {"viewKey": about["viewKey"], "projectName": about["id"], "settingName": dialogValue(dialog, "which")})
    return None


DIALOGS["deploy-setting"] = {"title": "Change a setting", "feeds": "deploysetting", "first": "which",
                             "controls": ({"name": "about", "kind": "text"},
                                          {"name": "which", "kind": "list", "label": "Setting"},
                                          {"name": "value", "kind": "input", "label": "New value", "required": "nothing is changed: no value is typed"}),
                             "buttons": (("ok", "Change"), ("cancel", "Cancel"))}
ACTION_HANDLERS["deploy-setting"] = askDeploySetting
ACTION_FITS["deploy-setting"] = lambda state, row: not deploySettingRefusal(state, row)
ACTION_REFUSALS["deploy-setting"] = deploySettingRefusal
DIALOG_HANDLERS["deploy-setting"] = submitDeploySetting
ACTION_ANSWERS["deploy-setting"] = lambda text, about, width: ("the setting", [], "%s is changed in the source of %s: ingest it, then deploy" % (about["settingName"], about["projectName"]))


registerPlugin({
    "name": "deploy-settings",
    "apps": ("deploy",),
    "commands": (
        {"name": "deploysetting", "keys": ("v",), "menu": ("view", 3), "label": "Change the ~v~alue of a setting...", "status": "Setting", "window": "list", "views": ("@deploy-projects",),
         "for": "a project with a setting of one value", "on": ("@deploy-projects:deploy-project",), "says": "change", "does": ("action", "deploy-setting"), "calls": ("deploy-setting",)},
    ),
})
