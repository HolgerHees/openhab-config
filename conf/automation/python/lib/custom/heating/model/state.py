#from dataclasses import dataclass#, asdict
import json
import copy

from datetime import datetime

class OutdoorData:
    def __init__(self, temperature, cloud_cover, sun_east_radiation, sun_south_radiation, sun_west_radiation, sun_radiation, sun_debug_info):
        self.temperature = temperature
        self.cloud_cover = cloud_cover
        self.sun_east_radiation = sun_east_radiation
        self.sun_south_radiation = sun_south_radiation
        self.sun_west_radiation = sun_west_radiation
        self.sun_radiation = sun_radiation
        self.sun_debug_info = sun_debug_info

    def getCloudCover(self):
        return self.cloud_cover

    def getSunRadiation(self):
        return self.sun_radiation

    def getSunEastRadiation(self):
        return self.sun_east_radiation

    def getSunSouthRadiation(self):
        return self.sun_south_radiation

    def getSunWestRadiation(self):
        return self.sun_west_radiation

    def getTemperature(self):
        return self.temperature

#@dataclass
class RoomState:
    PERSISTED_FIELDS = ("reference_temperature", "buffer_floor", "buffer_volume", "buffer_outer_wall", "buffer_inner_wall")

    def __init__(self, reference_temperature, buffer_floor, buffer_volume, buffer_outer_wall, buffer_inner_wall):
        self.reference_temperature = reference_temperature

        self.buffer_floor = buffer_floor
        self.buffer_volume = buffer_volume
        self.buffer_outer_wall = buffer_outer_wall
        self.buffer_inner_wall = buffer_inner_wall

        self.sensor_temperature = None

        self.unexplained_power = None
        self.injected_power = None
        self.target_temperature = None
        self.heating_circuit_enabled = None

        self.floor_offset = None
        self.wall_inner_offset = None
        self.wall_outer_offset = None
        self.volume_offset = None

        self.saldo_volume = None
        self.saldo_floor = None
        self.saldo_inner_wall = None
        self.saldo_outer_wall = None
        self.saldo = None

        self.inner_floor_energy = None
        self.outer_floor_energy = None
        self.inner_wall_energy = None
        self.outer_wall_energy = None
        self.outer_wall_radiation = None
        self.window_radiation = None
        self.window_energy = None
        self.leak_energy = None
        self.ventilation_energy = None
        self.device_energy = None

        self.active_heating_volume = None
        self.active_heating_radiation = None
        self.possible_heating_volume = None
        self.possible_heating_radiation = None

        self.has_demand = False
        self.is_early_mode = False
        self.is_night_mode_possible = False
        self.heating_target_info = None

        self.open_transitions = [None, None]
        self.transition_contact_state_map = None # calculated
        self.has_open_transition_contact = False # calculated

        self.active_radiation_east_area = self.active_radiation_south_area = self.active_radiation_west_area = self.active_radiation_north_area = 0 # calculated
        self.current_temperature = self.floor_temperature = self.wall_inner_temperature = self.wall_outer_temperature = None # calculated

    def clone(self):
        return copy.copy(self)

    def refreshHeatingValues(self, sensor_temperature, unexplained_power, injected_power, target_temperature, heating_circuit_enabled):
        self.sensor_temperature = sensor_temperature
        self.unexplained_power = unexplained_power
        self.injected_power = injected_power
        self.target_temperature = target_temperature
        self.heating_circuit_enabled = heating_circuit_enabled

    def setFlowSaldo(self, saldo_volume, saldo_floor, saldo_inner_wall, saldo_outer_wall):
        self.saldo_volume = saldo_volume
        self.saldo_floor = saldo_floor
        self.saldo_inner_wall = saldo_inner_wall
        self.saldo_outer_wall = saldo_outer_wall

        self.saldo = self.saldo_volume + self.saldo_floor + self.saldo_inner_wall + self.saldo_outer_wall

    def refreshTransitionContactStateMap(self, transition_contact_state_map, has_open_transition_contact):
        self.transition_contact_state_map = transition_contact_state_map
        self.has_open_transition_contact = has_open_transition_contact

    def refreshOpenTransitionsMap(self, open_transitions_map):
        open_duration_in_seconds = 0
        closed_duration_in_seconds = None
        for _open_duration_in_seconds, _closed_duration_in_seconds in open_transitions_map.values():
            if _open_duration_in_seconds is not None and open_duration_in_seconds < _open_duration_in_seconds:
                open_duration_in_seconds = _open_duration_in_seconds
                closed_duration_in_seconds = _closed_duration_in_seconds
        self.open_transitions = [open_duration_in_seconds, closed_duration_in_seconds]

    def refreshActiveRadiationAreas(self, active_radiation_east_area, active_radiation_south_area, active_radiation_west_area, active_radiation_north_area):
        self.active_radiation_east_area = active_radiation_east_area
        self.active_radiation_south_area = active_radiation_south_area
        self.active_radiation_west_area = active_radiation_west_area
        self.active_radiation_north_area = active_radiation_north_area

    def refreshBufferOffsets(self, room):
        self.floor_offset = self.buffer_floor / room.floor_capacity
        self.wall_inner_offset = self.buffer_inner_wall / room.wall_inner_capacity if room.has_wall_inner_capacity else 0
        self.wall_outer_offset = self.buffer_outer_wall / room.wall_outer_capacity if room.has_wall_outer_capacity else 0
        self.volume_offset = self.buffer_volume / room.volume_capacity

        self.current_temperature = self.reference_temperature + self.volume_offset
        self.floor_temperature = self.reference_temperature + self.floor_offset
        self.wall_outer_temperature = self.reference_temperature + self.wall_outer_offset
        self.wall_inner_temperature = self.reference_temperature + self.wall_inner_offset

    def rebaseReference(self, room, new_reference):
        delta = new_reference - self.reference_temperature
        if delta == 0:
            return False

        self.buffer_volume     -= delta * room.volume_capacity
        self.buffer_floor      -= delta * room.floor_capacity
        self.buffer_inner_wall -= delta * room.wall_inner_capacity
        self.buffer_outer_wall -= delta * room.wall_outer_capacity
        self.reference_temperature = new_reference

        return True

    def setLeakAndVentilationEnergyData(self, leak_energy, ventilation_energy):
        self.ventilation_energy = ventilation_energy
        self.leak_energy = leak_energy

    def setWindowEnergyData(self, window_energy, window_radiation):
        self.window_energy = window_energy
        self.window_radiation = window_radiation

    def setInnerFloorAndWallEnergyData(self, inner_floor_energy, indoor_wall_energy):
        self.inner_floor_energy = inner_floor_energy
        self.inner_wall_energy = indoor_wall_energy

    def setOuterEnergyData(self, outer_floor_energy, outer_wall_energy, outer_wall_radiation):
        self.outer_floor_energy = outer_floor_energy
        self.outer_wall_energy = outer_wall_energy
        self.outer_wall_radiation = outer_wall_radiation

    def setDeviceEnergyData(self, device_energy):
        self.device_energy = device_energy

    def setActiveHeatingData(self, active_heating_volume, active_heating_radiation):
        self.active_heating_volume = active_heating_volume
        self.active_heating_radiation = active_heating_radiation

    def setPossibleHeatingData(self, possible_heating_volume, possible_heating_radiation):
        self.possible_heating_volume = possible_heating_volume
        self.possible_heating_radiation = possible_heating_radiation

    def setHeatingTargets(self, has_demand, is_early_mode, is_night_mode_possible, heating_target_info):
        self.has_demand = has_demand
        self.is_early_mode = is_early_mode
        self.is_night_mode_possible = is_night_mode_possible
        self.heating_target_info = heating_target_info

    def setUnexplainedPower(self, unexplained_power, injected_power):
        self.unexplained_power = unexplained_power
        self.injected_power = injected_power

    def isHeatingSupported(self):
        return self.target_temperature is not None

    def isNightModePossible(self):
        return self.is_night_mode_possible

    def isEarlyMode(self):
        return self.is_early_mode

    def hasDemand(self):
        return self.has_demand

    def getTargetTemperature(self):
        return self.target_temperature

    def getActiveHeatingVolume(self):
        return self.active_heating_volume

    def getPossibleHeatingVolume(self):
        return self.possible_heating_volume

    def isHeatingCircuitEnabled(self):
      return self.heating_circuit_enabled

    def getCurrentTemperature(self):
        return self.current_temperature

    #def getFloorTemperature(self):
    #  return self.reference_temperature + self.floor_offset    # - room_state.volume_offset

    #def getOuterWallTemperature(self):
    #  return self.reference_temperature + self.wall_outer_offset    # - room_state.volume_offset

    #def getInnerWallTemperature(self):
    #  return self.reference_temperature + self.wall_inner_offset    # - room_state.volume_offset

    #def getInnerFlowTemperature(self, is_floor):
    #  return self.floor_temperature if is_floor else self.wall_inner_temperature

    def toDict(self):
        return {field: getattr(self, field) for field in self.PERSISTED_FIELDS}

    @staticmethod
    def fromDict(data):
        return RoomState(*(data[field] for field in RoomState.PERSISTED_FIELDS))

#@dataclass
class BuildingState:
    def __init__(self, last_runtime = None, room_states = None):
        self.last_runtime = last_runtime
        self.room_states = room_states

        #self.active_heating_volume = None
        #self.active_heating_radiation = None
        #self.possible_heating_volume = None
        #self.possible_heating_radiation = None

        self.enabled_heating_volume = None
        self.ground_temperature = None
        self.ventilation_volume = None
        self.ventilation_temperature_incoming = None

        self.debug_logs = []

    def clone(self):
        clonded_building_state = copy.copy(self)
        clonded_room_states = {}
        for room_id, room_state in clonded_building_state.room_states.items():
            clonded_room_states[room_id] = room_state.clone()
        clonded_building_state.room_states = clonded_room_states
        return clonded_building_state

    #def setActiveHeatingData(self, active_heating_volume, active_heating_radiation ):
    #    self.active_heating_volume = active_heating_volume
    #    self.active_heating_radiation = active_heating_radiation

    #def setPossibleHeatingData(self, possible_heating_volume, possible_heating_radiation):
    #    self.possible_heating_volume = possible_heating_volume
    #    self.possible_heating_radiation = possible_heating_radiation

    def setEnabledHeatingVolume(self, enabled_heating_volume):
        self.enabled_heating_volume = enabled_heating_volume

    def setGroundTemperature(self, ground_temperature):
        self.ground_temperature = ground_temperature

    def setVentilationVolume(self, ventilation_volume, ventilation_temperature_incoming):
        self.ventilation_volume = ventilation_volume
        self.ventilation_temperature_incoming = ventilation_temperature_incoming

    def addDebugLog(self, prefix, message, room = None):
        message_prefix = f"{room.getName():<15} • " if room is not None else ""
        self.debug_logs.append(f"{prefix:<8}: {message_prefix}{message}")

    def hasDebugLogs(self):
        return len(self.debug_logs) > 0

    def fetchDebugLogs(self):
        debug_logs = self.debug_logs
        self.debug_logs = []
        return debug_logs

    def getRoomStates(self):
        return self.room_states

    def getRoomState(self, room_id):
        return self.room_states[room_id]

    #def getEnergySlot(self, slot):
    #    return self.passive_energy_slots[slot]

    def dump(self):
        return json.dumps({"last_runtime": self.last_runtime.isoformat(),
                           "room_states": {rid: rs.toDict() for rid, rs in self.room_states.items()}})

    @staticmethod
    def load(json_data):
        data = json.loads(json_data)
        rooms = {rid: RoomState.fromDict(rs) for rid, rs in data["room_states"].items()}
        return BuildingState(datetime.fromisoformat(data["last_runtime"]), rooms)
