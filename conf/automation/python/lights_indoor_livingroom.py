from openhab import rule, Registry
from openhab.triggers import ItemCommandTrigger


@rule(
    triggers = [
        ItemCommandTrigger("gGF_Livingroom_Light_Hue_Color")
    ]
)
class HueColorMain:
    def execute(self, module, input):
        Registry.getItem("pGF_Livingroom_Light_Hue_Scene").postUpdateIfDifferent("")

@rule(
    triggers = [
        ItemCommandTrigger("pGF_Livingroom_Light_Hue1_Color"),
        ItemCommandTrigger("pGF_Livingroom_Light_Hue2_Color"),
        ItemCommandTrigger("pGF_Livingroom_Light_Hue4_Color"),
        ItemCommandTrigger("pGF_Livingroom_Light_Hue5_Color")
    ]
)
class HueColorIndividual:
    @staticmethod
    def isUnrelatedEventSource(event):
        return event.getSource() in ["org.openhab.core.autoupdate.optimistic", "org.openhab.core.automation.module.script"]

    def execute(self, module, input):
        if HueColorIndividual.isUnrelatedEventSource(input['event']):
            return

        Registry.getItem("pGF_Livingroom_Light_Hue_Scene").postUpdateIfDifferent("")
