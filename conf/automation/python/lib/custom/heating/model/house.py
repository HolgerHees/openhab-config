import math

from enum import Enum


_DENSITY_AIR = 1.2041
_C_AIR = 1.005
UVALUE_AIR = _DENSITY_AIR * _C_AIR  / 3.6 # converting kj into watt

# http://www.luftdicht.de/Paul-Luftvolumenstrom_durch_Undichtheiten.pdf
LEAKING_N50 = 1.0
LEAKING_E = 0.07
LEAKING_F = 15.0
LEAKING_FACTOR = LEAKING_N50 * LEAKING_E
LEAKING_DIVISOR = ( 1 + ( LEAKING_F / LEAKING_E ) * ( ( ( 0.1 * 0.4 ) / LEAKING_N50 ) * ( ( 0.1 * 0.4 ) / LEAKING_N50 ) ) )

STORAGE_PERIOD_H = 24.0
STORAGE_MIN_EFFECTIVENESS = 1 / math.sqrt(2)

DOOR_FACTOR = 44.0 # Cd/3·√(g/293)·3600·UVALUE_AIR, Cd=0.6
AIRSPACE_FACTOR = 12.2 # C·√(g/293)·3600·UVALUE_AIR, C=0.055
AIRSPACE_STABLE_U = 1.0     # W/(m²K) bei stabiler Schichtung (oben wärmer)

class Slot(): # Enum does not work. Needs to be a string
    CURRENT    = "0"
    IN_4_HOURS = "240"
    IN_8_HOURS = "480"

class Direction(Enum):
    FLOOR = 1
    CEILING = 2
    WEST = 3
    NORTH = 4
    EAST = 5
    SOUTH = 6

    @staticmethod
    def getOpposite( direction ):
        if direction == Direction.FLOOR:
            return Direction.CEILING
        if direction == Direction.CEILING:
            return Direction.FLOOR
        if direction == Direction.WEST:
            return Direction.EAST
        if direction == Direction.NORTH:
            return Direction.SOUTH
        if direction == Direction.EAST:
            return Direction.WEST
        if direction == Direction.SOUTH:
            return Direction.NORTH

class Ventilation():
    def __init__(self, supply=None, extract=None):
        self.supply = supply
        self.extract = extract

    def getSupplyVolume(self):
        return self.supply

    def getExtractVolume(self):
        return self.extract

class Device():
    def __init__(self, name=None, default=None, callback=None):
        self.name = name
        self.default = default
        self.callback = callback

class ThermalStorageMaterial:
    # conductivity in W/(mK)
    # density in kg/m³
    # capacity in J/(kg*K)
    def __init__(self, name, conductivity, density, capacity):
        self.name = name
        self.conductivity = conductivity
        self.density = density
        self.capacity = capacity

    def getPenetrationDepth(self, period_h):
        a = self.conductivity / (self.density * self.capacity) # m²/s
        return math.sqrt(a * period_h * 3600 / math.pi)        # m

class ThermalStorageLayer:
    def __init__(self, size, material):
        self.size = size / 1000
        self.material = material

    def getSize(self):
        return self.size

    def isThermalBarrier(self):
        return self.material.conductivity < 0.05

    def getThermalResistance(self, max_size = None):
        return (min(self.size, max_size) if max_size is not None else self.size) / self.material.conductivity

    def getCapacity(self, max_size):
        return min(self.size, max_size) * self.material.density * self.material.capacity

class ThermalStorageResistance(ThermalStorageLayer):
    def __init__(self, thermal_resistance):
        self.thermal_resistance = thermal_resistance

    def getSize(self):
        return 0

    def isThermalBarrier(self):
        return False

    def getThermalResistance(self, max_size = None):
        return self.thermal_resistance

    def getCapacity(self, max_size):
        return 0

class ThermalBridgeType():
    def __init__(self, uValue, uOffset):
        self.uValue = uValue
        self.uOffset = uOffset

    def getUValue(self):
        return self.uValue + self.uOffset

class ThermalStorageType(ThermalBridgeType):
    def __init__(self, name, layers, uoffset, period_h=STORAGE_PERIOD_H):
        self.layers = layers

        rValue = 0
        for layer in self.layers:
            rValue += layer.getThermalResistance()
        uValue = 1/rValue
        super(ThermalStorageType,self).__init__(uValue, uoffset)

        total_size = 0
        for layer in self.layers:
            total_size += layer.getSize()

        geo_left = total_size / 2.0   # Gegenseite bekommt die andere Hälfte
        used = 0.0                    # Σ d_i / δ_i
        capacity_value = 0.0
        storage_depth = 0.0
        for layer in self.layers:
            if layer.getSize() == 0:          # Übergangswiderstände
                continue
            if layer.isThermalBarrier() or used >= 1.0 or geo_left <= 0:
                break
            delta = layer.material.getPenetrationDepth(period_h)
            d = min(layer.getSize(), (1.0 - used) * delta, geo_left)
            capacity_value += d * layer.material.density * layer.material.capacity
            used += d / delta
            geo_left -= d
            storage_depth += d
        effectiveness = 1.0 - (1.0 - STORAGE_MIN_EFFECTIVENESS) * min(used, 1.0)
        self.capacity = capacity_value * effectiveness / 1000 / 3.6   # Wh/(m²K)
        #self.storage_depth = round(storage_depth, 3)
        self.inner_size = round(min(0.1, total_size / 2.0), 3)

        max_intern_resistance_size = storage_depth / 2
        rValueInner = 0
        rValueOuter = 0
        for layer in self.layers:
            if max_intern_resistance_size > 0:
                rValueInner += layer.getThermalResistance(max_intern_resistance_size)
                max_intern_resistance_size -= layer.getSize()
                if max_intern_resistance_size < 0:
                    rValueOuter += layer.getThermalResistance(max_intern_resistance_size * -1)
            else:
                rValueOuter += layer.getThermalResistance()

        if rValueInner == 0: raise ValueError("Invalid rValueInner value")

        self.uvalue_inner = 1/rValueInner
        self.uvalue_outer = 1/rValueOuter

        #self.rHeatTransferInner = layers[0].getThermalResistance()

        size = 0
        for layer in self.layers:
            size += layer.getSize()
        self.size = round(size,3)

        #print(f"{name:<23}, UValue: {round(uValue, 3):>0.3f}, UValueInner: {round(self.uvalue_inner, 3):>0.3f}, Capacity: {int(round(capacity_value / 1000, 0)):>3}, Size: {self.size} ")

    def getSize(self):
        return self.size

    def getSizeInner(self):
        return self.inner_size

    def getUValueInner(self):
        return self.uvalue_inner

    def getUValueOuter(self):
        return self.uvalue_outer + self.uOffset

    def getCapacity(self):
        return self.capacity

    #def getRHeatTransferInner(self):
    #    return self.rHeatTransferInner

class Wall():
    # floor and ceiling => width is south => north, height is east => west
    # wall => length is left => right, width is bottom => up
    def __init__(self, type, direction, width, height, bound=None, area_offset=0, skipped_area_offsets=None, transitions=None):
        self.direction = direction
        self.width = width
        self.height = height
        self.transitions = transitions if transitions is not None else []
        self.type = type
        self.bound = bound
        self.area_offset = area_offset
        self.skipped_area_offsets = skipped_area_offsets

        self.setArea(width * height)

    def getDirection(self):
        return self.direction

    def getArea(self):
        return self.area

    def setArea(self, area):
        self.area = area

        self.heat_transfer_rate = self.type.getUValue() * self.area
        if self.direction is not None:
            self.outer_heat_transfer_rate = self.type.getUValueOuter() * self.area
            self.inner_heat_transfer_rate = self.type.getUValueInner() * self.area
        else:
            self.outer_heat_transfer_rate = self.inner_heat_transfer_rate = None

    def getHeatTransferRate(self):
        return self.heat_transfer_rate

    def getOuterHeatTransferRate(self):
        return self.outer_heat_transfer_rate

    def getInnerHeatTransferRate(self):
        return self.inner_heat_transfer_rate

    def getSizeInner(self):
        return self.type.getSizeInner()

    def getUValue(self):
        return self.type.getUValue()

    def getUValueInner(self):
        return self.type.getUValueInner()

    def getUValueOuter(self):
        return self.type.getUValueOuter()

    def getCapacity(self):
        return self.type.getCapacity()

    #def getType(self):
    #    return self.type

    def getBound(self):
        return self.bound

    def isWindow(self):
        return False

class Door(Wall):
    def __init__(self, type, width, height, contactItem=None):
        super(Door,self).__init__(type=type, direction=None, width=width, height=height)
        self.contactItem = contactItem
        
    def getContactItem(self):
        return self.contactItem

    def isRoomDoor(self):
        return False

    def isAirspace(self):
        return False

class RoomDoor(Door):
    def __init__(self, type, width, height, contactItem=None, isClosed=False):
        super(RoomDoor,self).__init__(type=type, width=width, height=height, contactItem=contactItem)
        self.is_closed = isClosed

    def isRoomDoor(self):
        return True

class Airspace(Door):
    def isAirspace(self):
        return True

class Window(Door):
    def __init__(self, type, width, height, contactItem=None, shutterItem=None, shutterArea=None, radiationArea=None, sunProtectionItem=None):
        super().__init__(type=type, width=width, height=height, contactItem=contactItem)
        self.shutterItem = shutterItem
        #self.shutterArea = shutterArea # Not used?
        self.radiationArea = radiationArea
        self.sunProtectionItem = sunProtectionItem

    def getShutterItem(self):
        return self.shutterItem

    def getRadiationArea(self):
        return self.radiationArea
        
    def getSunProtectionItem(self):
        return self.sunProtectionItem

    def isWindow(self):
        return True

class Room():
    def __init__(self, name, sensorSensitivity=0.1, ventilation=None, additionalRadiator=False, heatingVolume=None, volume=None, devices=None, walls=None):
        self.name = name
        self.sensorSensitivity = sensorSensitivity
        self.ventilation = ventilation
        self.additionalRadiator = additionalRadiator
        self.heatingVolume = heatingVolume
        self.volume = volume
        self.devices = devices if devices is not None else []
        self.walls = walls if walls is not None else []
        self.transitions = []

        self.floor_in_thermal_transfer_coefficient = 0
        self.floor_capacity = 0

        self.wall_inner_in_thermal_transfer_coefficient = 0
        self.wall_inner_capacity = 0

        self.wall_outer_in_thermal_transfer_coefficient = 0
        self.wall_outer_capacity = 0

        self.volume_capacity = self.volume * UVALUE_AIR * 5 # Faktor 5 (Standardwert für normale Räume)

        floor_offset = ceiling_offset = east_offset = south_offset = west_offset = north_offset =0
        for wall in self.walls:
            if wall.direction == Direction.FLOOR:
                floor_offset = wall.getSizeInner()
            elif wall.direction == Direction.CEILING:
                ceiling_offset = wall.getSizeInner()
            elif wall.direction == Direction.EAST:
                east_offset = wall.getSizeInner()
            elif wall.direction == Direction.SOUTH:
                south_offset = wall.getSizeInner()
            elif wall.direction == Direction.WEST:
                west_offset = wall.getSizeInner()
            elif wall.direction == Direction.NORTH:
                north_offset = wall.getSizeInner()

        last_index = len(self.walls) - 1
        for idx, wall in enumerate(self.walls):
            if wall.direction in [Direction.FLOOR, Direction.CEILING]:
                height = wall.height + (east_offset if not wall.skipped_area_offsets or Direction.EAST not in wall.skipped_area_offsets else 0) + (west_offset if not wall.skipped_area_offsets or Direction.WEST not in wall.skipped_area_offsets else 0)
                width = wall.width + (south_offset if not wall.skipped_area_offsets or Direction.SOUTH not in wall.skipped_area_offsets else 0) + (north_offset if not wall.skipped_area_offsets or Direction.NORTH not in wall.skipped_area_offsets else 0)
            else:
                has_start_offset = idx == 0 or self.walls[idx-1].direction != wall.direction
                has_end_offset = idx == last_index or self.walls[idx+1].direction != wall.direction

                #print(has_start_offset, has_end_offset)

                height = wall.height + floor_offset + ceiling_offset
                width = wall.width

                if wall.direction == Direction.EAST:
                    if has_start_offset:
                        width += (north_offset if not wall.skipped_area_offsets or Direction.NORTH not in wall.skipped_area_offsets else 0)
                    if has_end_offset:
                        width += (south_offset if not wall.skipped_area_offsets or Direction.SOUTH not in wall.skipped_area_offsets else 0)
                elif wall.direction == Direction.SOUTH:
                    if has_start_offset:
                        width += (east_offset if not wall.skipped_area_offsets or Direction.EAST not in wall.skipped_area_offsets else 0)
                    if has_end_offset:
                        width += (west_offset if not wall.skipped_area_offsets or Direction.WEST not in wall.skipped_area_offsets else 0)
                elif wall.direction == Direction.WEST:
                    if has_start_offset:
                        width += (south_offset if not wall.skipped_area_offsets or Direction.SOUTH not in wall.skipped_area_offsets else 0)
                    if has_end_offset:
                        width += (north_offset if not wall.skipped_area_offsets or Direction.NORTH not in wall.skipped_area_offsets else 0)
                elif wall.direction == Direction.NORTH:
                    if has_start_offset:
                        width += (west_offset if not wall.skipped_area_offsets or Direction.WEST not in wall.skipped_area_offsets else 0)
                    if has_end_offset:
                        width += (east_offset if not wall.skipped_area_offsets or Direction.EAST not in wall.skipped_area_offsets else 0)

            area = width * height

            for transition in wall.transitions:
                #print(f"TRANSITION, {transition.getArea()}")
                area -= transition.getArea()

                transition.direction = wall.direction
                if wall.bound is not None:
                    transition.bound = wall.bound
                    #print(transition.bound)

                #if transition.isWindow() and transition.getRadiationArea() is not None:
                #    print(f"{name} {transition.getArea()} {transition.getRadiationArea()} {transition.getRadiationArea() / transition.getArea()}")

            #print(f"{name} {wall.direction} {wall.getArea()} {area}")

            #if wall.direction == Direction.FLOOR:
            #    print(f"{name} {wall.direction} {wall.getArea()}, {area}, {width} + {south_offset} + {north_offset} = {wall.width+south_offset+north_offset}")
            #    print(f"{name}                                          {height} + {east_offset} + {west_offset} = {wall.height + east_offset + west_offset}")

            wall.setArea(area + wall.area_offset)

        # used in heating.calculateOuterWallEnergy
        total_outer_floor_transfer_rate = 0
        total_outer_wall_transfer_rate = 0
        total_outer_wall_east_area = 0
        total_outer_wall_south_area = 0
        total_outer_wall_west_area = 0
        total_outer_wall_north_area = 0
        for wall in self.walls:
            self.transitions += wall.transitions

            if wall.direction == Direction.FLOOR:
                self.floor_in_thermal_transfer_coefficient += wall.getUValueInner() * wall.getArea()
                self.floor_capacity += wall.getCapacity() * wall.getArea()
            elif wall.bound is None:
                self.wall_outer_in_thermal_transfer_coefficient += wall.getUValueInner() * wall.getArea()
                self.wall_outer_capacity += wall.getCapacity() * wall.getArea()
            else:
                self.wall_inner_in_thermal_transfer_coefficient += wall.getUValueInner() * wall.getArea()
                self.wall_inner_capacity += wall.getCapacity() * wall.getArea()

            if wall.bound is None:
                direction = wall.direction
                if direction == Direction.FLOOR:
                    total_outer_floor_transfer_rate += wall.getOuterHeatTransferRate()
                else:
                    total_outer_wall_transfer_rate += wall.getOuterHeatTransferRate()

                    if direction == Direction.EAST:
                        total_outer_wall_east_area += wall.getArea()
                    elif direction == Direction.SOUTH:
                        total_outer_wall_south_area += wall.getArea()
                    elif direction == Direction.WEST:
                        total_outer_wall_west_area += wall.getArea()
                    elif direction == Direction.NORTH:
                        total_outer_wall_north_area += wall.getArea()
        self.total_outer_floor_transfer_rate = total_outer_floor_transfer_rate
        self.total_outer_wall_transfer_rate = total_outer_wall_transfer_rate
        self.total_outer_wall_east_area = total_outer_wall_east_area
        self.total_outer_wall_south_area = total_outer_wall_south_area
        self.total_outer_wall_west_area = total_outer_wall_west_area
        self.total_outer_wall_north_area = total_outer_wall_north_area
        self.has_outer_walls = self.total_outer_wall_transfer_rate > 0
        self.has_ground_floor = self.total_outer_floor_transfer_rate > 0

        total_radiation_east_area = total_radiation_south_area = total_radiation_west_area = total_radiation_north_area = 0
        for transition in self.transitions:
            if transition.isWindow():
                radiation_area = transition.radiationArea
                if radiation_area is not None:
                    direction = transition.direction
                    if direction == Direction.EAST:
                        total_radiation_east_area += radiation_area
                    elif direction == Direction.SOUTH:
                        total_radiation_south_area += radiation_area
                    elif direction == Direction.WEST:
                        total_radiation_west_area += radiation_area
                    elif direction == Direction.NORTH:
                        total_radiation_north_area += radiation_area
        self.total_radiation_east_area = total_radiation_east_area
        self.total_radiation_south_area = total_radiation_south_area
        self.total_radiation_west_area = total_radiation_west_area
        self.total_radiation_north_area = total_radiation_north_area

        closeable_transitions = []
        ventilation_bounds = {}
        for transition in self.transitions:
            if transition.isRoomDoor() or transition.isAirspace():
                ventilation_bounds[transition.bound] = [transition.bound, f"{self.name}-{transition.bound}", f"{transition.bound}-{self.name}"]
            if transition.getContactItem() is None:
                continue
            closeable_transitions.append(transition)
        self.closeable_transitions = closeable_transitions
        self.ventilation_bounds = list(ventilation_bounds.values())

        self.leaking_flow_rate = (( self.volume * LEAKING_FACTOR ) / LEAKING_DIVISOR) * UVALUE_AIR

        opening_airspace_transitions = []
        opening_room_door_transitions = []
        room_door_transitions = []
        other_transitions = []
        for transition in self.transitions:
            if transition.isAirspace():
                opening_airspace_transitions.append([AIRSPACE_FACTOR * transition.area ** 1.25, AIRSPACE_STABLE_U * transition.area, transition.direction == Direction.CEILING, transition.bound])
            elif transition.isRoomDoor():
                if transition.is_closed:
                    room_door_transitions.append([transition, transition.bound])
                else:
                    opening_room_door_transitions.append([DOOR_FACTOR * transition.width * transition.height ** 1.5, transition.bound])
            else:
                other_transitions.append([transition, transition.bound])
        self.opening_airspace_transitions = opening_airspace_transitions
        self.opening_room_door_transitions = opening_room_door_transitions
        self.room_door_transitions = room_door_transitions
        self.other_transitions = other_transitions
        #print(f"{self.name} , {wall_total} {ceiling_total}")

        # Kapazitäten sind statisch: Prüfung auf > 0 einmalig
        self.has_wall_inner_capacity = self.wall_inner_capacity > 0
        self.has_wall_outer_capacity = self.wall_outer_capacity > 0

        total_device_consumption = 0
        current_device_consumption = 0
        current_device_consumption_callbacks = []
        for device in self.devices:
            if device.callback is not None:
                current_device_consumption_callbacks.append(device.callback)
            elif device.default is not None:
                current_device_consumption += device.default
            total_device_consumption += device.default

        self.total_device_consumption = total_device_consumption
        self.current_device_consumption = current_device_consumption
        self.current_device_consumption_callbacks = current_device_consumption_callbacks

    def getName(self):
        return self.name

    def getVentilation(self):
        return self.ventilation

    def hasAdditionalRadiator(self):
        return self.additionalRadiator

    def getHeatingVolume(self):
        return self.heatingVolume

    #def getVolume(self):
    #    return self.volume

    #def getWalls(self):
    #    return self.walls

    #def getTransitions(self):
    #    return self.transitions

    #def getCloseableTransitions(self):
    #    return self.closeable_transitions

    #def hasOuterWalls(self):
    #    return self.total_outer_wall_transfer_rate > 0

    #def hasGroundFloor(self):
    #    return self.total_outer_floor_transfer_rate > 0

    #def getFloorCapacity(self):
    #    return self.floor_capacity

    #def getFloorInThermalTransferCoefficient(self):
    #    return self.floor_in_thermal_transfer_coefficient

    #def getWallInnerCapacity(self):
    #    return self.wall_inner_capacity

    #def getWallInnerInThermalTransferCoefficient(self):
    #    return self.wall_inner_in_thermal_transfer_coefficient

    #def getWallOuterCapacity(self):
    #    return self.wall_outer_capacity

    #def getWallOuterInThermalTransferCoefficient(self):
    #    return self.wall_outer_in_thermal_transfer_coefficient

    def getVolumeCapacity(self):
        return self.volume_capacity

class Building:
    def __init__(self, rooms):
        self.rooms = {}
        self.heated_rooms = {}
        self.total_heating_volume = 0.0
        self.total_ventilation_volume = 0.0

        volume_map = {}
        inner_wall_slots = {}
        for room in rooms:
            room_id = room.name
            self.rooms[room_id] = room

            if room.getHeatingVolume() is not None:
                self.heated_rooms[room_id] = room
                self.total_heating_volume += room.getHeatingVolume()

            v = room.getVentilation()
            volume_diff = 0
            if v is not None:
                if v.supply is not None:
                    self.total_ventilation_volume += v.supply
                    volume_diff += v.supply
                if v.extract is not None:
                    volume_diff -= v.extract
            volume_map[room.name] = volume_diff

            for wall in room.walls:
                if wall.bound is None:
                    continue

                key_remote = f"{wall.bound}-{room.name}-{Direction.getOpposite(wall.direction)}"
                key_local = f"{room.name}-{wall.bound}-{wall.direction}"
                if key_remote in inner_wall_slots:
                    if inner_wall_slots[key_remote][3] is None:
                        inner_wall_slots[key_remote][3] = room
                        inner_wall_slots[key_remote][4] = wall
                    inner_wall_slots[key_remote][5] += wall.getArea()
                else:
                    if key_local in inner_wall_slots:
                        inner_wall_slots[key_local][2] += wall.getArea()
                    else:
                        inner_wall_slots[key_local] = [room, wall, wall.getArea(), None, None, 0, 0]

        # calculate heat transfer rates
        for value in inner_wall_slots.values():
            room1, wall1, wall1_area, room2, wall2, wall2_area, _ = value

            if room2 is None: raise ValueError(f"Missing counter wall for {room1.name} -> {wall1.bound}")

            R = 1/max(wall1.getUValue(), wall2.getUValue()) - 1/wall1.getUValueInner() - 1/wall2.getUValueInner()
            coreUValue = 1/R
            value[-1] = coreUValue * max(wall1_area, wall2_area)

        slots = [(r1.name, w1.direction == Direction.FLOOR,
                  r2.name, w2.direction == Direction.FLOOR, rate)
                 for r1, w1, _, r2, w2, _, rate in inner_wall_slots.values()]
        self.inner_wall_slots = slots

        slot_map = {}
        for room1_id, is_floor1, room2_id, is_floor2, heat_transfer_rate in slots:
            if room1_id not in slot_map:
                slot_map[room1_id] = []
            slot_map[room1_id].append((is_floor1, heat_transfer_rate, room2_id, is_floor2))

            if room2_id not in slot_map:
                slot_map[room2_id] = []
            slot_map[room2_id].append((is_floor2, heat_transfer_rate, room1_id, is_floor1))
        self.inner_wall_slot_map = slot_map

        # *** Ventilation flows ***
        flow_map = {}
        pending = list(self.rooms)
        changed = True
        while changed:
            changed = False
            for room_id in list(pending):
                bounds = self.rooms[room_id].ventilation_bounds
                unknown = [[b, k, rk] for b, k, rk in bounds if k not in flow_map]
                if len(unknown) > 1:
                    continue
                pending.remove(room_id)
                changed = True
                if unknown:
                    b, k, rk = unknown[0]
                    # Zu-/Abluft-Überschuss minus bereits bekannte Abströmungen
                    outflow = volume_map[room_id] - sum(flow_map[_k] for _b, _k, _ in bounds if _b != b)
                    flow_map[k] = outflow
                    flow_map[rk] = -outflow
        if pending:
            raise ValueError(f"Ventilation: overflow paths not uniquely solvable for {pending}")
        self.flow_map = flow_map
        # *********************************

    #def getRoom(self, room_id):
    #    return self.rooms[room_id]

    def getRooms(self):
        return self.rooms.values()

    def getHeatedRooms(self):
        return self.heated_rooms.values()

    def getTotalHeatingVolume(self):
        return self.total_heating_volume

    #def getTotalVentilationVolume(self):
    #    return self.total_ventilation_volume

    #def getFlowMap(self):
    #    return self.flow_map


GROUND_RESISTANCE = ThermalStorageResistance(thermal_resistance=0)
OUTER_RESISTANCE = ThermalStorageResistance(thermal_resistance=0.04)
INNER_RESISTANCE = ThermalStorageResistance(thermal_resistance=0.13)
CEILING_RESISTANCE = ThermalStorageResistance(thermal_resistance=0.10)
HEATED_FLOOR_RESISTANCE = ThermalStorageResistance(thermal_resistance=0.0925)
COLD_FLOOR_RESISTANCE = ThermalStorageResistance(thermal_resistance=0.17)

