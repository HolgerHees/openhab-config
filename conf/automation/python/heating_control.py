from datetime import datetime, timedelta

from openhab import rule, Registry
from openhab.triggers import GenericCronTrigger, ItemStateChangeTrigger

from custom.weather import WeatherHelper
from custom.suncalculation import SunRadiation
from custom.sunprotection import SunProtectionHelper
from custom.presence import PresenceHelper

from custom.heating.model.house import Slot, Direction
from custom.heating import Heating, HeatingLogHelper
from custom.heating import BuildingConfig
from custom.heating import HeatingHelper
from custom.ventilation import VentilationHelper

import scope


heating = Heating(
    building = BuildingConfig,

    data_item_name = "pGF_Utilityroom_Heatpump_Data",

    forecast_cloud_cover_item_name = "pOutdoor_WeatherService_Cloud_Cover",
    forecast_temperature_item_name = "pOutdoor_WeatherService_Temperature",

    ventilation_volume_item_name = "pGF_Utilityroom_Ventilation_Clime_Outgoing_Airflow",
    ventilation_outgoing_temperature_item_name = "pGF_Utilityroom_Ventilation_Extract_Temperature", #"pGF_Utilityroom_Ventilation_Outdoor_Outgoing_Temperature"
    ventilation_incoming_temperature_item_name = "pGF_Utilityroom_Ventilation_Supply_Temperature", #"pGF_Utilityroom_Ventilation_Outdoor_Incoming_Temperature"

    heating_state_item_name = "pGF_Utilityroom_Heatpump_HK2_State",
    heating_temperature_pipe_out_item_name = "pGF_Utilityroom_Heatpump_HK2_Temperature_Pipe_Out",
    heating_temperature_pipe_in_item_name = "pGF_Utilityroom_Heatpump_HK2_Temperature_Pipe_In",

    presence_status_item_name = "pOther_Presence_State",
    heating_reduction_item_name = "pOther_Manual_State_Heating",

    temperature_sensor_item_name_placeholder = "p{}_Air_Sensor_Temperature_Value",
    temperature_target_item_name_placeholder = "p{}_Temperature_Desired",

    heating_hk_item_name_placeholder = "p{}_Heating_HK",
    heating_circuit_item_name_placeholder = "p{}_Heating_Circuit",
#    heating_buffer_item_name_placeholder = "p{}_Heating_Charged",
    heating_demand_item_name_placeholder = "p{}_Heating_Demand",
    heating_unexplained_power_item_name_placeholder = "p{}_Heating_Unexplained_Power",
    heating_injected_power_item_name_placeholder = "p{}_Heating_Injected_Power"
)

@rule(
    triggers = [
       GenericCronTrigger("0 10 * * * ?")
    ]
)
class HeatingForecastRefresh:
    def execute(self, module, input):
        heating.refreshForecastInterval()
@rule(
    triggers = [
        # refresh heating ventile twice per week
        #GenericCronTrigger("*/15 * * * * ?"),
        GenericCronTrigger("0 */10 1 ? * MON,FRI"),
        GenericCronTrigger("0 0 2 ? * MON,FRI")
    ]
)
class Ventile:
    maintenanceMode = {}

    def checkCircuit(self, now, circuitName):
        circuitItem = Registry.getItem(circuitName)
        if now.hour == 2:
            if circuitName not in Ventile.maintenanceMode:
                return
            circuitItem.sendCommand(Ventile.maintenanceMode[circuitName])
            del Ventile.maintenanceMode[circuitName]
        elif circuitItem.getLastStateChange() is None or circuitItem.getLastStateChange() < now - timedelta(hours=24):
            Ventile.maintenanceMode[circuitName] = circuitItem.getState()
            circuitItem.sendCommand(scope.ON if circuitItem.getState() == scope.OFF else scope.OFF)

    def execute(self, module, input):
        now = datetime.now().astimezone()
        for room in heating.getBuilding().getHeatedRooms():
            self.checkCircuit(now, heating.getHeatingCircuitItemName(room.getName()))
            if room.hasAdditionalRadiator():
                self.checkCircuit(now, heating.getHeatingHKItemName(room.getName()))

@rule(
    triggers = [
        ItemStateChangeTrigger("pGF_Utilityroom_Ventilation_Mode")
    ]
)
class HeatingModeControl:
    def execute(self, module, input):
        if Registry.getItemState("pGF_Utilityroom_Heatpump_Mode").intValue() == HeatingHelper.STATE_MODE_MANUAL:
            return

        is_cooling = Registry.getItemState("pGF_Utilityroom_Ventilation_Mode").intValue() == VentilationHelper.STATE_MODE_COOLING
        Registry.getItem("pGF_Utilityroom_Heatpump_Mode").postUpdateIfDifferent(HeatingHelper.STATE_MODE_SUSPENDED if is_cooling else HeatingHelper.STATE_MODE_HEATING)

@rule(
    triggers = [
        GenericCronTrigger("0 0 9,20 * * ?"),
        ItemStateChangeTrigger("pOther_Presence_State", state=PresenceHelper.STATE_PRESENT, previous_state=PresenceHelper.STATE_MAYBE_SLEEPING),
        ItemStateChangeTrigger("pOther_Presence_State", state=PresenceHelper.STATE_PRESENT, previous_state=PresenceHelper.STATE_SLEEPING),
        ItemStateChangeTrigger("pOther_Manual_State_Traveling")
    ]
)
class WarmWaterControl:
    def execute(self, module, input):
        # Travel
        if Registry.getItemState("pOther_Manual_State_Traveling") == scope.ON:
            Registry.getItem("pGF_Utilityroom_Heatpump_WW_Reduced").sendCommandIfDifferent(scope.ON)
        else:
            now = datetime.now().astimezone()

            # Evening
            if now.hour >= 20:
                Registry.getItem("pGF_Utilityroom_Heatpump_WW_Reduced").sendCommandIfDifferent(scope.ON)
            # Wakeup
            elif input['event'].getType() == "ItemStateChangedEvent" and input['event'].getItemName() == "pOther_Presence_State":
                Registry.getItem("pGF_Utilityroom_Heatpump_WW_Reduced").sendCommandIfDifferent(scope.OFF)
            # A heatup will happen with the wakup event or latest after 9
            elif now.hour >= 9:
                Registry.getItem("pGF_Utilityroom_Heatpump_WW_Reduced").sendCommandIfDifferent(scope.OFF)





@rule(
    triggers = [
        GenericCronTrigger("15 * * * * ?"),
#        GenericCronTrigger("*/15 * * * * ?"),
#        ItemStateChangeTrigger("pOther_Manual_State_Traveling"),
#        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_Mode"),
#        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_HK2_State")
    ]
#    , profile_code=True
)
class MainControl:
    NM_INACTIVE = 0
    NM_PRE_ACTIVE = 1
    NM_FULL_ACTIVE = 2

    def setHeatingCircuitControlStates(self, hk_reduced_state, hk_blocked_state, hk_heating_blocked_state, hk2_demand_state, hk_night_mode):
        if Registry.getItem("pGF_Utilityroom_Heatpump_HK_Reduced").sendCommandIfDifferent(hk_reduced_state):
            self.logger.info(f"Heatpump: Switch 'HK Reduced' to {hk_reduced_state}")
        if Registry.getItem("pGF_Utilityroom_Heatpump_HK_Blocked").sendCommandIfDifferent(hk_blocked_state):
            self.logger.info(f"Heatpump: Switch 'HK Blocked' to {hk_blocked_state}")
        if Registry.getItem("pGF_Utilityroom_Heatpump_HK_Heating_Blocked").sendCommandIfDifferent(hk_heating_blocked_state):
            self.logger.info(f"Heatpump: Switch 'HK Heating Blocked' to {hk_heating_blocked_state}")
        if Registry.getItem("pGF_Utilityroom_Heatpump_HK2_Demand").postUpdateIfDifferent(hk2_demand_state):
            self.logger.info(f"Heatpump: Switch 'HK2 Demand' to {hk2_demand_state}")
        if Registry.getItem("pGF_Utilityroom_Heatpump_HK_Night_Mode").postUpdateIfDifferent(hk_night_mode):
            self.logger.info(f"Heatpump: Switch 'HK Night Mode' to {hk_night_mode}")

    def setHeatingControl(self, now, current_hk_night_mode):
        heated_room_states = heating.getHeatedRoomStates()
        requested_volume = sum(room.getHeatingVolume() for _, room, state in heated_room_states if state.hasDemand())
        nightmode_volume = sum(room.getHeatingVolume() for _, room, state in heated_room_states if state.isNightModePossible())
        is_full_night_mode = all(state.isNightModePossible() for _, _, state in heated_room_states)

        hk_reduced_state = scope.ON if Registry.getItemState("pOther_Manual_State_Traveling") == scope.ON else scope.OFF

        # Night Mode Activated
        if is_full_night_mode:
            hk2_demand = False
            hk_night_mode = MainControl.NM_FULL_ACTIVE

            hk_blocked_state = scope.ON
            hk_heating_blocked_state = scope.ON
        else:
            hk2_demand = requested_volume > 0
            if current_hk_night_mode == MainControl.NM_PRE_ACTIVE:
                hk_night_mode = MainControl.NM_PRE_ACTIVE if nightmode_volume > 0.0 else MainControl.NM_INACTIVE
            else:
                hk_night_mode = MainControl.NM_PRE_ACTIVE if nightmode_volume > heating.getBuilding().getTotalHeatingVolume() * 0.7 else MainControl.NM_INACTIVE

            # CONTROL STATES
            hk_blocked_state = scope.ON if not hk2_demand else scope.OFF
            hk_heating_blocked_state = scope.ON if not hk2_demand or hk_night_mode == MainControl.NM_PRE_ACTIVE else scope.OFF

        # Min Runtime Check
        if ( \
              (hk_blocked_state == scope.ON and hk_blocked_state != Registry.getItemState("pGF_Utilityroom_Heatpump_HK_Blocked")) \
              or
              (hk_heating_blocked_state == scope.ON and hk_heating_blocked_state != Registry.getItemState("pGF_Utilityroom_Heatpump_HK_Heating_Blocked"))
           ) \
           and \
           Registry.getItemState("pGF_Utilityroom_Heatpump_HW_State") == scope.ON and Registry.getItem("pGF_Utilityroom_Heatpump_HW_State").getLastStateChange() > now - timedelta(minutes=30):
            self.logger.info("Heatpump: MIN RUNTIME FORCED")
            hk2_demand = requested_volume > 0
            hk_blocked_state = scope.ON if not hk2_demand else scope.OFF
            hk_heating_blocked_state = scope.OFF
            hk_night_mode = MainControl.NM_INACTIVE

        self.setHeatingCircuitControlStates(hk_reduced_state, hk_blocked_state, hk_heating_blocked_state, scope.ON if hk2_demand else scope.OFF, hk_night_mode)

        return hk2_demand, hk_night_mode

    def calculateHeatingVolume(self):
        if Registry.getItemState("pGF_Utilityroom_Heatpump_HK2_State") == scope.ON:
            active_volume = 0
            for _, room, room_state in heating.getHeatedRoomStates():
                #circuit_item = heating.getHeatingCircuitItemName(room.getName())
                if not room_state.isHeatingCircuitEnabled(): # and circuit_item not in Ventile.maintenanceMode:
                    continue
                active_volume += room_state.getActiveHeatingVolume()
            active_volume = active_volume / 60
        else:
            active_volume = -1

        Registry.getItem("pGF_Utilityroom_Heatpump_HK2_Volumenstrom").postUpdateIfDifferent(active_volume)

    def _switchCircuitVentile(self, item_name, state):
        if item_name not in Ventile.maintenanceMode:
            if Registry.getItem(item_name).sendCommandIfDifferent(state):
                self.logger.info(f"Heatpump: Switch circuit '{item_name}' to '{state}'")
                return "(OFF)" if state == scope.OFF else "(ON)"
            return "OFF" if state == scope.OFF else "ON"
        return "VENTILE"

    def execute(self, module, input):
        self.logger.info("--------: >>>" )

        now = datetime.now().astimezone()

        hk_night_mode = Registry.getItemState("pGF_Utilityroom_Heatpump_HK_Night_Mode").intValue()
        measured_radiation_short_term = WeatherHelper.getSolarPowerStableItemState(10).doubleValue()
        measured_radiation_long_term = WeatherHelper.getSolarPowerStableItemState(30).doubleValue()
        measured_light_level_short_term = WeatherHelper.getLightLevelStableItemState(30).doubleValue()
        measured_light_level_long_term = WeatherHelper.getLightLevelStableItemState(60).doubleValue()

        heating.refreshHeatingInterval(now, WeatherHelper.getTemperatureItemName(), measured_radiation_short_term)

        heating.calculate(hk_night_mode == MainControl.NM_FULL_ACTIVE)

        HeatingLogHelper.logCoolingAndRadiations(self.logger, heating, "FC8     ", Slot.IN_8_HOURS)
        HeatingLogHelper.logCoolingAndRadiations(self.logger, heating, "FC4     ", Slot.IN_4_HOURS)
        HeatingLogHelper.logCoolingAndRadiations(self.logger, heating, "Current ", Slot.CURRENT, measured_radiation_long_term, measured_light_level_long_term)

        if heating.getBuildingState().hasDebugLogs():
            for log in heating.getBuildingState().fetchDebugLogs():
                self.logger.info(log)
            self.logger.info("        : ---" )

        mode = Registry.getItemState("pGF_Utilityroom_Heatpump_Mode").intValue()
        if mode == HeatingHelper.STATE_MODE_MANUAL:
            hk_night_mode = MainControl.NM_INACTIVE
            self.logger.info("Demand  : SKIPPED • MANUAL MODE ACTIVE")
            self.setHeatingCircuitControlStates(scope.OFF, scope.OFF, scope.OFF, scope.OFF, hk_night_mode)
            for room_id, room, room_state in heating.getRoomStates():
                if room_state.isHeatingSupported():
                    Registry.getItem(heating.getHeatingDemandItemName(room.getName())).postUpdateIfDifferent(scope.OFF)
                    #self._switchCircuitVentile(heating.getHeatingCircuitItemName(room.getName()), scope.OFF)
                self.logger.info(f"MANUAL  : {room.getName():<15} • {room_state.heating_target_info}")
            self.logger.info("        : ---" )
        elif mode == HeatingHelper.STATE_MODE_SUSPENDED:
            hk_night_mode = MainControl.NM_INACTIVE
            self.logger.info("Demand  : SKIPPED • SUSPENDED MODE ACTIVE")
            self.setHeatingCircuitControlStates(scope.ON, scope.ON, scope.ON, scope.OFF, hk_night_mode)
            for room_id, room, room_state in heating.getRoomStates():
                if room_state.isHeatingSupported():
                    Registry.getItem(heating.getHeatingDemandItemName(room.getName())).postUpdateIfDifferent(scope.OFF)
                    self._switchCircuitVentile(heating.getHeatingCircuitItemName(room.getName()), scope.OFF)
                    if room.hasAdditionalRadiator():
                        self._switchCircuitVentile(heating.getHeatingHKItemName(room.getName()), scope.OFF)
                self.logger.info(f"SUSPEND : {room.getName():<15} • {room_state.heating_target_info}")
            self.logger.info("        : ---" )
        elif mode == HeatingHelper.STATE_MODE_HEATING: # heating
            hk2_demand, _hk_night_mode = self.setHeatingControl(now, hk_night_mode)
            is_night_mode_full_active = _hk_night_mode == MainControl.NM_FULL_ACTIVE

            for room_id, room, room_state in heating.getRoomStates():
                if room_state.isHeatingSupported():
                    _room_heating_demand = not is_night_mode_full_active and room_state.hasDemand()

                    # *** PERSIST HEATING DEMAND ***
                    Registry.getItem(heating.getHeatingDemandItemName(room_id)).postUpdateIfDifferent(scope.ON if _room_heating_demand else scope.OFF)

                    # *** CONTROL CIRCUITS AND HK ***
                    circuit_state = scope.ON if _room_heating_demand else scope.OFF
                    circuit_state_msg = self._switchCircuitVentile(heating.getHeatingCircuitItemName(room_id), circuit_state)

                    self.logger.info(f"{circuit_state_msg:>7} : {room_id:<15} • {room_state.heating_target_info}")

                    if room.hasAdditionalRadiator():
                        self._switchCircuitVentile(heating.getHeatingHKItemName(room_id), scope.ON if _room_heating_demand and room_state.isEarlyMode() else scope.OFF)
                else:
                    self.logger.info(f"{'':>7} : {room_id:<15} • {room_state.heating_target_info}")

            self.logger.info("        : ---" )
            # *************************************************

            last_heating_demand_change = Registry.getItem("pGF_Utilityroom_Heatpump_HK_Night_Mode" if is_night_mode_full_active else "pGF_Utilityroom_Heatpump_HK2_Demand").getLastStateChange() # can be "getLastStateUpdate" datetime, because it is changed only from heating rule
            last_change_before_in_minutes = int((now - last_heating_demand_change).total_seconds() / 60)

            if last_change_before_in_minutes < 60 * 24:
                last_heating_change_formatted = last_heating_demand_change.strftime("%H:%M")

                hours, minutes = divmod(last_change_before_in_minutes, 60)
                last_change_before_formatted = f"{hours} hours and {minutes} minutes"
            else:
                last_heating_change_formatted = last_heating_demand_change.strftime("%d.%m. %H:%M")

                days, minutes = divmod(last_change_before_in_minutes, 60 * 24)
                hours, minutes = divmod(minutes, 60)
                last_change_before_formatted = f"{days} days and {hours} hours"

            if is_night_mode_full_active:
                self.logger.info(f"Demand  : Suspended mode since {last_change_before_formatted} ago ({last_heating_change_formatted})")
            else:
                self.logger.info(f"Demand  : {"ON" if hk2_demand else "OFF"} since {last_change_before_formatted} ago ({last_heating_change_formatted})")
            # ****************************"""

            hk_night_mode = _hk_night_mode

        self.calculateHeatingVolume()

        self.setSunStates(now, heating, measured_radiation_short_term, measured_radiation_long_term, measured_light_level_short_term, measured_light_level_long_term)

        self.logger.info(f"Heatpump: HK reduced: {Registry.getItemState("pGF_Utilityroom_Heatpump_HK_Reduced")} • HK blocked: {Registry.getItemState("pGF_Utilityroom_Heatpump_HK_Blocked")} • HK heating blocked: {Registry.getItemState("pGF_Utilityroom_Heatpump_HK_Heating_Blocked")} • WW blocked: {Registry.getItemState("pGF_Utilityroom_Heatpump_WW_Reduced")} • NM {hk_night_mode}")

        self.logger.info("--------: <<<" )

    def setSunStates(self, now, heating, measured_radiation_short_term, measured_radiation_long_term, measured_light_level_short_term, measured_light_level_long_term):
        building_state = heating.getBuildingState()
        cr = heating.outdoor_data[Slot.CURRENT]
        cr4 = heating.outdoor_data[Slot.IN_4_HOURS]
        cr8 = heating.outdoor_data[Slot.IN_8_HOURS]

        cloud_cover = cr.getCloudCover()

        _sun_east_radiation, _sun_south_radiation, _sun_west_radiation, _sun_radiation, _sun_debug_info = SunRadiation.getSunPowerPerHour(now.timestamp(), cloud_cover, measured_radiation_long_term)
        effective_radiations = {
            Direction.EAST: [cr.getSunEastRadiation() / 60.0, _sun_east_radiation / 60.0],
            Direction.SOUTH: [cr.getSunSouthRadiation() / 60.0, _sun_south_radiation / 60.0],
            Direction.WEST: [cr.getSunWestRadiation() / 60.0, _sun_west_radiation / 60.0]
        }

        #self.logger.info("Gemessen Avg 30 min until {}: {} {}".format(offset,effective_south_radiation_long_term, effective_west_radiation_long_term))

        current_outdoor_temperature = cr.getTemperature()
        current_outdoor_temperature4 = cr4.getTemperature()
        current_outdoor_temperature8 = cr8.getTemperature()

        fallback_target_temperature = building_state.getRoomState("GF_Livingroom").getTargetTemperature()

        #self.logger.info("{} {}".format(measured_radiation_short_term,measured_radiation_long_term))

        # terrace radiation
        effective_radiation_short_term, effective_radiation_long_term = effective_radiations[Direction.WEST]

        # use same azimut and elevation as heating calculation
        azimut, elevation, min_elevation, _ = SunRadiation.getSunData(now.timestamp())
        if elevation >= min_elevation:
            if azimut >= 120:
                # glare protection during workdays
                needed_sunprotection = azimut >= 180 \
                    and measured_light_level_short_term > 15000 and measured_light_level_long_term > 15000 \
                    and now.weekday() <= 4 and Registry.getItemState("pOther_Presence_Sandra_State") == scope.ON
                if not needed_sunprotection:
                    # hot stone protection
                    needed_sunprotection = effective_radiation_long_term > 8.0 and (current_outdoor_temperature > 26 or current_outdoor_temperature4 > 26)
                    if not needed_sunprotection:
                        # hot room protection (only above 18°C)
                        target_room_temperature = fallback_target_temperature
                        current_room_temperature = building_state.getRoomState("GF_Livingroom").getCurrentTemperature()
                        needed_sunprotection = self.isTooWarm(effective_radiation_short_term, current_outdoor_temperature, current_outdoor_temperature4, current_room_temperature, target_room_temperature )

                if needed_sunprotection:
                    if Registry.getItem("pOther_Automatic_State_Sunprotection_Terrace").postUpdateIfDifferent(SunProtectionHelper.STATE_TERRACE_CLOSED):
                        self.logger.info(f"DEBUG: SP switching 2 • Terrace • {effective_radiation_short_term:<0.1f} ({effective_radiation_long_term:<0.1f}) W/m² • {int(measured_light_level_short_term)} ({int(measured_light_level_long_term)}) lux")
                elif Registry.getItemState("pOther_Automatic_State_Sunprotection_Terrace").intValue() == SunProtectionHelper.STATE_TERRACE_OPEN:
                    Registry.getItem("pOther_Automatic_State_Sunprotection_Terrace").postUpdate(SunProtectionHelper.STATE_TERRACE_MAYBE_CLOSED)
                    self.logger.info(f"DEBUG: SP switching 1 • Terrace • {effective_radiation_short_term:<0.1f} ({effective_radiation_long_term:<0.1f}) W/m² • {int(measured_light_level_short_term)} ({int(measured_light_level_long_term)}) lux")
        elif azimut > 260.00:
            #if Registry.getItemState("pOther_Automatic_State_Sunprotection_Terrace").intValue() == SunProtectionHelper.STATE_TERRACE_OPEN:
            if Registry.getItem("pOther_Automatic_State_Sunprotection_Terrace").postUpdateIfDifferent(SunProtectionHelper.STATE_TERRACE_OPEN):
                self.logger.info("DEBUG: SP switching 0 • Terrace")

        for room in heating.getBuilding().getRooms():
            room_state = building_state.getRoomState(room.getName())

            target_room_temperature = fallback_target_temperature if room.getHeatingVolume() is None else room_state.getTargetTemperature()

            for transition in room.transitions:
                if not transition.isWindow() or transition.getRadiationArea() is None or transition.getSunProtectionItem() is None:
                    continue

                #if current_outdoor_temperature < target_room_temperature and current_outdoor_temperature4 < target_room_temperature and current_outdoor_temperature8 < target_room_temperature:
                #    Registry.getItem(transition.getSunProtectionItem()).postUpdateIfDifferent(scope.OFF )
                #    continue

                current_room_temperature = room_state.getCurrentTemperature()

                _effective_radiation_short_term, _effective_radiation_long_term = effective_radiations.get(transition.getDirection(), (0, 0))

                if Registry.getItemState(transition.getSunProtectionItem()) == scope.ON:
                    radiationTooLow = (_effective_radiation_short_term < 2.0 and _effective_radiation_long_term < 2.0)

                    roomTemperatureTooCold = current_room_temperature < target_room_temperature - 0.7

                    radiationNotWayTooHigh = (_effective_radiation_short_term < 12.0 and  _effective_radiation_long_term < 12.0)
                    itsGettingColderAndRoomIsNotWarmEnoughForIt = ( \
                        current_outdoor_temperature < target_room_temperature - 0.2 \
                        and \
                        current_outdoor_temperature4 < target_room_temperature - 0.2 \
                        and \
                        current_room_temperature < target_room_temperature + ( 1.8 if radiationNotWayTooHigh else 0.8 ) \
                    )

                    if radiationTooLow or roomTemperatureTooCold or itsGettingColderAndRoomIsNotWarmEnoughForIt:
                        if Registry.getItem(transition.getSunProtectionItem()).getLastStateUpdate() < now - timedelta(minutes=60):
                            Registry.getItem(transition.getSunProtectionItem()).postUpdate(scope.OFF)
                            self.logger.info(f"DEBUG: SP switching OFF • {room.getName()} {_effective_radiation_short_term} {_effective_radiation_long_term}")
                        else:
                            self.logger.info(f"DEBUG: SP skipped OFF • {room.getName()} {_effective_radiation_short_term} {_effective_radiation_long_term}")
                else:
                    #self.logger.info("{} {}".format(room.getName(),_effective_radiation_short_term))
                    #self.logger.info("{} {}".format(radiation_too_high,room_temperature_too_warm))
                    #self.logger.info("{} {}".format(current_room_temperature,target_room_temperature))
                    #self.logger.info("{} {}".format(current_outdoor_temperature,current_outdoor_temperature4))

                    tooWarm = self.isTooWarm(_effective_radiation_short_term, current_outdoor_temperature, current_outdoor_temperature4, current_room_temperature, target_room_temperature )
                    if tooWarm:
                        if Registry.getItem(transition.getSunProtectionItem()).getLastStateUpdate() < now - timedelta(minutes=30):
                            Registry.getItem(transition.getSunProtectionItem()).postUpdate(scope.ON)
                            self.logger.info(f"DEBUG: SP switching ON • {room.getName()} {_effective_radiation_short_term} {_effective_radiation_long_term}")
                        else:
                            self.logger.info(f"DEBUG: SP skipped ON • {room.getName()} {_effective_radiation_short_term} {_effective_radiation_long_term}")

    def isTooWarm( self, effective_radiation_short_term, current_outdoor_temperature, current_outdoor_temperature4, current_room_temperature, target_room_temperature ):
        if current_outdoor_temperature <= 18 and current_outdoor_temperature4 <= 18:
            return False

        radiation_too_high = effective_radiation_short_term > 5.0

        room_temperature_too_warm = current_room_temperature > target_room_temperature - 0.5

        radiation_way_too_high = effective_radiation_short_term > 15.0
        its_getting_warmer_or_room_is_way_too_warm = ( \
            current_outdoor_temperature > target_room_temperature \
            or \
            current_outdoor_temperature4 > target_room_temperature \
            or \
            current_room_temperature > target_room_temperature + ( 2.0 if not radiation_way_too_high else 1.0 ) \
        )
        return radiation_too_high and room_temperature_too_warm and its_getting_warmer_or_room_is_way_too_warm

