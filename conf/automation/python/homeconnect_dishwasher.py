from openhab import rule, Registry, logger
from openhab.triggers import ItemStateChangeTrigger
from openhab.actions import Transformation

from shared.notification import NotificationHelper
from shared.user import UserHelper

import scope


@rule(
    triggers = [
        ItemStateChangeTrigger("pGF_Kitchen_Dishwasher_RemainingProgramTimeState"),
        ItemStateChangeTrigger("pGF_Kitchen_Dishwasher_OperationState")
    ]
)
class Message:
    def execute(self, module, input):
        operation = Registry.getItemState("pGF_Kitchen_Dishwasher_OperationState")
        if isinstance(operation, scope.UnDefType):
            return

        mode = Transformation.transform("MAP", "homeconnect_operation.map", operation.toString() )
        msg = "{}".format(mode)

        runtime = Registry.getItemState("pGF_Kitchen_Dishwasher_RemainingProgramTimeState")
        if not isinstance(runtime, scope.UnDefType) and runtime.intValue() > 0 and operation.toString() in ['Pause','DelayedStart','Run']:
            msg = "{}, {} min.".format(msg, round(runtime.intValue() / 60))

        Registry.getItem("pGF_Kitchen_Dishwasher_Message").postUpdateIfDifferent(msg)

@rule(
    triggers = [
        ItemStateChangeTrigger("pGF_Kitchen_Dishwasher_OperationState", state="Finished")
    ]
)
class Notification:
    def execute(self, module, input):
        NotificationHelper.sendNotification(NotificationHelper.PRIORITY_NOTICE, "Geschirrspüler", "Geschirr ist fertig", recipients = UserHelper.getPresentUser() )

@rule(triggers = [
        ItemStateChangeTrigger("pGF_Kitchen_Dishwasher_SaltEmptyState",state=scope.ON, previous_state=scope.OFF)
    ]
)
class SaltEmptyNotification:
    def execute(self, module, input):
        NotificationHelper.sendNotification(NotificationHelper.PRIORITY_INFO, "Geschirrspüler", "Salz nachfüllen" )

@rule(
    triggers = [
        ItemStateChangeTrigger("pGF_Kitchen_Dishwasher_RinseEmptyState",state=scope.ON, previous_state=scope.OFF)
    ]
)
class RinseEmptyNotification:
    def execute(self, module, input):
        NotificationHelper.sendNotification(NotificationHelper.PRIORITY_INFO, "Geschirrspüler", "Klarspüler nachfüllen" )

@rule(
    triggers = [
        ItemStateChangeTrigger("pGF_Kitchen_Dishwasher_MachineCareState",state=scope.ON, previous_state=scope.OFF)
    ]
)
class MachineCareNotification:
    def execute(self, module, input):
        NotificationHelper.sendNotification(NotificationHelper.PRIORITY_INFO, "Geschirrspüler", "Reinigungsprogramm nötig" )

