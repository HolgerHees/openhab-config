from openhab import rule, Registry
from openhab.triggers import ItemStateChangeTrigger, ItemStateCondition

from shared.toolbox import ToolboxHelper
from shared.notification import NotificationHelper

from custom.presence import PresenceHelper
from custom.voice import VoiceAssistentHelper

from datetime import datetime, timedelta

import scope


@rule(
    conditions = [
        ItemStateCondition("pOther_Manual_State_Security_Notify", operator="=", state=scope.ON ),
        ItemStateCondition("pOther_Presence_State", operator="=", state=PresenceHelper.STATE_AWAY )
    ]
)
class AwayAlerts:
    def __init__(self):
        self.last_notification = {}  # (Item, offen/zu) -> Zeitpunkt der letzten Meldung.

    def buildTriggers(self):
        triggers = []
        for item in Registry.getItem("gOpeningcontacts").getAllMembers():
            triggers.append(ItemStateChangeTrigger(item.getName()))
        for item in Registry.getItem("gSensor_Indoor").getAllMembers():
            triggers.append(ItemStateChangeTrigger(item.getName()))
        return triggers

    def execute(self, module, input):
        item_name = input['event'].getItemName()

        # Other main door events are handled inside presence detection.
        if item_name in ["pGF_Corridor_Openingcontact_Door_State","pGF_Garage_Openingcontact_Door_Streetside_State"]:
            return

        item = Registry.getItem(item_name)
        isOpen = input['event'].getItemState() == scope.OPEN

        if "pGF_Livingroom_Openingcontact_Window_Terrace_State" == item_name:
            msg = "Terrassentür {}".format( "offen" if isOpen else "geschlossen" )
        elif "pToolshed_Openingcontact_Door_State" == item_name:
            msg = "Schuppentür {}".format( "offen" if isOpen else "geschlossen" )
        elif "pToolshed_Openingcontact_Window_State" == item_name:
            msg = "Schuppenfenster {}".format( "offen" if isOpen else "geschlossen" )
        elif "pGF_Garage_Openingcontact_Door_Garden_State" == item_name:
            msg = "Werkstatttür zum Garten {}".format( "offen" if isOpen else "geschlossen" )
        elif ToolboxHelper.isMember(item_name, "gGF_Sensor_Window"):
            msg = "Fenster im Erdgeschoss {}".format( "offen" if isOpen else "geschlossen" )
        elif ToolboxHelper.isMember(item_name, "gFF_Sensor_Window"):
            msg = "Fenster im Obergeschoss {}".format( "offen" if isOpen else "geschlossen" )
        elif ToolboxHelper.isMember(item_name, "gSensor_Indoor"):
            if not isOpen:
                return
            if item_name == "pGF_Corridor_Motiondetector_State":
                msg = "Bewegung im Flur unten erkannt"
            elif item_name == "pFF_Corridor_Motiondetector_State":
                msg = "Bewegung im Flur oben erkannt"
            elif item_name == "pGF_Livingroom_Motiondetector_State":
                msg = "Bewegung im Wohnzimmer erkannt"
            else:
                msg = "Unbekannter Bewegungsmelder {}".format(item_name)
        else:
            msg = "{} {}".format(item.getLabel(), "offen" if isOpen else "geschlossen")
            self.logger.warn("Unerwartetes Item Event {}".format(item_name))

        now = datetime.now().astimezone()
        key = (item_name, isOpen)
        last = self.last_notification.get(key)
        if last is None or (now - last).total_seconds() >= 300:
            if "Motiondetector" in item_name:
                NotificationHelper.sendNotificationToAllAdmins(NotificationHelper.PRIORITY_ALERT, "Alarm", "{}".format(msg))
            else:
                NotificationHelper.sendNotification(NotificationHelper.PRIORITY_ALERT, "Alarm", "{}".format(msg))
            self.last_notification[key] = now
            self.logger.info("AwayAlert: {}".format(msg))
        else:
            self.logger.info("AwayAlert gedrosselt: {}".format(msg))

@rule(
    conditions = [
        ItemStateCondition("pOther_Manual_State_Security_Notify", operator="=", state=scope.ON ),
        ItemStateCondition("pOther_Presence_State", operator="=", state=PresenceHelper.STATE_SLEEPING )
    ]
)
class SleepAlerts:
    def buildTriggers(self):
        triggers = []
        for item in Registry.getItem("gOpeningcontacts").getAllMembers():
            triggers.append(ItemStateChangeTrigger(item.getName(), state = scope.OPEN))
        return triggers

    def execute(self, module, input):
        item_name = input['event'].getItemName()

        if item_name == "pGF_Corridor_Openingcontact_Door_State":
            msg = "Die Haustür wurde unerwartet geöffnet"
        elif "pGF_Livingroom_Openingcontact_Window_Terrace_State" == item_name:
            msg = "Die Terrassentür wurde unerwartet geöffnet"
        elif item_name == "pGF_Garage_Openingcontact_Door_Streetside_State":
            msg = "Die Werkstatttür zur Straße wurde unerwartet geöffnet"
        elif item_name == "pGF_Garage_Openingcontact_Door_Garden_State":
            msg = "Die Werkstatttür zum Garten wurde unerwartet geöffnet"
        elif item_name == "pToolshed_Openingcontact_Door_State":
            msg = "Schuppentür wurde unerwartet geöffnet"
        elif item_name == "pToolshed_Openingcontact_Window_State":
            msg = "Schuppenfenster wurde unerwartet geöffnet"
        elif ToolboxHelper.isMember(item_name, "gGF_Sensor_Window"):
            msg = "Fenster im Erdgeschoss unerwartet geöffnet"
        elif ToolboxHelper.isMember(item_name, "gFF_Sensor_Window"):
            msg = "Fenster im Obergeschoss unerwartet geöffnet"
        else:
            msg = "Unbekanntes Fenster oder Tür unerwartet geöffnet"
            self.logger.error("{}: {}".format(msg, item_name))

        # Push zuerst – darf nicht an einem TTS-Fehler scheitern
        NotificationHelper.sendNotification(NotificationHelper.PRIORITY_INFO, "Alarm", msg)

        try:
            if ToolboxHelper.isMember(item_name, "gFF_Sensor_Window"):
                VoiceAssistentHelper.sendTTS(msg, location = "lFF_Bedroom", effects = VoiceAssistentHelper.EFFECT_WISPER)
            else:
                VoiceAssistentHelper.sendTTS(msg, location = "lFF_Bedroom", priority = NotificationHelper.PRIORITY_ALERT)
        except Exception as e:
            self.logger.error("TTS failed for '{}': {}".format(msg, e))
