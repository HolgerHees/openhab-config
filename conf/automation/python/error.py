from openhab import rule, Registry
from openhab.triggers import GenericCronTrigger

import scope


@rule(
    triggers = [
        GenericCronTrigger("0 * * * * ?")
    ]
)
class Message:
    def execute(self, module, input):
        items = Registry.getItem("eOther_Error").getAllMembers()
        for item in items:
            state = item.getState()

            if isinstance(state, scope.UnDefType):
                continue

            if len(state.toString()) > 0:
                self.logger.info("STATE: {} - {}".format(item.getLabel(), state))

