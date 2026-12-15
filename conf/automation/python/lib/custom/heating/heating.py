import math
import time

from java.time import ZonedDateTime as Java_ZonedDateTime
from java.time import Instant as Java_Instant
from java.time import ZoneId as Java_ZoneId

from openhab import Registry
from custom.suncalculation import SunRadiation
from custom.heating.model.state import BuildingState, RoomState, OutdoorData
from custom.heating.model.house import ThermalBridgeType, Direction, Slot, UVALUE_AIR

from datetime import datetime, timedelta

import scope


class Heating:
    NIGHT_HOURS = {  # weekdays: (night ends at endet um, night starts at)
        0: (5, 22), 1: (5, 22), 2: (5, 22), 3: (5, 22),
        4: (5, 23), 5: (7, 23), 6: (7, 22),
    }

    GROUND_TEMPERATURES_PER_MONTH = {1: 6, 2: 5, 3: 5.5, 4: 7, 5: 9, 6: 11, 7: 13, 8: 14, 9: 14, 10: 13, 11: 11, 12: 9} # Month / AVG °C

    OPEN_WINDOW_START_DURATION = 15
    OPEN_WINDOW_CLOSE_DURATION = 5
    #LONG_OPEN_WINDOW_START_DURATION = 5

    # To warmup 1 liter of water you need 4,182 Kilojoule
    # 1 Wh == 3,6 kJ
    # 1000 l * 4,182 kJ / 3,6kJ = 1161,66666667
    HEATING_REFERENCE_ENERGY = 1162 # per Watt je m³/K

    HEATING_CURVE_START_TEMPERATURE = 25
    HEATING_CURVE_SLOPE = 0.3

    OPEN_WINDOW_U_VALUE = ThermalBridgeType( uValue=10.0, uOffset=0.1 ).getUValue()

    OBSERVER_TARGET_OVERLOAD = 0.2
    OBSERVER_TAU_H = 1.0 # Glättung über ca. 1 Stunde

    PREDICTION_STEP_H = 2 / 60
    PREDICTION_BUILDING_MAX_H = 6
    PREDICTION_PASSIVE_MAX_H = 6
    HEATING_DEMAND_LEAD_MARGIN = timedelta(minutes=10)

    INFINITE_DURATION = timedelta(days=999)
    ZERO_DURATION = timedelta(hours=0)
    NIGHT_MODE_HEATUP_LIMIT = timedelta(hours=3)
    NIGHT_MODE_COOLDOWN_LIMIT = timedelta(hours=2)
    HEATING_DEMAND_MAX_LAG = timedelta(hours=3)   # max. Trägheit der Fußbodenheizung

    def __init__(self,
                 building,
                 data_item_name,
                 forecast_cloud_cover_item_name, forecast_temperature_item_name,
                 ventilation_volume_item_name, ventilation_outgoing_temperature_item_name, ventilation_incoming_temperature_item_name,
                 heating_state_item_name, heating_temperature_pipe_out_item_name, heating_temperature_pipe_in_item_name,
                 presence_status_item_name, heating_reduction_item_name,
                 temperature_sensor_item_name_placeholder, temperature_target_item_name_placeholder,
                 heating_hk_item_name_placeholder, heating_circuit_item_name_placeholder, heating_demand_item_name_placeholder, heating_unexplained_power_item_name_placeholder, heating_injected_power_item_name_placeholder):
        self.building = building

        self.data_item_name = data_item_name

        self.forecast_cloud_cover_item_name = forecast_cloud_cover_item_name
        self.forecast_temperature_item_name = forecast_temperature_item_name

        self.ventilation_volume_item_name = ventilation_volume_item_name
        self.ventilation_outgoing_temperature_item_name = ventilation_outgoing_temperature_item_name
        self.ventilation_incoming_temperature_item_name = ventilation_incoming_temperature_item_name

        self.heating_state_item_name = heating_state_item_name
        self.heating_temperature_pipe_out_item_name = heating_temperature_pipe_out_item_name
        self.heating_temperature_pipe_in_item_name = heating_temperature_pipe_in_item_name

        self.presence_status_item_name = presence_status_item_name
        self.heating_reduction_item_name = heating_reduction_item_name

        self.temperature_sensor_item_name_placeholder = temperature_sensor_item_name_placeholder
        self.temperature_target_item_name_placeholder = temperature_target_item_name_placeholder

        self.heating_hk_item_name_placeholder = heating_hk_item_name_placeholder
        self.heating_circuit_item_name_placeholder = heating_circuit_item_name_placeholder
        self.heating_demand_item_name_placeholder = heating_demand_item_name_placeholder
        self.heating_unexplained_power_item_name_placeholder = heating_unexplained_power_item_name_placeholder
        self.heating_injected_power_item_name_placeholder = heating_injected_power_item_name_placeholder

        self.now = datetime.now().astimezone()
        self.java_now = Java_ZonedDateTime.now()
        self.java_tz = Java_ZoneId.systemDefault()

        self.outdoor_data = {}
        self.outdoor_forecast_points = []
        self.outdoor_forecast_grid = []
        self.refreshForecastInterval()

        self._open_window_contacts = {}

        # Load or initialize state structure
        json_data = Registry.getItemState(self.data_item_name)
        if json_data == scope.NULL or json_data == scope.UNDEF:
            room_states = {}
            for room_id, room in self.building.rooms.items():
                current_temperature = self._getAverageTemperature(self.temperature_sensor_item_name_placeholder.format(room_id))
                room_states[room_id] = RoomState(current_temperature, 0, 0, 0, 0)
            self.building_state = BuildingState(self.now - timedelta(seconds=30), room_states)
        else:
            #print(json_data)
            self.building_state = BuildingState.load(str(json_data))
            room_states = {}
            for room_id, room in self.building.rooms.items():
                room_states[room_id] = self.building_state.room_states[room_id]
            self.building_state.room_states = room_states

    def getHeatingDemandItemName(self, room_id):
        return self.heating_demand_item_name_placeholder.format(room_id)

    def getHeatingCircuitItemName(self, room_id):
        return self.heating_circuit_item_name_placeholder.format(room_id)

    def getHeatingHKItemName(self, room_id):
        return self.heating_hk_item_name_placeholder.format(room_id)

    def getBuildingState(self):
        return self.building_state

    def getBuilding(self):
        return self.building

    def getRoomStates(self, building_state = None):
        return [(room_id, room, (building_state if building_state is not None else self.building_state).room_states[room_id]) for room_id, room in self.building.rooms.items()]

    def getHeatedRoomStates(self):
        return [(room_id, room, self.building_state.room_states[room_id]) for room_id, room in self.building.heated_rooms.items()]

    @staticmethod
    def _interpolateForecast(points, ts):
        if ts <= points[0][0]:
            return points[0][1], points[0][2]
        for (t0, temperature0, cloud0), (t1, temperature1, cloud1) in zip(points, points[1:]):
            if ts <= t1:
                f = (ts - t0) / (t1 - t0)
                return temperature0 + (temperature1 - temperature0) * f, cloud0 + (cloud1 - cloud0) * f
        return points[-1][1], points[-1][2]

    def _getObserverDeadband(self, room):
        _OBSERVER_DEADBAND = round(room.sensorSensitivity / 2, 2) # 0.05 # Temperatursensor Genauigkeit 0.1C°
        OBSERVER_UPPER_DEADBAND = _OBSERVER_DEADBAND - 0.001
        OBSERVER_LOWER_DEADBAND = -_OBSERVER_DEADBAND
        return -_OBSERVER_DEADBAND, _OBSERVER_DEADBAND - 0.001

    def _getAverageTemperature(self, item_name, seconds=120):
        return round(Registry.getItem(item_name).getPersistence("jdbc").averageBetween(self.java_now.minusSeconds(seconds), self.java_now).doubleValue(), 2)

    def refreshForecastInterval(self):
        now_ts = int(datetime.now().timestamp())

        cloud_forecast = Registry.getItem(self.forecast_cloud_cover_item_name).getPersistence("jdbc")
        temperature_forecast = Registry.getItem(self.forecast_temperature_item_name).getPersistence("jdbc")

        start_ts = now_ts - now_ts % 3600   # volle Stunde
        points = []
        for hour in range(1, 11):   # +8 h Slot plus 1 h bis zum nächsten Refresh plus Reserve
            ts = start_ts + hour * 3600
            at = Java_ZonedDateTime.ofInstant(Java_Instant.ofEpochSecond(ts), self.java_tz)
            temperature_state = temperature_forecast.persistedState(at)
            cloud_state_in_octa = cloud_forecast.persistedState(at)
            if temperature_state is None or cloud_state_in_octa is None:
                continue
            points.append((ts, temperature_state.getState().doubleValue(), cloud_state_in_octa.getState().doubleValue()))

        if len(points) >= 2:
            self.outdoor_forecast_points = points

            outdoor_forecast_grid = []
            for ts in range(points[0][0], points[-1][0] + 1, 60):
                temperature, cloud_cover = self._interpolateForecast(points, ts)
                sun_east_radiation, sun_south_radiation, sun_west_radiation, sun_radiation, sun_debug_info = SunRadiation.getSunPowerPerHour(ts, cloud_cover)
                outdoor_forecast_grid.append((ts, OutdoorData(temperature, cloud_cover, sun_east_radiation, sun_south_radiation, sun_west_radiation, sun_radiation, sun_debug_info)))
            self.outdoor_forecast_grid = outdoor_forecast_grid

    def _refreshOutdoorData(self, current_temperature_garden_item_name, current_sun_radiation):
        temperature = self._getAverageTemperature(current_temperature_garden_item_name)
        cloud_cover = Registry.getItemState(self.forecast_cloud_cover_item_name).doubleValue()

        now_ts = int(self.now.timestamp())
        start_ts = now_ts - now_ts % 60   # volle Minute
        next_point = next((p for p in self.outdoor_forecast_points if p[0] > now_ts), None)
        points = [(start_ts, temperature, cloud_cover)] + ([next_point] if next_point is not None else [])
        end_ts = next_point[0] if next_point is not None else start_ts

        outdoor_data = {}
        for ts in range(start_ts, end_ts + 1, 60):
            temperature, cloud_cover = self._interpolateForecast(points, ts)
            sun_east_radiation, sun_south_radiation, sun_west_radiation, sun_radiation, sun_debug_info = SunRadiation.getSunPowerPerHour(ts, cloud_cover, current_sun_radiation)
            outdoor_data[str((ts - start_ts) // 60)] = OutdoorData(temperature, cloud_cover, sun_east_radiation, sun_south_radiation, sun_west_radiation, sun_radiation, sun_debug_info)

        for ts, data in self.outdoor_forecast_grid:
            if ts > end_ts:
                outdoor_data[str((ts - start_ts) // 60)] = data

        if Slot.IN_8_HOURS not in outdoor_data:
            self.building_state.addDebugLog("Forecast", "Missing forecast data")
            last = outdoor_data[max(outdoor_data, key=int)]
            for minute in list(range(0, max(self.PREDICTION_BUILDING_MAX_H, self.PREDICTION_PASSIVE_MAX_H) * 60 + 1, int(round(self.PREDICTION_STEP_H * 60)))) + [int(Slot.IN_4_HOURS), int(Slot.IN_8_HOURS)]:
                outdoor_data.setdefault(str(minute), last)

        self.outdoor_data = outdoor_data

        #print(self.outdoor_data.keys())

    def refreshHeatingInterval(self, now, current_temperature_garden_item_name, current_sun_radiation):
        self.now = now
        self.java_now = Java_ZonedDateTime.now()

        self._refreshOutdoorData(current_temperature_garden_item_name, current_sun_radiation)

        open_window_start_time = self.now - timedelta(minutes=self.OPEN_WINDOW_START_DURATION)
        max_ending_threshold = self.OPEN_WINDOW_CLOSE_DURATION * 60

        # Update room_state structure with current data
        total_enabled_heating_volume = 0.0
        for room_id, room, room_state in self.getRoomStates():
            contact_states = {t.contactItem: Registry.getItemState(t.contactItem) == scope.OPEN for t in room.closeable_transitions}
            room_state.refreshTransitionContactStateMap(contact_states, any(contact_states.values()))

            current_temperature = self._getAverageTemperature(self.temperature_sensor_item_name_placeholder.format(room_id), 300)
            unexplained_power = Registry.getItemState(self.heating_unexplained_power_item_name_placeholder.format(room_id)).doubleValue()
            injected_power = Registry.getItemState(self.heating_injected_power_item_name_placeholder.format(room_id)).doubleValue()

            if room.heatingVolume is not None:
                target_temperature = round(Registry.getItemState(self.temperature_target_item_name_placeholder.format(room_id)).doubleValue(), 2)
                heating_circuit_enabled = Registry.getItemState(self.heating_circuit_item_name_placeholder.format(room_id)) == scope.ON

                if heating_circuit_enabled:
                     total_enabled_heating_volume += room.heatingVolume
            else:
                target_temperature = None
                heating_circuit_enabled = False

            room_state.refreshBufferOffsets(room)

            room_state.refreshHeatingValues(current_temperature, unexplained_power, injected_power, target_temperature, heating_circuit_enabled)

            room_state.refreshOpenTransitionsMap(self._calculateOpenTransitionsMap(room, room_state, open_window_start_time, max_ending_threshold))

            active_areas = {Direction.EAST: 0, Direction.SOUTH: 0, Direction.WEST: 0, Direction.NORTH: 0}
            for transition in room.transitions:
                if not transition.isWindow() or transition.radiationArea is None or transition.direction not in active_areas:
                    continue
                shutter_item = transition.shutterItem
                if shutter_item is not None and Registry.getItemState(shutter_item).intValue() != 0:
                    continue  # Rollladen (teilweise) geschlossen
                active_areas[transition.direction] += transition.radiationArea
            room_state.refreshActiveRadiationAreas(active_areas[Direction.EAST], active_areas[Direction.SOUTH], active_areas[Direction.WEST], active_areas[Direction.NORTH])

        self.building_state.setEnabledHeatingVolume(total_enabled_heating_volume)
        self.building_state.setGroundTemperature(self.GROUND_TEMPERATURES_PER_MONTH[self.now.month])

        ventilation_volume = Registry.getItemState(self.ventilation_volume_item_name)
        if ventilation_volume != scope.NULL and ventilation_volume != scope.UNDEF:
            ventilation_volume = ventilation_volume.intValue()
            ventilation_temperature_incoming = Registry.getItemState(self.ventilation_incoming_temperature_item_name).doubleValue()
        else:
            ventilation_volume = 0
            ventilation_temperature_incoming = None

        self.building_state.setVentilationVolume(ventilation_volume, ventilation_temperature_incoming)

    def _calculateOpenTransitionsMap(self, room, room_state, open_window_start_time, max_ending_threshold):
        open_transitions_map = {}

        # check for open windows (long and short)
        for transition in room.closeable_transitions:
            contact_item_name = transition.contactItem
            open_duration_in_seconds = None
            closed_duration_in_seconds = None

            # *** check open state
            if room_state.transition_contact_state_map[contact_item_name]:
                # *** register open window if it is open long enough
                if contact_item_name not in self._open_window_contacts:
                    open_since = Registry.getItem(contact_item_name).getLastStateChange()
                    if open_since < open_window_start_time:
                        open_duration_in_seconds = (self.now - open_since).total_seconds()
                        self._open_window_contacts[contact_item_name] = open_since
                    else:
                        continue
                else:
                    open_duration_in_seconds = (self.now - self._open_window_contacts[contact_item_name]).total_seconds()
            # *** if the window was open
            elif contact_item_name in self._open_window_contacts:
                # *** check if it is closed long enough to unregister it
                closed_since = Registry.getItem(contact_item_name).getLastStateChange()
                closed_duration_in_seconds = (self.now - closed_since).total_seconds()
                open_duration_in_seconds = (closed_since - self._open_window_contacts[contact_item_name]).total_seconds()
                if closed_duration_in_seconds >= max_ending_threshold: #min(open_duration_in_seconds * 2.0, max_ending_threshold):
                    del self._open_window_contacts[contact_item_name]
                    continue
            else:
                continue

            open_transitions_map[transition] = [open_duration_in_seconds, closed_duration_in_seconds]

        return open_transitions_map

    def calculateLeakAndVentilationEnergy(self, outdoor_temperature, room, room_state, building_state):
        ventilation_energy = 0.0
        if building_state.ventilation_volume > 0:
            scale = building_state.ventilation_volume / self.building.total_ventilation_volume  # Zu-/Abluft nur 3 m³/h Differenz
            room_temperature = room_state.current_temperature

            # Außenluft (nach WRG) -> Raum
            if room.ventilation is not None:
                supplyVolume = room.ventilation.supply
                if supplyVolume is not None:
                    diff = building_state.ventilation_temperature_incoming - room_temperature
                    ventilation_energy += supplyVolume * scale * UVALUE_AIR * diff

            # Überströmluft aus Nachbarräumen -> Raum
            for bound, flow_map_key, _ in room.ventilation_bounds:
                inflow = -self.building.flow_map[flow_map_key]
                if inflow > 0:  # nur zuströmende Luft verändert die Raumenergie
                    diff = building_state.room_states[bound].current_temperature - room_temperature
                    ventilation_energy += inflow * scale * UVALUE_AIR * diff

            # Abluft und abströmende Luft verlassen den Raum mit Raumtemperatur -> kein Beitrag

        leaking_energy = room.leaking_flow_rate * (outdoor_temperature - room_state.current_temperature) if room.has_outer_walls else 0.0

        room_state.setLeakAndVentilationEnergyData(leaking_energy, ventilation_energy)

    def _getOpeningAirspaceEnergy(self, exchange_coefficient, stable_heat_transfer_rate, is_ceiling, room_temperature, bound_temperature):
        diff = bound_temperature - room_temperature   # > 0: Wärme kommt in diesen Raum
        if diff == 0:
            return 0.0
        # CEILING: dieser Raum ist unten / FLOOR: der Nachbar ist unten
        lower_is_warmer = diff < 0 if is_ceiling else diff > 0
        if not lower_is_warmer:
            return stable_heat_transfer_rate * diff
        return exchange_coefficient * math.sqrt(abs(diff)) * diff

    def _getOpeningRoomDoorEnergy(self, exchange_coefficient, room_temperature, bound_temperature):
        diff = bound_temperature - room_temperature   # > 0: Wärme kommt in diesen Raum
        if diff == 0:
            return 0.0
        return exchange_coefficient * math.sqrt(abs(diff)) * diff

    def calculateWindowEnergy(self, outdoor_data, room, room_state, building_state, is_forecast):
        if is_forecast:
            east, south, west = room.total_radiation_east_area, room.total_radiation_south_area, room.total_radiation_west_area
        else:
            east, south, west = room_state.active_radiation_east_area, room_state.active_radiation_south_area, room_state.active_radiation_west_area
        window_radiation = SunRadiation.getWindowSunPowerPerHour(east, outdoor_data.sun_east_radiation) + SunRadiation.getWindowSunPowerPerHour(south, outdoor_data.sun_south_radiation) + SunRadiation.getWindowSunPowerPerHour(west, outdoor_data.sun_west_radiation)

        room_temperature = room_state.current_temperature

        window_energy = 0
        for exchange_coefficient, stable_heat_transfer_rate, is_ceiling, bound in room.opening_airspace_transitions:
            window_energy += self._getOpeningAirspaceEnergy(exchange_coefficient, stable_heat_transfer_rate, is_ceiling, room_temperature, building_state.room_states[bound].current_temperature)

        for exchange_coefficient, bound in room.opening_room_door_transitions:
            window_energy += self._getOpeningRoomDoorEnergy(exchange_coefficient, room_temperature, building_state.room_states[bound].current_temperature)

        for transition, bound in room.room_door_transitions:
            window_energy += transition.heat_transfer_rate * (building_state.room_states[bound].current_temperature - room_temperature)

        for transition, bound in room.other_transitions:
            bound_temperature = outdoor_data.temperature if bound is None else building_state.room_states[bound].current_temperature
            if not is_forecast and transition.contactItem is not None and room_state.transition_contact_state_map[transition.contactItem]:
                window_energy += self.OPEN_WINDOW_U_VALUE * transition.area * (bound_temperature - room_temperature)
            else:
                # TODO maybe increase uValue if rollershutter is closed
                window_energy += transition.heat_transfer_rate * (bound_temperature - room_temperature)

        room_state.setWindowEnergyData(window_energy, window_radiation)

    def calculateOuterWallEnergy(self, outdoor_data, room, room_state):
        floor_energy = room.total_outer_floor_transfer_rate * (self.building_state.ground_temperature - room_state.floor_temperature)
        outdoor_wall_energy = room.total_outer_wall_transfer_rate * (outdoor_data.temperature - room_state.wall_outer_temperature)

        wall_radiation = SunRadiation.getWallSunPowerPerHour(room.total_outer_wall_east_area, outdoor_data.sun_east_radiation)
        wall_radiation += SunRadiation.getWallSunPowerPerHour(room.total_outer_wall_south_area, outdoor_data.sun_south_radiation)
        wall_radiation += SunRadiation.getWallSunPowerPerHour(room.total_outer_wall_west_area, outdoor_data.sun_west_radiation)

        room_state.setOuterEnergyData(floor_energy, outdoor_wall_energy, wall_radiation)

    def calculateDeviceEnergy(self, room, room_state, building_state, is_forecast):
        if is_forecast:
            device_energy = room.total_device_consumption
        else:
            # * Devices (PV, Heatpump, cooling etc) > Volume
            device_energy = room.current_device_consumption # electricity consumption is converted 1:1 into heat
            for callback in room.current_device_consumption_callbacks:
                device_energy += callback(room, room_state, building_state, Registry)
        room_state.setDeviceEnergyData(device_energy)

    def refreshInnerFlows(self, building_state):
        room_states = building_state.room_states
        inner_flows = {}  # room_id -> [floor_flow, wall_flow]
        for room1_id, is_floor1, room2_id, is_floor2, heat_transfer_rate in self.building.inner_wall_slots:
            state1, state2 = room_states[room1_id], room_states[room2_id]
            temperature1 = state1.floor_temperature if is_floor1 else state1.wall_inner_temperature
            temperature2 = state2.floor_temperature if is_floor2 else state2.wall_inner_temperature
            flow = heat_transfer_rate * (temperature2 - temperature1)

            if room1_id not in inner_flows:
                inner_flows[room1_id] = [0.0, 0.0]
            inner_flows[room1_id][0 if is_floor1 else 1] += flow

            if room2_id not in inner_flows:
                inner_flows[room2_id] = [0.0, 0.0]
            inner_flows[room2_id][0 if is_floor2 else 1] -= flow

        for room_id, (floor_flow, wall_flow) in inner_flows.items():
            room_states[room_id].setInnerFloorAndWallEnergyData(floor_flow, wall_flow)

    def refreshFixedInnerFlow(self, room_id, room_state, building_state):
        """Innenflüsse eines Raums gegen feste Nachbartemperaturen aus building_state."""
        flows = [0.0, 0.0]  # [floor, wall]
        for is_floor, heat_transfer_rate, neighbor_id, neighbor_is_floor in self.building.inner_wall_slot_map[room_id]:
            neighbor = building_state.room_states[neighbor_id]
            neighbor_temperature = neighbor.floor_temperature if neighbor_is_floor else neighbor.wall_inner_temperature
            own_temperature = room_state.floor_temperature if is_floor else room_state.wall_inner_temperature
            flows[0 if is_floor else 1] += heat_transfer_rate * (neighbor_temperature - own_temperature)
        room_state.setInnerFloorAndWallEnergyData(*flows)

    # *********** ACTIVE HEATING ************
    def _calculateHeatingRadiation(self, heating_volume_factor, room_heating_volume, circulation_diff):
        pump_volume = room_heating_volume * heating_volume_factor
        # pump_volume / 1000.0 => convert liter => m³
        heating_energy = Heating.HEATING_REFERENCE_ENERGY * (pump_volume / 1000.0) * circulation_diff
        return pump_volume, heating_energy

    def _calculateHeatingData(self, outdoor_temperature):
        # Data are measured
        # actives volumen => factor real volumen
        # 0.75 => x2
        # 12.05 => x1
        # self.building.total_heating_volume => 12.05
        ratio = (((self.building_state.enabled_heating_volume / 60) - 0.75) * 1) / ((self.building.total_heating_volume / 60) - 0.75)
        active_heating_volume_factor = round(max(min(2 - ratio, 2), 1), 2)

        # *** ACTIVE ***
        if Registry.getItemState(self.heating_state_item_name) == scope.ON:
            temperature_pipe_out = Registry.getItemState(self.heating_temperature_pipe_out_item_name).doubleValue()
            temperature_pipe_in = Registry.getItemState(self.heating_temperature_pipe_in_item_name).doubleValue()
            active_heating_circulation_diff = round(max(temperature_pipe_out - temperature_pipe_in, 0), 2)
            active_heating_debug_msg = f"Diff {active_heating_circulation_diff:0.2f}°C • VL {temperature_pipe_out:0.1f}°C • RL {temperature_pipe_in:0.1f}°C"
        else:
            active_heating_circulation_diff = 0
            active_heating_debug_msg = None

        # *** POSSIBLE ***
        temperature_pipe_in = self.HEATING_CURVE_START_TEMPERATURE + 1.5 #sum(temperatures) / float(len(temperatures)) + 1.5
        if outdoor_temperature > self.HEATING_CURVE_START_TEMPERATURE:
            temperature_pipe_out = self.HEATING_CURVE_START_TEMPERATURE
        else:
            temperature_pipe_out = self.HEATING_CURVE_START_TEMPERATURE + ((outdoor_temperature - self.HEATING_CURVE_START_TEMPERATURE) * -1 * self.HEATING_CURVE_SLOPE)
        possible_heating_circulation_diff = max(temperature_pipe_out - temperature_pipe_in, 0)

        return [possible_heating_circulation_diff, active_heating_volume_factor, active_heating_circulation_diff, active_heating_debug_msg]

    def processRoomState(self, outdoor_data, heating_data, room, room_state, building_state, is_forecast):
        self.calculateWindowEnergy(outdoor_data, room, room_state, building_state, is_forecast)

        self.calculateOuterWallEnergy(outdoor_data, room, room_state)

        self.calculateLeakAndVentilationEnergy(outdoor_data.temperature, room, room_state, building_state)

        self.calculateDeviceEnergy(room, room_state, building_state, is_forecast)

        heating_volume = room.heatingVolume
        if heating_volume is not None:
            if heating_data is not None:
                possible_heating_circulation_diff, active_heating_volume_factor, active_heating_circulation_diff, _ = heating_data

                if room_state.heating_circuit_enabled:
                    active_heating_volume, active_heating_radiation = self._calculateHeatingRadiation(active_heating_volume_factor, heating_volume, active_heating_circulation_diff)
                else:
                    active_heating_volume = active_heating_radiation = 0.0

                possible_heating_volume, possible_heating_radiation = self._calculateHeatingRadiation(1, heating_volume, possible_heating_circulation_diff)
            else:
                active_heating_volume = active_heating_radiation = possible_heating_volume = possible_heating_radiation = 0.0

            room_state.setPossibleHeatingData(possible_heating_volume, possible_heating_radiation)
            room_state.setActiveHeatingData(active_heating_volume, active_heating_radiation)

    def processRoomStates(self):
        outdoor_data = self.outdoor_data[Slot.CURRENT]

        heating_data = self._calculateHeatingData(outdoor_data.temperature)

        total_active_heating_volume = 0
        for _, room, room_state in self.getRoomStates():
            self.processRoomState(outdoor_data, heating_data, room, room_state, self.building_state, False)

            if room_state.active_heating_volume is not None:
                total_active_heating_volume += room_state.active_heating_volume

        if heating_data[3] is not None:
            self.building_state.addDebugLog("Heating", f"{heating_data[3]} • Volume {int(round(total_active_heating_volume,0))} m³ • Factor {heating_data[1]}")

        self.refreshInnerFlows(self.building_state)

    def processBufferStep(self, timespan_in_hours, room, room_state, heating_radiation):
        # * Window, Ventilation, Leak > Volume
        room_state.buffer_volume += (room_state.window_energy + room_state.ventilation_energy + room_state.leak_energy) * timespan_in_hours

        # * Devices (PV, Heatpump, cooling etc) > Volume
        room_state.buffer_volume += room_state.device_energy * timespan_in_hours # electricity consumption is converted 1:1 into heat

        if heating_radiation is not None:
            # * Heating > Floor
            room_state.buffer_floor += heating_radiation * timespan_in_hours

        # * Floor > Outside
        room_state.buffer_floor += room_state.outer_floor_energy * timespan_in_hours

        # * Floor <> Ceiling
        room_state.buffer_floor += room_state.inner_floor_energy * timespan_in_hours

        # * Floor <> Volume
        _flow = (room_state.volume_offset - room_state.floor_offset) * room.floor_in_thermal_transfer_coefficient * timespan_in_hours
        room_state.buffer_floor += _flow
        room_state.buffer_volume -= _flow

        if room.has_wall_inner_capacity:
            # * Wall Inner <> Volume
            _flow = (room_state.volume_offset - room_state.wall_inner_offset) * room.wall_inner_in_thermal_transfer_coefficient * timespan_in_hours
            room_state.buffer_inner_wall += _flow
            room_state.buffer_volume -= _flow

            # * Wall Inner > Other Room
            room_state.buffer_inner_wall += (room_state.inner_wall_energy + room_state.window_radiation) * timespan_in_hours
        else:
            # Fallback Floor (e.g. attic with no inner walls)
            room_state.buffer_floor += (room_state.inner_wall_energy + room_state.window_radiation) * timespan_in_hours

        if room.has_wall_outer_capacity:
            # * Wall Outer <> Volume
            _flow = (room_state.volume_offset - room_state.wall_outer_offset) * room.wall_outer_in_thermal_transfer_coefficient * timespan_in_hours
            room_state.buffer_outer_wall += _flow
            room_state.buffer_volume -= _flow

            # * Wall Outer > Outside
            room_state.buffer_outer_wall += (room_state.outer_wall_energy + room_state.outer_wall_radiation) * timespan_in_hours

        room_state.refreshBufferOffsets(room)

    def processBuffer(self):
        timespan_in_hours = max(min((self.now - self.building_state.last_runtime).total_seconds(), 180), 0) / 60 / 60 # max 3 minutes

        for _, room, room_state in self.getRoomStates():
            is_debug = False #room.name == "FF_Corridor"

            #if room_id == "GF_Livingroom":
            #    room_state.buffer_floor = 0
            #    room_state.buffer_volume = 0
            #    room_state.buffer_inner_wall = 0
            #    room_state.buffer_outer_wall = 0

            org_buffer_volume = room_state.buffer_volume
            org_buffer_floor = room_state.buffer_floor
            org_buffer_inner_wall = room_state.buffer_inner_wall
            org_buffer_outer_wall = room_state.buffer_outer_wall

            self.processBufferStep(timespan_in_hours, room, room_state, max(room_state.active_heating_radiation or 0, 0))

            """if is_debug:
                print(f"        : Floor    Capacity {int(round(room.getFloorCapacity(), 0)):>4} W • Offset {room_state.floor_offset:>4.1f} °C • Saldo {_flow_floor_heating + _flow_floor_outside + _flow_floor_volume:0.1f} W")
                print(f"        :          Heating <= {_flow_floor_heating:0.1f} W")
                print(f"        :          {'=>' if _flow_floor_volume < 0 else '<='} Volume:  {_flow_floor_volume:>6.1f} W • {'=>' if _flow_floor_outside < 0 else '<='} Outside: {_flow_floor_outside:>6.1f} W")

                if room.getWallInnerCapacity() > 0:
                    print(f"        : Wall (I) Capacity {int(round(room.getWallInnerCapacity(), 0)):>4} W • Offset {room_state.wall_inner_offset:>4.1f} °C • Saldo {_flow_wall_inner_volume + passive_energy_slot.indoor_wall_energy + passive_energy_slot.window_radiation:0.1f} W")
                    if passive_energy_slot.window_radiation:
                        print(f"        :          <= Sun:     {passive_energy_slot.window_radiation:0.1f} W")
                    print(f"        :          {'=>' if _flow_wall_inner_volume < 0 else '<='} Volume {_flow_wall_inner_volume:>6.1f} W • {'=>' if passive_energy_slot.indoor_wall_energy < 0 else '<='} Wall (I): {passive_energy_slot.indoor_wall_energy:>6.1f} W")
                else:
                    if passive_energy_slot.window_radiation:
                        print(f"        : Floor Fallback <= Sun:     {passive_energy_slot.window_radiation:0.1f} W")
                    print(f"        : Floor Fallback {'=>' if passive_energy_slot.indoor_wall_energy < 0 else '<='} Wall (I): {passive_energy_slot.indoor_wall_energy:>6.1f} W")

                if room.getWallOuterCapacity() > 0:
                    print(f"        : Wall (E) Capacity {int(round(room.getWallOuterCapacity(), 0)):>4} W • Offset {room_state.wall_outer_offset:>4.1f} °C • Saldo {_flow_wall_outer_volume + passive_energy_slot.outdoor_wall_energy + passive_energy_slot.outdoor_wall_radiation:0.1f} W")
                    if passive_energy_slot.outdoor_wall_radiation:
                        print(f"        :          <= Sun:     {passive_energy_slot.outdoor_wall_radiation:0.1f} W")
                    print(f"        :          {'=>' if _flow_wall_outer_volume < 0 else '<='} Volume:  {_flow_wall_outer_volume:>6.1f} W • {'=>' if passive_energy_slot.outdoor_wall_energy < 0 else '<='} Outside: {passive_energy_slot.outdoor_wall_energy:>6.1f} W")

                print(f"        : Volume   Capacity {int(round(room.getVolumeCapacity(), 0)):>4} W • Offset {room_state.volume_offset:>4.1f} °C • Saldo {(_flow_floor_volume + _flow_wall_inner_volume + _flow_wall_outer_volume) * -1 + room_state.window_energy + room_state.ventilation_energy + room_state.leak_energy:0.1f} W")
                print(f"        :          {'=>' if _flow_floor_volume > 0 else '<='} Floor: {_flow_floor_volume * -1:>6.1f} W • {'=>' if _flow_wall_inner_volume > 0 else '<='} Wall (I): {_flow_wall_inner_volume * -1:>5.1f} W • {'=>' if _flow_wall_outer_volume > 0 else '<='} Wall (E): {_flow_wall_outer_volume * -1:>5.1f} W • Window: {room_state.window_energy} • Ventilation: {room_state.ventilation_energy} • Leak: {room_state.leak_energy} ")"""

            # *** OBSERVER CLEANUP ***
            _cleanup_volume = _cleanup_floor = _cleanup_wall_inner = _cleanup_wall_outer = 0

            if timespan_in_hours > 0:
                saldo_volume = (room_state.buffer_volume - org_buffer_volume) / timespan_in_hours
                saldo_floor = (room_state.buffer_floor - org_buffer_floor) / timespan_in_hours
                saldo_inner_wall = (room_state.buffer_inner_wall - org_buffer_inner_wall) / timespan_in_hours
                saldo_outer_wall = (room_state.buffer_outer_wall - org_buffer_outer_wall) / timespan_in_hours
                room_state.setFlowSaldo(saldo_volume, saldo_floor, saldo_inner_wall, saldo_outer_wall)
            else:
                room_state.setFlowSaldo(0, 0, 0, 0)

            OBSERVER_LOWER_DEADBAND, OBSERVER_UPPER_DEADBAND = self._getObserverDeadband(room)
            #print(room.name, OBSERVER_LOWER_DEADBAND, OBSERVER_UPPER_DEADBAND)

            predicted = room_state.reference_temperature + room_state.volume_offset
            upper = room_state.sensor_temperature + OBSERVER_UPPER_DEADBAND
            lower = room_state.sensor_temperature + OBSERVER_LOWER_DEADBAND
            diff = min(max(predicted, lower), upper) - predicted
            if diff != 0: # eleminates jumping inside a sensor accuracy slot
                _cleanup_volume = diff * room.volume_capacity
                room_state.buffer_volume += _cleanup_volume

                open_duration_in_seconds, _ = room_state.open_transitions
                if not room_state.has_open_transition_contact and open_duration_in_seconds == 0:
                    _cleanup_floor = diff * room.floor_capacity * 0.2
                    room_state.buffer_floor += _cleanup_floor

                    _cleanup_wall_inner = diff * room.wall_inner_capacity * 0.2
                    room_state.buffer_inner_wall += _cleanup_wall_inner

                    _cleanup_wall_outer = diff * room.wall_outer_capacity * 0.2
                    room_state.buffer_outer_wall += _cleanup_wall_outer

                if is_debug:
                    self.building_state.addDebugLog("Cleanup", f"Volume: {_cleanup_volume:0.1f} W • Floor: {_cleanup_floor:0.1f} W • Wall (I): {_cleanup_wall_inner:0.1f} W • Wall (E) {_cleanup_wall_outer:0.1f} W", room)

            if is_debug:
                self.building_state.addDebugLog("State", f"Reference {room_state.reference_temperature:>4.1f} °C • Sensor {room_state.sensor_temperature:>4.1f} °C", room)

            if room_state.rebaseReference(room, room_state.sensor_temperature) or diff != 0:
                room_state.refreshBufferOffsets(room)
            # ***********************

            #print(room_id, f"DIFF: {diff}, PT: {predicted_temperature} CT: {room_state.sensor_temperature} CLEANUP: {_cleanup_volume}")

            # *** DETECT UNEXPLAINED INJECTION ***
            injected = _cleanup_volume + _cleanup_wall_inner + _cleanup_wall_outer + _cleanup_floor
            p = injected / timespan_in_hours if timespan_in_hours > 0 else 0.0
            a = min(timespan_in_hours / self.OBSERVER_TAU_H, 1.0)
            unexplained_power = room_state.unexplained_power * (1 - a) + p * a
            room_state.setUnexplainedPower(unexplained_power, injected)
            Registry.getItem(self.heating_unexplained_power_item_name_placeholder.format(room.name)).postUpdateIfDifferent(unexplained_power)
            Registry.getItem(self.heating_injected_power_item_name_placeholder.format(room.name)).postUpdateIfDifferent(injected)
            # ***********************

            if is_debug:
                #print((room_state.window_energy + room_state.ventilation_energy + room_state.leak_energy) * timespan_in_hours)
                #print(room_state.device_energy * timespan_in_hours)

                #print(room_state.outer_floor_energy * timespan_in_hours)
                #print(room_state.inner_floor_energy * timespan_in_hours)
                #print((room_state.volume_offset - room_state.floor_offset) * room.floor_in_thermal_transfer_coefficient * timespan_in_hours, room_state.volume_offset, room_state.floor_offset)

                heating_msg = "H" if room_state.active_heating_radiation is not None else " "
                cleanup_msg = "C" if injected else " "

                target_msg = f" ({room_state.target_temperature:>4.1f})" if room_state.target_temperature is not None else "       "

                total_saldo = saldo_volume + saldo_floor + saldo_inner_wall + saldo_outer_wall
                floor_msg = f"{saldo_floor:>6.1f} W ({room_state.floor_offset:>4.1f} °C, {int(round(room_state.buffer_floor, 0)):>5} W)"
                wall_outer_msg = f"{saldo_outer_wall:>6.1f} W ({room_state.wall_outer_offset:>4.1f} °C, {int(round(room_state.buffer_outer_wall, 0)):>5} W)"
                wall_inner_msg = f"{saldo_inner_wall:>6.1f} W ({room_state.wall_inner_offset:>4.1f} °C, {int(round(room_state.buffer_inner_wall, 0)):>3} W)"
                volumer_msg = f"{saldo_volume:>6.1f} W ({room_state.volume_offset:>4.1f} °C, {int(round(room_state.buffer_volume, 0)):>3} W)"
                self.building_state.addDebugLog("Debug", f"{heating_msg}{cleanup_msg} • {room_state.current_temperature:>4.1f} °C{target_msg} {total_saldo:>6.1f} W • Floor {floor_msg:<26} • Wall (E) {wall_outer_msg:<26} • Wall (I) {wall_inner_msg:<26} • Volume {volumer_msg:<26}", room)

    # *********** PREDICTION ************
    def _simulateBuilding(self, heating_data):
        """Simuliert ab jetzt aktives Heizen und passives Abkühlen.
        Rückgabe je Raum: [heatup_duration, heatup_lag, cooldown_duration, passive_peak,
                           upper_heating_target_temp, lower_heating_target_temp, cooling_target_temp]"""

        heated_building_state = self.building_state.clone()
        passive_building_state = self.building_state.clone()

        heated_room_states = self.getRoomStates(heated_building_state)
        passive_room_states = self.getRoomStates(passive_building_state)

        start = time.time()

        _data = {}  # room_id -> siehe Docstring
        _tmp = {}   # room_id -> [peak_missing, is_heating, last_heated_temp]
        for room_id, room, room_state in heated_room_states:
            if room_state.isHeatingSupported():
                OBSERVER_LOWER_DEADBAND, OBSERVER_UPPER_DEADBAND = self._getObserverDeadband(room)

                upper_heating_target_temp = room_state.target_temperature + self.OBSERVER_TARGET_OVERLOAD + OBSERVER_UPPER_DEADBAND
                lower_heating_target_temp = room_state.target_temperature + (self.OBSERVER_TARGET_OVERLOAD / 2) + OBSERVER_LOWER_DEADBAND
                cooling_target_temp = room_state.target_temperature + OBSERVER_LOWER_DEADBAND
            else:
                upper_heating_target_temp = lower_heating_target_temp = cooling_target_temp = None

            _tmp[room_id] = [True, room_state.heating_circuit_enabled, room_state.current_temperature]
            _data[room_id] = [None, None, None, room_state.current_temperature, upper_heating_target_temp, lower_heating_target_temp, cooling_target_temp]

        """Simuliert aktives Heizen sowie passives Kühlen ab jetzt.
        Rückgabe: (Dauer bis reached oder None, Verzögerung bis zum Tiefpunkt der Lufttemperatur)"""

        processed_heating = 0
        processed_cooling = 0

        t = 0.0
        dt = self.PREDICTION_STEP_H
        while t <= self.PREDICTION_BUILDING_MAX_H:
            outdoor_data = self.outdoor_data[str(int(round(t * 60, 0)))]

            for room_id, room, heated_room_state in heated_room_states:
                passive_room_state = passive_building_state.room_states[room_id]

                _peak_missing, _is_heating, _last_temp = _tmp[room_id]
                _duration, _lag, _cooldown, _peak, _upper_heating_target_temp, _lower_heating_target_temp, _cooling_target_temp = _data[room_id]

                heated_temp = heated_room_state.current_temperature
                passive_temp = passive_room_state.current_temperature

                if _upper_heating_target_temp is not None:
                    if _duration is None:
                        if _lag is None and heated_temp > _last_temp:      # Tiefpunkt überschritten, die Heizung wirkt
                            _data[room_id][1] = timedelta(hours=max(t - dt, 0.0))

                        if heated_temp >= _upper_heating_target_temp:
                            _data[room_id][0] = timedelta(hours=t)
                            if _lag is None:
                                _data[room_id][1] = timedelta(hours=t)

                        _tmp[room_id][2] = heated_temp

                    if _cooldown is None and passive_temp <= _cooling_target_temp:
                        _data[room_id][2] = timedelta(hours=t)

                    _max_peak_temperature = _upper_heating_target_temp if _is_heating else _lower_heating_target_temp
                    _has_demand = heated_temp < _upper_heating_target_temp and _peak < _max_peak_temperature # and not _peak_missing
                    _tmp[room_id][1] = _has_demand
                else:
                    _has_demand = False

                # *** SIMULATE HEATING

                self.processRoomState(outdoor_data, heating_data if _has_demand else None, room, heated_room_state, heated_building_state, True)
                processed_heating += 1

                # *** SIMULATE COOLING
                if _cooling_target_temp is not None and (_peak_missing or _cooldown is None):
                    self.processRoomState(outdoor_data, None, room, passive_room_state, heated_building_state, True)
                    processed_cooling += 1

                    if _peak_missing:
                        if passive_temp > _peak:
                            _data[room_id][3] = passive_temp
                        elif passive_temp < _peak + OBSERVER_LOWER_DEADBAND: # Maximum überschritten
                            _tmp[room_id][0] = False

            # Calculate active heated flows
            self.refreshInnerFlows(heated_building_state)

            # Calculate passive cooling flows
            for room_id, room, passive_room_state in passive_room_states:
                if _data[room_id][6] is not None and (_tmp[room_id][0] or _data[room_id][2] is None):
                    self.refreshFixedInnerFlow(room_id, passive_room_state, heated_building_state)

            for room_id, room, heated_room_state in heated_room_states:
                self.processBufferStep(dt, room, heated_room_state, heated_room_state.active_heating_radiation if heated_room_state.active_heating_radiation else heated_room_state.possible_heating_radiation)

                if _data[room_id][6] is not None and (_tmp[room_id][0] or _data[room_id][2] is None):
                    self.processBufferStep(dt, room, passive_building_state.room_states[room_id], None)

            t += dt

        end = time.time()
        self.building_state.addDebugLog("Simulation", f"Duration: {round(end-start,3)}, Heatup count: {processed_heating}, Cooldown count: {processed_cooling}")

        return _data

    @staticmethod
    def _formatDuration(duration):
        if duration == Heating.INFINITE_DURATION:
            return '~'
        hours, rest = divmod(int(duration.total_seconds()), 3600)
        return f"{hours}:{rest // 60:02d}"

    def processHeatingTargets(self, is_night_mode):
        outdoor_data = self.outdoor_data[Slot.CURRENT]

        night_ends_at, night_starts_at = self.NIGHT_HOURS[self.now.weekday()]
        night_ends = self.now.replace(hour=night_ends_at, minute=0, second=0, microsecond=0)
        night_start = self.now.replace(hour=night_starts_at, minute=0, second=0, microsecond=0)

        time_until_night_ends = night_ends - self.now
        time_until_night_start = night_start - self.now

        heating_data = self._calculateHeatingData(outdoor_data.temperature)

        # *** SIMULATE HEATING ***
        _data = self._simulateBuilding(heating_data)

        # *** PROCESS COOLDOWNS AND HEATINGS ***
        for room_id, room, room_state in self.getRoomStates():
            volume_temperature = room_state.current_temperature

            if room_state.isHeatingSupported():
                is_heating = room_state.heating_circuit_enabled

                heatup_duration, heatup_lag, cooldown_duration, passive_peak, upper_heating_target_temp, lower_heating_target_temp, cooling_target_temp = _data[room_id]

                max_peak_temperature = upper_heating_target_temp if is_heating else lower_heating_target_temp
                surplus_degrees = volume_temperature - cooling_target_temp
                missing_degrees = upper_heating_target_temp - volume_temperature

                info_msgs = []
                if missing_degrees > 0:
                    if passive_peak >= max_peak_temperature:
                        # gespeicherte Wärme reicht bereits -> nicht (weiter) heizen, sonst Überschwingen
                        heatup_duration = heatup_lag = self.ZERO_DURATION
                        heatup_state_msg = " • HU  charged"
                    else:
                        heatup_duration = heatup_duration if heatup_duration is not None else self.INFINITE_DURATION
                        heatup_lag = heatup_lag if heatup_lag is not None else self.INFINITE_DURATION
                        heatup_state_msg = f" • HU {self._formatDuration(heatup_duration):>8}"
                        info_msgs.append(f"Lag {self._formatDuration(heatup_lag)}")
                    info_msgs.append(f"Peak {passive_peak:0.2f} °C")
                    info_msgs.append(f"Max {max_peak_temperature:0.2f} °C")
                else:
                    heatup_duration = heatup_lag = self.ZERO_DURATION
                    heatup_state_msg = " • HU too warm"

                # *** COOLDOWN: Zeit ohne Heizung bis unter cooling_target_temp (Restwärme im Estrich ist enthalten)
                if surplus_degrees > 0:
                    cooldown_duration = cooldown_duration if cooldown_duration is not None else self.INFINITE_DURATION
                    cooldown_state_msg = f" • CD {self._formatDuration(cooldown_duration):>8}"
                    info_msgs.append(f"Charged +{surplus_degrees:0.2f} °C")
                else:
                    cooldown_duration = self.ZERO_DURATION
                    cooldown_state_msg = " • CD too cold"

                # *** OPEN WINDOW CHECK ***
                open_duration_in_seconds, closed_duration_in_seconds = room_state.open_transitions
                if open_duration_in_seconds > 0 and missing_degrees < 2.0:
                    # *** window is open or is closed not long enough
                    _window_state_msg = f" • Window opened {int(round(open_duration_in_seconds / 60.0))} min."
                    if closed_duration_in_seconds is not None:
                        _window_state_msg = f"{_window_state_msg} & closed {int(round(closed_duration_in_seconds / 60.0))} min."
                    _window_state_msg = f"{_window_state_msg} ago"
                    info_msgs.append(_window_state_msg)

                    heatup_duration = cooldown_duration = self.ZERO_DURATION
                    heatup_state_msg = cooldown_state_msg = ''

                # *** SET DEMAND ***
                if is_heating:
                    _has_demand = heatup_duration.total_seconds() > 0
                else:
                    effective_lag = min(heatup_lag, self.HEATING_DEMAND_MAX_LAG)
                    _has_demand = heatup_duration.total_seconds() > 0 and cooldown_duration <= effective_lag + self.HEATING_DEMAND_LEAD_MARGIN

                if is_heating and not _has_demand:
                    if Registry.getItem(self.heating_circuit_item_name_placeholder.format(room_id)).getLastStateChange() > self.now - timedelta(minutes=30):
                        self.building_state.addDebugLog("Circuit", f"Avoid flapping to 'OFF'", room)
                        _has_demand = is_heating

                # *** SET NIGHT MODE ***
                _is_night_mode_possible = False
                if is_night_mode:
                    # Livingroom will breake night mode, and in a second run, night mode for other rooms will break too.
                    if self.now.hour <= 12 and room_id == "GF_Livingroom":
                        _is_night_mode_possible = min(heatup_duration, self.NIGHT_MODE_HEATUP_LIMIT) < time_until_night_ends
                        #_is_night_mode_possible = self.now + min(heatup_duration, self.NIGHT_MODE_HEATUP_LIMIT) < night_ends
                    else:
                        _is_night_mode_possible = True
                elif self.now.hour > 12:
                    _is_night_mode_possible = (not _has_demand and min(cooldown_duration, self.NIGHT_MODE_COOLDOWN_LIMIT) >= time_until_night_start) or self.now.hour >= night_starts_at
                    #_is_night_mode_possible = self.now + min(cooldown_duration, self.NIGHT_MODE_COOLDOWN_LIMIT) >= night_start

                _is_early_mode = self.now.hour < night_ends_at

                _state = 'H' if _has_demand and not is_night_mode else ('C' if cooldown_duration.total_seconds() > 0 else ' ')
                _info = f"{' • ' if len(info_msgs) > 0 else ''}{", ".join(info_msgs)}"
                room_state.setHeatingTargets(_has_demand, _is_early_mode, _is_night_mode_possible, f"{volume_temperature:0.2f} °C ({room_state.target_temperature:0.1f}) • {_state} ({int(round(room_state.saldo,0)):>5} W){cooldown_state_msg:<14}{heatup_state_msg}{_info}")
            else:
                room_state.setHeatingTargets(False, False, False, f"{volume_temperature:0.2f} °C")

    def calculate(self, is_night_mode):
        self.processRoomStates()

        self.processBuffer()

        self.processHeatingTargets(is_night_mode)

        # Persist House State
        self.building_state.last_runtime = self.now
        json_data = self.building_state.dump()
        Registry.getItem(self.data_item_name).postUpdate(json_data)

class HeatingLogHelper:
    @staticmethod
    def formatEnergy(energy, precision=1):
        return round(energy/60.0, precision)

    @staticmethod
    def logCoolingAndRadiations(logger, heating, prefix, slot, sun_radiation_lazy = None, sun_light_level = None):

        outdoor_data = heating.outdoor_data[slot]
        heating_data = heating._calculateHeatingData(outdoor_data.temperature)

        sdi = outdoor_data.sun_debug_info

        lazy_radiation_msg = f" (∾ {round(sun_radiation_lazy / 60.0, 1)})" if sun_radiation_lazy is not None else ""
        light_level_msg = f", {int(sun_light_level)} lux" if sun_light_level is not None else ""
        debug_info = f"🌍 Az {sdi["azimut"]}° • El {sdi["elevation"]}{sdi["min_elevation"]}° ⛅ Clouds {outdoor_data.cloud_cover:0.1f} 🌞 Sun {sdi["effective_radiation"]}{lazy_radiation_msg} W/min{light_level_msg}{sdi["active"]}"
        logger.info(f"{prefix}: {debug_info}")

        wall_energy = wall_radiation = ventilation_energy = leak_energy = window_energy = window_radiation = device_energy = 0
        active_heating_radiation = possible_heating_radiation = 0
        for room_id, room, room_state in heating.getRoomStates():
            if slot != Slot.CURRENT:
                room_state = room_state.clone()
                heating.processRoomState(outdoor_data, heating_data, room, room_state, heating.building_state, True)

            wall_energy += room_state.outer_wall_energy + (room_state.outer_floor_energy if room.has_ground_floor else 0)
            wall_radiation += room_state.outer_wall_radiation
            ventilation_energy += room_state.ventilation_energy
            leak_energy += room_state.leak_energy
            window_energy += room_state.window_energy
            window_radiation += room_state.window_radiation
            device_energy += room_state.device_energy

            if room_state.active_heating_radiation is not None:
                active_heating_radiation += room_state.active_heating_radiation

            if room_state.possible_heating_radiation is not None:
                possible_heating_radiation += room_state.possible_heating_radiation

        logger.info(f"        : 💨 Wall {HeatingLogHelper.formatEnergy(wall_energy)} ({HeatingLogHelper.formatEnergy(wall_radiation)}☀) W/min • Air {HeatingLogHelper.formatEnergy(ventilation_energy)} W/min • Leak {HeatingLogHelper.formatEnergy(leak_energy)} W/min • Window {HeatingLogHelper.formatEnergy(window_energy)} ({HeatingLogHelper.formatEnergy(window_radiation)}☀) W/min • Devices {HeatingLogHelper.formatEnergy(device_energy)} W/min")

        passive_saldo = wall_energy + wall_radiation + ventilation_energy + leak_energy + window_energy + window_radiation + device_energy

        if slot == Slot.CURRENT and active_heating_radiation > 0:
            msg = f"{HeatingLogHelper.formatEnergy(active_heating_radiation)} W/min"
        else:
            msg = f"{HeatingLogHelper.formatEnergy(possible_heating_radiation)} W/min (FC)"
        logger.info(f"        : 🏠 ↑↓ {HeatingLogHelper.formatEnergy(passive_saldo)} W/min ({outdoor_data.temperature:0.1f}°C) 🔥 HU {msg}")
        logger.info("        : ---")









