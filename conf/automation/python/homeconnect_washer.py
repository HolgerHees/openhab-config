from openhab import rule, Registry, logger
from openhab.triggers import ItemStateChangeTrigger
from openhab.actions import Transformation

from shared.notification import NotificationHelper

import scope


@rule(
    triggers = [
        ItemStateChangeTrigger("pGF_Utilityroom_Washer_RemainingProgramTimeState"),
        ItemStateChangeTrigger("pGF_Utilityroom_Washer_OperationState")
    ]
)
class Message:
    def execute(self, module, input):
        previous_state = input['event'].getOldItemState()
        if isinstance(previous_state, scope.UnDefType):
            return

        # *** PROGRESS ***
        current_mode = input['event'].getItemState() if input['event'].getItemName() == "pGF_Utilityroom_Washer_OperationState" else Registry.getItemState("pGF_Utilityroom_Washer_OperationState")
        if isinstance(current_mode, scope.UnDefType):
            return

        mode = Transformation.transform("MAP", "homeconnect_operation.map", current_mode.toString() )
        msg = "{}".format(mode)

        current_runtime = input['event'].getItemState() if input['event'].getItemName() == "pGF_Utilityroom_Washer_RemainingProgramTimeState" else Registry.getItemState("pGF_Utilityroom_Washer_RemainingProgramTimeState")
        if not isinstance(current_runtime, scope.UnDefType) and current_runtime.intValue() > 0 and current_mode.toString() in ['Pause','DelayedStart','Run']:
            msg = "{}, {} min.".format(msg, round(current_runtime.intValue() / 60))

        Registry.getItem("pGF_Utilityroom_Washer_Message").postUpdateIfDifferent(msg)

@rule(
    triggers = [
        ItemStateChangeTrigger("pGF_Utilityroom_Washer_OperationState", state="Finished")
    ]
)
class Notification:
    def execute(self, module, input):
        NotificationHelper.sendNotification(NotificationHelper.PRIORITY_NOTICE, "Waschmaschine", "Wäsche ist fertig" )

@rule(
    triggers = [
        ItemStateChangeTrigger("pGF_Utilityroom_Washer_DrumCleanState",state=scope.ON, previous_state=scope.OFF)
    ]
)
class DrumCleanNotification:
    def execute(self, module, input):
        NotificationHelper.sendNotification(NotificationHelper.PRIORITY_INFO, "Waschmaschine", "Trommelreinigung nötig" )

