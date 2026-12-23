from custom.heating.model.house import ThermalStorageType, ThermalBridgeType, ThermalStorageLayer, ThermalStorageMaterial, ThermalStorageResistance, Wall, Window, Door, RoomDoor, Airspace, Room, Building, Ventilation, Direction, Device
from custom.heating.model.house import GROUND_RESISTANCE, OUTER_RESISTANCE, INNER_RESISTANCE, CEILING_RESISTANCE, HEATED_FLOOR_RESISTANCE, COLD_FLOOR_RESISTANCE

# uValue => https://www.ubakus.de/u-wert-rechner/?
# uOffset => Wärmebrückenzuschlag

_parquet                  = ThermalStorageMaterial(name="Parket",                         conductivity=0.13,  density=500,  capacity=1600)
_tiles                    = ThermalStorageMaterial(name="Fliesen",                        conductivity=1.05,  density=2000, capacity=1000)
_screed                   = ThermalStorageMaterial(name="Zementestrich",                  conductivity=1.40,  density=2000, capacity=1000)
_eps035                   = ThermalStorageMaterial(name="EPS 035",                        conductivity=0.035, density=30,   capacity=1500)
_concrete                 = ThermalStorageMaterial(name="Beton armiert (1%)",             conductivity=2.3,   density=2300, capacity=880)
_ytong                    = ThermalStorageMaterial(name="Ytong Planblock W PP 2-0,35",    conductivity=0.09,  density=350,  capacity=1000)
_gypsum_board             = ThermalStorageMaterial(name="Gibskartonplatte",               conductivity=0.25,  density=680,  capacity=960)
_gypsum_plaster           = ThermalStorageMaterial(name="Knauf Gipsmaschinenputz MP 75",  conductivity=0.39,  density=1100, capacity=1090)
_cement_plaster           = ThermalStorageMaterial(name="Kalkzementputz",                 conductivity=1.00,  density=1800, capacity=1000)
_mineral_wool             = ThermalStorageMaterial(name="Mineralwolle 035",               conductivity=0.035, density=20,   capacity=830)
_particle_board           = ThermalStorageMaterial(name="Spanplatte",                     conductivity=0.14,  density=650,  capacity=1800)
_roof_tiles               = ThermalStorageMaterial(name="Dachsteine",                     conductivity=0.75,  density=500,  capacity=950)

_ground_floor_tiles       = ThermalStorageType("Fussboden EG (Fliesen)", layers=[HEATED_FLOOR_RESISTANCE, ThermalStorageLayer(10, _tiles), ThermalStorageLayer(80, _screed), ThermalStorageLayer(100, _eps035), ThermalStorageLayer(250, _concrete), GROUND_RESISTANCE], uoffset=0.05)
_ground_floor_parquet     = ThermalStorageType("Fussboden EG (Parkett)", layers=[HEATED_FLOOR_RESISTANCE, ThermalStorageLayer(10, _parquet), ThermalStorageLayer(80, _screed), ThermalStorageLayer(100, _eps035), ThermalStorageLayer(250, _concrete), GROUND_RESISTANCE], uoffset=0.05)
_ground_garage            = ThermalStorageType("Fussboden Garage", layers=[COLD_FLOOR_RESISTANCE, ThermalStorageLayer(250, _concrete), GROUND_RESISTANCE], uoffset=0.05)
_first_floor              = ThermalStorageType("Fussboden OG (Parket)", layers=[HEATED_FLOOR_RESISTANCE, ThermalStorageLayer(10, _parquet), ThermalStorageLayer(70, _screed), ThermalStorageLayer(50, _eps035), ThermalStorageLayer(180, _concrete), CEILING_RESISTANCE], uoffset=0.0)
_attic_floor              = ThermalStorageType("Fussboden Dachboden", layers=[COLD_FLOOR_RESISTANCE, ThermalStorageLayer(12, _particle_board), ThermalStorageLayer(180, _mineral_wool), ThermalStorageLayer(12, _gypsum_board), CEILING_RESISTANCE], uoffset=0.05)

_ground_ceiling           = ThermalStorageType("Decke EG", layers=[CEILING_RESISTANCE, ThermalStorageLayer(180, _concrete), ThermalStorageLayer(50, _eps035), ThermalStorageLayer(70, _screed), ThermalStorageLayer(10, _parquet), HEATED_FLOOR_RESISTANCE], uoffset=0.0)
_garage_ceiling           = ThermalStorageType("Decke Garage", layers=[CEILING_RESISTANCE, ThermalStorageLayer(12, _gypsum_board), ThermalStorageLayer(180, _mineral_wool), OUTER_RESISTANCE], uoffset=0.05)
_first_ceiling            = ThermalStorageType("Decke OG", layers=[CEILING_RESISTANCE, ThermalStorageLayer(12, _gypsum_board), ThermalStorageLayer(180, _mineral_wool), ThermalStorageLayer(12, _particle_board), COLD_FLOOR_RESISTANCE], uoffset=0.05)
_first_sloping_ceiling    = ThermalStorageType("Dach", layers=[CEILING_RESISTANCE, ThermalStorageLayer(12, _gypsum_board), ThermalStorageLayer(180, _mineral_wool), ThermalStorageLayer(103, _roof_tiles), OUTER_RESISTANCE], uoffset=0.05)

_outer_36_wall            = ThermalStorageType("Aussenwand (36)", layers=[INNER_RESISTANCE, ThermalStorageLayer(15, _gypsum_plaster), ThermalStorageLayer(365, _ytong), ThermalStorageLayer(20, _cement_plaster), OUTER_RESISTANCE], uoffset=0.05)
_outer_24_wall            = ThermalStorageType("Aussenwand (24)", layers=[INNER_RESISTANCE, ThermalStorageLayer(15, _gypsum_plaster), ThermalStorageLayer(240, _ytong), ThermalStorageLayer(20, _cement_plaster), OUTER_RESISTANCE], uoffset=0.05)

_inner_garage_wall        = ThermalStorageType("Aussenwand Garage (36)", layers=[INNER_RESISTANCE, ThermalStorageLayer(20, _cement_plaster), ThermalStorageLayer(365, _ytong), ThermalStorageLayer(20, _cement_plaster), INNER_RESISTANCE], uoffset=0.0)
_inner_11_wall            = ThermalStorageType("Innenwand (11)", layers=[INNER_RESISTANCE, ThermalStorageLayer(15, _gypsum_plaster), ThermalStorageLayer(115, _ytong), ThermalStorageLayer(15, _gypsum_plaster), INNER_RESISTANCE], uoffset=0.0)
_inner_17_wall            = ThermalStorageType("Innenwand (17)", layers=[INNER_RESISTANCE, ThermalStorageLayer(15, _gypsum_plaster), ThermalStorageLayer(170, _ytong), ThermalStorageLayer(15, _gypsum_plaster), INNER_RESISTANCE], uoffset=0.0)

_outer_36_tiles_wall      = ThermalStorageType("Aussenwand (36)", layers=[INNER_RESISTANCE, ThermalStorageLayer(10, _tiles), ThermalStorageLayer(365, _ytong), ThermalStorageLayer(20, _cement_plaster), OUTER_RESISTANCE], uoffset=0.05)
_inner_36_tiles_wall      = ThermalStorageType("Innenwand (36)", layers=[INNER_RESISTANCE, ThermalStorageLayer(10, _tiles), ThermalStorageLayer(365, _ytong), ThermalStorageLayer(20, _cement_plaster), INNER_RESISTANCE], uoffset=0.0)
_inner_11_tiles_wall      = ThermalStorageType("Innenwand (11)", layers=[INNER_RESISTANCE, ThermalStorageLayer(10, _tiles), ThermalStorageLayer(115, _ytong), ThermalStorageLayer(15, _gypsum_plaster), INNER_RESISTANCE], uoffset=0.0)
_inner_17_tiles_wall      = ThermalStorageType("Innenwand (17)", layers=[INNER_RESISTANCE, ThermalStorageLayer(10, _tiles), ThermalStorageLayer(170, _ytong), ThermalStorageLayer(15, _gypsum_plaster), INNER_RESISTANCE], uoffset=0.0)

_inner_36_tiles_reverse_wall = ThermalStorageType("Innenwand (36)", layers=[INNER_RESISTANCE, ThermalStorageLayer(20, _cement_plaster), ThermalStorageLayer(365, _ytong), ThermalStorageLayer(10, _tiles), INNER_RESISTANCE], uoffset=0.0)
_inner_11_tiles_reverse_wall = ThermalStorageType("Innenwand (11)", layers=[INNER_RESISTANCE, ThermalStorageLayer(15, _gypsum_plaster), ThermalStorageLayer(115, _ytong), ThermalStorageLayer(10, _tiles), INNER_RESISTANCE], uoffset=0.0)
_inner_17_tiles_reverse_wall = ThermalStorageType("Innenwand (17)", layers=[INNER_RESISTANCE, ThermalStorageLayer(15, _gypsum_plaster), ThermalStorageLayer(170, _ytong), ThermalStorageLayer(10, _tiles), INNER_RESISTANCE], uoffset=0.0)


_main_door                = ThermalBridgeType( uValue=1.400, uOffset=0.08 )
_utilityroom_garage_door  = ThermalBridgeType( uValue=1.700, uOffset=0.08 )
_outer_window             = ThermalBridgeType( uValue=0.970, uOffset=0.05 )

_indoor_door              = ThermalBridgeType( uValue=3.0, uOffset=0.0 )
_indoor_airspace          = ThermalBridgeType( uValue=10.0, uOffset=0.0 )
#_outer_shutter            = ThermalBridgeType( uValue=0.34 , uOffset=0.05 )

_first_sloping_window     = ThermalBridgeType( uValue=1.400, uOffset=0.1 )

# https://de.wikipedia.org/wiki/W%C3%A4rmedurchgangskoeffizient
_garage_window            = ThermalBridgeType( uValue=2.0  , uOffset=0.1 )
_garage_door              = ThermalBridgeType( uValue=3.49 , uOffset=0.1 )

_first_floor_height = 2.598
_second_floor_height = 2.423
_attic_floor_height = 2.10

garage_wall_total_width = 7.509
garage_part_1_width = 1.466 + (_inner_11_tiles_wall.getSize() / 2)
garage_part_2_width = 2.367 + _inner_11_wall.getSize()
garage_part_3_width = 1.415 + (_inner_11_wall.getSize() / 2) + (_inner_17_wall.getSize() / 2)
garage_part_4_width = garage_wall_total_width - garage_part_1_width - garage_part_2_width - garage_part_3_width
garage_height_streetside = 2.443
garage_height_gardenside = 2.248
garage_height_diff = garage_height_streetside - garage_height_gardenside

garage_area_1_height = garage_height_streetside - ((garage_part_1_width / 2) * garage_height_diff / garage_wall_total_width)
garage_area_2_height = garage_height_streetside - ((garage_part_1_width + (garage_part_2_width / 2)) * garage_height_diff / garage_wall_total_width)
garage_area_3_height = garage_height_streetside - ((garage_part_1_width + garage_part_2_width + (garage_part_3_width / 2)) * garage_height_diff / garage_wall_total_width)
garage_area_4_height = garage_height_streetside - ((garage_part_1_width + garage_part_2_width + garage_part_3_width + (garage_part_4_width / 2)) * garage_height_diff / garage_wall_total_width)

#print(3.286 + _inner_36_tiles_wall.getSizeInner() + _inner_17_tiles_wall.getSizeInner(), _first_floor_height + _ground_floor_tiles.getSizeInner() + _ground_ceiling.getSizeInner())

# *** I ***
ff_top_offset_1           = 1.015 # missing erker
ff_pos_top_livingroom_1   = ff_top_offset_1 + _outer_36_wall.getSize()
ff_pos_bottom_livingroom_1= ff_pos_top_livingroom_1 + 3.232
ff_pos_top_boxroom        = ff_pos_bottom_livingroom_1 + _inner_17_wall.getSize()
ff_pos_bottom_boxroom     = ff_pos_top_boxroom + 1.415
ff_pos_top_utilityroom    = ff_pos_bottom_boxroom + _inner_11_wall.getSize()
ff_pos_bottom_utilityroom = ff_pos_top_utilityroom + 2.367
ff_pos_top_guesttoilet    = ff_pos_bottom_utilityroom + _inner_11_tiles_wall.getSize()
ff_pos_bottom_guesttoilet = ff_pos_top_guesttoilet + 1.466

sf_top_offset_1           = 1.015 # missing erker
sf_pos_top_dressingroom   = sf_top_offset_1 + _outer_36_wall.getSize()
sf_pos_bottom_dressingroom= sf_pos_top_dressingroom + 4.487
sf_pos_top_bathroom       = sf_pos_bottom_dressingroom + _inner_11_tiles_wall.getSize()
sf_pos_bottom_bathroom    = sf_pos_top_bathroom + 3.769
# **********

# *** II ***
ff_top_offset_2           = 0
ff_pos_top_livingroom_2   = ff_top_offset_2 + _outer_36_wall.getSize()
ff_pos_bottom_livingroom_2= ff_pos_top_livingroom_2 + 6.317
ff_pos_top_corridor       = ff_pos_bottom_livingroom_2 + _inner_17_wall.getSize()
ff_pos_bottom_corridor    = ff_pos_top_corridor + 3.485

sf_top_offset_2           = 0
sf_pos_top_bedroom        = sf_top_offset_2 + _outer_36_wall.getSize()
sf_pos_bottom_bedroom     = sf_pos_top_bedroom + 4.244
sf_pos_top_corridor       = sf_pos_bottom_bedroom + _inner_11_wall.getSize()
sf_pos_bottom_corridor    = sf_pos_top_corridor + 5.619
# **********

# *** III ***
ff_top_offset_3           = 1.015 # missing erker
ff_pos_top_livingroom_3   = ff_top_offset_3 + _outer_36_wall.getSize()
ff_pos_bottom_livingroom_3= ff_pos_top_livingroom_3 + 5.303
ff_pos_top_workroom       = ff_pos_bottom_livingroom_3 + _inner_17_wall.getSize()
ff_pos_bottom_workroom    = ff_pos_top_workroom + 3.486

sf_top_offset_3           = 1.015 # missing erker
sf_pos_top_makeuproom     = sf_top_offset_3 + _outer_36_wall.getSize()
sf_pos_bottom_makeuproom  = sf_pos_top_makeuproom + 4.449
sf_pos_top_fitnessroom       = sf_pos_bottom_makeuproom + _inner_11_wall.getSize()
sf_pos_bottom_fitnessroom    = sf_pos_top_fitnessroom + 4.372
# **********

#print("LIVINGROOM 3: ", ff_pos_bottom_livingroom_3 - ff_pos_top_livingroom_3)
#print(sf_pos_bottom_makeuproom - ff_pos_top_livingroom_3 + _inner_11_wall.getSize() / 2)
#print(ff_pos_bottom_livingroom_3 - sf_pos_top_workroom + _inner_11_wall.getSize() / 2)

#----------------------------
#print("SCHMINKZIMMER 3: ", sf_pos_bottom_makeuproom - sf_pos_top_makeuproom)
#print(4.449)

#print("FITNES 3: ", sf_pos_bottom_fitnessroom - sf_pos_top_fitnessroom)
#print(ff_pos_bottom_livingroom_3 - sf_pos_top_fitnessroom + _inner_17_wall.getSize() / 2)
#print(sf_pos_bottom_fitnessroom - ff_pos_top_workroom + _inner_17_wall.getSize() / 2)

#print(ff_pos_bottom_boxroom - sf_pos_top_bathroom + _inner_11_tiles_wall.getSize() / 2)
#print(ff_pos_bottom_boxroom - sf_pos_top_bathroom + _inner_11_wall.getSize() / 2)

#p_pv  = abs(self._readFloat("pPV_Power"))              # Item-Namen anpassen
#p_bat = abs(self._readFloat("pBattery_Power"))
#hp_on = Registry.getItemState("pGF_Utilityroom_Heatpump_Compressor_State") == scope.ON

#gain  = 25.0                                   # Kühlschrank
#gain += 20.0
#gain += 0.03 * p_pv_to_house
#gain += 0.02 * p_bat_charge                    # PV → Akku (MPPT + DC/DC + Zellen)
#gain += 0.035 * p_bat_discharge                # Akku → Haus (Zellen + DC/DC + DC/AC)
#gain += 15.0                                   # BMS-Standby
#gain += 70.0 if hp_on else 0.0                 # Sole-WP netto

def deviceHeatingHeatpump(room, room_state, building_state, registry):
    # Electricity consumption from the device itself. Not from the compressor. Is 1:1 directly converted to heating energy
    power = registry.getItemState("pGF_Utilityroom_Electricity_Heatpump_Main_Meter_Power").intValue()
    #if item_states['pGF_Utilityroom_Heatpump_WP_Leistungsanforderung'] > 0:
    #    power += 50.0
    #    if item_states['pGF_Utilityroom_Heatpump_WP_Vorlauftemperatur'] > 40:
    #      power += 30.0
    return power

def deviceHeatingInverter(room, room_state, building_state, registry):
    pv_production = registry.getItemState('pGF_Garage_Solar_Inverter_ProductionActivePower').intValue() # DC Power
    storage_charge_power = registry.getItemState('pGF_Garage_Solar_Storage_ChargerPower').intValue()
    storage_discharge_power = registry.getItemState('pGF_Garage_Solar_Storage_DischargerPower').intValue()
    #sell_to_grid_power = registry.getItemState('pGF_Garage_Solar_Inverter_SellToGridPower').intValue()

    p_pv_to_ac = max(pv_production - storage_charge_power, 0)                 # PV → Haus + Netz (DC/AC)
    p_pv_to_bat_charge = max(pv_production - p_pv_to_ac, 0)                   # PV → Akku (DC/DC)
    p_bat_discharge = storage_discharge_power                                 # Akku → Haus + Netz (DC/AC)
    grid_to_bat_charge = max(storage_charge_power - p_pv_to_bat_charge, 0)    # Netz → Akku (AC/DC)

    power = 20.0                          # Wechselrichter Grundlast
    power += 15.0                         # BMS-Standby
    power += p_pv_to_ac * 0.03
    power += p_pv_to_bat_charge * 0.02
    power += grid_to_bat_charge * 0.035
    power += p_bat_discharge * 0.035

    return power

BuildingConfig = Building(rooms = [
    Room(
        name='GF_Garage',
        ventilation = None,
        # width * height * ((height garden side + height street side) / 2)
        volume=3.288 * 7.509 * ((2.248 + 2.443) / 2),
        walls=[
            Wall(direction=Direction.FLOOR,   type=_ground_garage,             width=3.288, height=7.509),
            Wall(direction=Direction.CEILING, type=_garage_ceiling,            width=3.288, height=7.509),
            Wall(direction=Direction.EAST,    type=_outer_24_wall,             width=3.288, height=2.443, transitions=[
                Door(type=_garage_door,width=0.982, height=2.139),
            ]),
            Wall(direction=Direction.SOUTH,   type=_outer_24_wall,             width=7.509, height=(2.248 + 2.443) / 2),
            Wall(direction=Direction.WEST,    type=_outer_24_wall,             width=3.288, height=2.248, transitions=[
                Door(type=_garage_door,width=0.979, height=1.990),
                Window(type=_garage_window,width=0.892, height=1.000)
            ]),
            Wall(direction=Direction.NORTH,   type=_inner_garage_wall,         width=garage_part_4_width, height=garage_area_4_height, bound="GF_Livingroom"),
            Wall(direction=Direction.NORTH,   type=_inner_garage_wall,         width=garage_part_3_width, height=garage_area_3_height, bound="GF_Boxroom"),
            Wall(direction=Direction.NORTH,   type=_inner_garage_wall,         width=garage_part_2_width, height=garage_area_2_height, bound="GF_Utilityroom", transitions=[
                Door(type=_utilityroom_garage_door, width=0.856, height=2.129)
            ]),
            Wall(direction=Direction.NORTH,   type=_inner_36_tiles_reverse_wall,         width=garage_part_1_width, height=garage_area_1_height, bound="GF_Guesttoilet")
        ],
        devices = [
            Device(name="Kühlschrank", default=20),
            Device(name="Wärmepumpe", default=35, callback=deviceHeatingHeatpump),
            Device(name="Wechselrichter", default=60, callback=deviceHeatingInverter)
        ]
    ),
    Room(
        name='GF_Boxroom',
        ventilation = Ventilation(extract=20),
        volume=3.288 * 1.415 * _first_floor_height,
        walls=[
            Wall(direction=Direction.FLOOR,   type=_ground_floor_tiles,        width=3.288, height=1.415),
            Wall(direction=Direction.CEILING, type=_ground_ceiling,            width=3.288, height=sf_pos_bottom_dressingroom - ff_pos_top_boxroom + _inner_11_tiles_wall.getSize() / 2, skipped_area_offsets=[Direction.EAST], bound="FF_Bedroom"), # Dressingroom
            Wall(direction=Direction.CEILING, type=_ground_ceiling,            width=3.288, height=ff_pos_bottom_boxroom - sf_pos_top_bathroom + _inner_11_tiles_wall.getSize() / 2, skipped_area_offsets=[Direction.WEST], bound="FF_Bathroom"),
            Wall(direction=Direction.EAST,    type=_inner_11_wall,             width=3.288, height=_first_floor_height, bound="GF_Utilityroom"),
            Wall(direction=Direction.SOUTH,   type=_inner_garage_wall,         width=1.415, height=_first_floor_height, bound="GF_Garage"),
            Wall(direction=Direction.WEST,    type=_inner_17_wall,             width=3.288, height=_first_floor_height, bound="GF_Livingroom", transitions=[
                RoomDoor(type=_indoor_door, width=0.821, height=2.101, isClosed=True)
            ]),
            Wall(direction=Direction.NORTH,   type=_inner_17_wall,             width=1.415, height=_first_floor_height, bound="GF_Livingroom")
        ],
        devices = [
            Device(name="Gefrierschrank", default=20)
        ]
    ),
    Room(
        name='GF_Utilityroom',
        ventilation = Ventilation(extract=20),
        # TODO check
        #heatingVolume=27.04,
        volume=3.302 * 2.367 * _first_floor_height,
        walls=[
            Wall(direction=Direction.FLOOR,   type=_ground_floor_tiles,        width=3.302, height=2.367),
            Wall(direction=Direction.CEILING, type=_ground_ceiling,            width=3.302, height=2.367, bound="FF_Bathroom"), # Bathroom (Fullsize)
            Wall(direction=Direction.EAST,    type=_inner_11_tiles_reverse_wall, width=3.302, height=_first_floor_height, bound="GF_Guesttoilet"),
            Wall(direction=Direction.SOUTH,   type=_inner_garage_wall,         width=2.367, height=_first_floor_height, bound="GF_Garage", transitions=[
                Door(type=_utilityroom_garage_door, width=0.856, height=2.129)
            ]),
            Wall(direction=Direction.WEST,    type=_inner_11_wall,             width=3.302, height=_first_floor_height, bound="GF_Boxroom"),

            Wall(direction=Direction.NORTH,   type=_inner_17_wall,             width=ff_pos_top_corridor - _inner_17_wall.getSize() / 2 - ff_pos_top_utilityroom, height=_first_floor_height, bound="GF_Livingroom"),
            Wall(direction=Direction.NORTH,   type=_inner_17_wall,             width=ff_pos_bottom_utilityroom - (ff_pos_top_corridor - _inner_17_wall.getSize() / 2), height=_first_floor_height, bound="GF_Corridor", transitions=[
                RoomDoor(type=_indoor_door, width=0.823, height=2.102, isClosed=True)
            ])
        ],
        devices = [
            Device(name="Wärmespeicher", default=60), # depending on inner and outer storage temperature
        ]
    ),
    Room(
        name='GF_Guesttoilet',
        ventilation = Ventilation(extract=38),
        additionalRadiator=True,
        heatingVolume=45.0, # these and all following volume flow rates are based on calculations of the hydraulic balancing calculation.
        volume=3.286 * 1.466 * _first_floor_height,
        walls=[
            Wall(direction=Direction.FLOOR,   type=_ground_floor_tiles,        width=3.286, height=1.466),
            Wall(direction=Direction.CEILING, type=_ground_ceiling,            width=3.286, height=sf_pos_bottom_bathroom - ff_pos_top_guesttoilet + _inner_11_tiles_wall.getSize() / 2, skipped_area_offsets=[Direction.WEST], bound="FF_Bathroom"),
            Wall(direction=Direction.CEILING, type=_ground_ceiling,            width=3.286, height=ff_pos_bottom_guesttoilet - sf_pos_bottom_bathroom - _outer_36_tiles_wall.getSizeInner(), skipped_area_offsets=[Direction.WEST]), # unter Bad-Drempel und Abseite
            Wall(direction=Direction.EAST,    type=_outer_36_tiles_wall,     width=3.286, height=_first_floor_height, transitions=[
                Window(type=_outer_window, width=0.714, height=1.382, contactItem='pGF_Guesttoilet_Openingcontact_Window_State', shutterItem='pGF_Guesttoilet_Shutter_Control', shutterArea=0.1292)
            ]),
            Wall(direction=Direction.SOUTH,   type=_inner_36_tiles_wall,     width=1.466, height=_first_floor_height, bound="GF_Garage"),
            Wall(direction=Direction.WEST,    type=_inner_11_tiles_wall,     width=3.286, height=_first_floor_height, bound="GF_Utilityroom"),
            Wall(direction=Direction.NORTH,   type=_inner_17_tiles_wall,     width=1.466, height=_first_floor_height, bound="GF_Corridor", transitions=[
                RoomDoor(type=_indoor_door, width=0.697, height=2.100)
            ])
        ]
    ),
    Room(
        name='GF_Livingroom',
        sensorSensitivity = 0.02,
        ventilation = Ventilation(extract=30, supply=35),
        heatingVolume=108.0 + 108.0 + 60.0,
        volume= ((3.503 * 3.232) + (3.234 * 6.317) + (3.510 * 5.303)) * _first_floor_height,
        walls=[
            # Kitchen
            Wall(direction=Direction.FLOOR,   type=_ground_floor_tiles,        width=3.503, height=3.232, skipped_area_offsets=[Direction.NORTH]),
            Wall(direction=Direction.CEILING, type=_ground_ceiling,            width=3.503, height=3.232, skipped_area_offsets=[Direction.NORTH], bound="FF_Bedroom"), # Dressingroom (Fullsize)

            # Livingroom
            # Boden in denselben Streifen wie die Decke, damit die Randzuschläge abschnittsweise stimmen
            Wall(direction=Direction.FLOOR,   type=_ground_floor_parquet,      width=3.234 + (_inner_17_wall.getSize() / 2), height=sf_pos_bottom_bedroom - ff_pos_top_livingroom_2 + _inner_11_wall.getSize() / 2, skipped_area_offsets=[Direction.SOUTH, Direction.NORTH, Direction.EAST]),
            Wall(direction=Direction.FLOOR,   type=_ground_floor_parquet,      width=3.234 + (_inner_17_wall.getSize() / 2), height=ff_pos_bottom_livingroom_2 - sf_pos_top_corridor + _inner_11_wall.getSize() / 2, skipped_area_offsets=[Direction.NORTH, Direction.WEST]),
            Wall(direction=Direction.FLOOR,   type=_ground_floor_parquet,      width=3.510 - (_inner_17_wall.getSize() / 2), height=5.303, skipped_area_offsets=[Direction.SOUTH]),

            Wall(direction=Direction.CEILING, type=_ground_ceiling,            width=3.234 + (_inner_17_wall.getSize() / 2), height=sf_pos_bottom_bedroom - ff_pos_top_livingroom_2 + _inner_11_wall.getSize() / 2, skipped_area_offsets=[Direction.SOUTH, Direction.NORTH, Direction.EAST], bound="FF_Bedroom"),
            Wall(direction=Direction.CEILING, type=_ground_ceiling,            width=3.234 + (_inner_17_wall.getSize() / 2), height=ff_pos_bottom_livingroom_2 - sf_pos_top_corridor + _inner_11_wall.getSize() / 2, skipped_area_offsets=[Direction.NORTH, Direction.WEST], bound="FF_Corridor"),

            Wall(direction=Direction.CEILING, type=_ground_ceiling,            width=3.510 - (_inner_17_wall.getSize() / 2), height=sf_pos_bottom_makeuproom - ff_pos_top_livingroom_3 + _inner_11_wall.getSize() / 2, skipped_area_offsets=[Direction.NORTH, Direction.EAST], bound="FF_Makeuproom"),
            Wall(direction=Direction.CEILING, type=_ground_ceiling,            width=3.510 - (_inner_17_wall.getSize() / 2), height=ff_pos_bottom_livingroom_3 - sf_pos_top_fitnessroom + _inner_11_wall.getSize() / 2, skipped_area_offsets=[Direction.NORTH, Direction.WEST], bound="FF_Fitnessroom"),

            # Kitchen
            Wall(direction=Direction.EAST,    type=_inner_17_wall,             width=3.503 - _inner_17_wall.getSize(), height=_first_floor_height, bound="GF_Boxroom", transitions=[
                RoomDoor(type=_indoor_door, width=0.821, height=2.101, isClosed=True)
            ]),
            Wall(direction=Direction.SOUTH,   type=_inner_garage_wall,         width=garage_part_4_width - (_inner_17_wall.getSize() / 2), height=_first_floor_height, bound="GF_Garage"),
            Wall(direction=Direction.SOUTH,   type=_outer_36_wall,             width=3.232 - garage_part_4_width + (_inner_17_wall.getSize() / 2), height=_first_floor_height),
            Wall(direction=Direction.WEST,    type=_outer_36_wall,             width=3.503 - _outer_36_wall.getSizeInner(), height=_first_floor_height, skipped_area_offsets=[Direction.NORTH], transitions=[
                Window(type=_outer_window, width=1.738, height=1.266, contactItem='pGF_Kitchen_Openingcontact_Window_State', shutterItem='pGF_Kitchen_Shutter_Control', shutterArea=0.2992, radiationArea=0.645*1.01*2.0, sunProtectionItem="pOther_Automatic_State_Sunprotection_Livingroom"),
            ]),

            # Livingroom
            Wall(direction=Direction.SOUTH,   type=_outer_36_wall,             width=1.015 - _outer_36_wall.getSizeInner(), height=_first_floor_height, skipped_area_offsets=[Direction.EAST]),
            Wall(direction=Direction.WEST,    type=_outer_36_wall,             width=3.234, height=_first_floor_height, transitions=[
                Window(type=_outer_window, width=2.488, height=2.377, contactItem='pGF_Livingroom_Openingcontact_Window_Terrace_State', shutterItem='pGF_Livingroom_Shutter_Terrace_Control', shutterArea=0.4267, radiationArea=0.625*2.13*3.0),
            ]),
            Wall(direction=Direction.NORTH,   type=_outer_36_wall,             width=1.015 - _outer_36_wall.getSizeInner(), height=_first_floor_height, skipped_area_offsets=[Direction.EAST]),
            Wall(direction=Direction.WEST,    type=_outer_36_wall,             width=3.506 - _outer_36_wall.getSizeInner(), height=_first_floor_height, skipped_area_offsets=[Direction.SOUTH], transitions=[
                Window(type=_outer_window, width=1.741, height=2.377, contactItem='pGF_Livingroom_Openingcontact_Window_Couch_State', shutterItem='pGF_Livingroom_Shutter_Couch_Control', shutterArea=0.2992, radiationArea=0.625*2.13*2.0)
            ]),
            Wall(direction=Direction.NORTH,   type=_outer_36_wall,             width=5.303, height=_first_floor_height),
            Wall(direction=Direction.EAST,    type=_inner_17_wall,             width=3.307 + _inner_17_wall.getSize() / 2, height=_first_floor_height, bound="GF_Workroom"),
            Wall(direction=Direction.EAST,    type=_inner_17_wall,             width=3.236 + _inner_17_wall.getSize() / 2, height=_first_floor_height, bound="GF_Corridor", transitions=[
                RoomDoor(type=_indoor_door, width=1.307, height=2.102)
            ]),

            Wall(direction=Direction.SOUTH,   type=_inner_17_wall,             width=2.068 - (1.415 + _inner_17_wall.getSize() + _inner_11_wall.getSize() / 2), height=_first_floor_height, bound="GF_Utilityroom"),
            Wall(direction=Direction.SOUTH,   type=_inner_17_wall,             width=1.415 + _inner_11_wall.getSize() / 2, height=_first_floor_height, bound="GF_Boxroom")
        ],
        devices = [
            Device(name="Kühlschrank", default=20),
        ]
    ),
    Room(
        name='GF_Workroom',
        ventilation = Ventilation(supply=24),
        heatingVolume=90.0,
        volume=3.307 * 3.486 * _first_floor_height,
        walls=[
            Wall(direction=Direction.FLOOR,   type=_ground_floor_parquet,      width=3.307, height=3.486),
            Wall(direction=Direction.CEILING, type=_ground_ceiling,            width=3.307, height=3.486, bound="FF_Fitnessroom"), # Workroom (Fullsize)
            Wall(direction=Direction.EAST,    type=_outer_36_wall,             width=3.307, height=_first_floor_height, transitions=[
                Window(type=_outer_window, width=1.488, height=1.383, contactItem='pGF_Workroom_Openingcontact_Window_State', shutterItem='pGF_Workroom_Shutter_Control', shutterArea=0.2567)
            ]),
            Wall(direction=Direction.SOUTH,   type=_inner_17_wall,             width=3.486, height=_first_floor_height, bound="GF_Corridor", transitions=[
                RoomDoor(type=_indoor_door, width=0.822, height=2.100)
            ]),
            Wall(direction=Direction.WEST,    type=_inner_17_wall,             width=3.307, height=_first_floor_height, bound="GF_Livingroom"),
            Wall(direction=Direction.NORTH,   type=_outer_36_wall,             width=3.486, height=_first_floor_height)
        ],
    ),
    Room(
        name='GF_Corridor',
        ventilation=None,
        heatingVolume=54.0,
        volume=(3.236 * 3.485 * _first_floor_height) + (3.236 * 2.961 * _first_floor.getSize() / 2), # add '_first_floor.getSize() / 2' for missing ceiling to height
        walls=[
            Wall(direction=Direction.FLOOR,   type=_ground_floor_tiles,        width=3.236, height=3.485),
            Wall(direction=Direction.CEILING, type=_ground_ceiling,            width=3.236, height=3.485, bound="FF_Corridor", transitions=[ # Corridor (Fullsize)
                Airspace(type=_indoor_airspace, width=3.236, height=2.961)
            ]),
            Wall(direction=Direction.EAST,    type=_outer_36_wall,             width=3.236, height=_first_floor_height + _first_floor.getSize() / 2, transitions=[ # add '_first_floor.getSize() / 2' for missing ceiling to height
                Door(type=_main_door, width=1.992, height=2.369, contactItem='pGF_Corridor_Openingcontact_Door_State')
            ]),
            Wall(direction=Direction.SOUTH,   type=_inner_17_tiles_reverse_wall, width=ff_pos_bottom_corridor - (ff_pos_top_guesttoilet - _inner_11_tiles_wall.getSize() / 2), height=_first_floor_height, bound="GF_Guesttoilet", transitions=[
                RoomDoor(type=_indoor_door, width=0.697, height=2.100)
            ]),
            Wall(direction=Direction.SOUTH,   type=_inner_17_wall,             width=(ff_pos_top_guesttoilet - _inner_11_tiles_wall.getSize() / 2) - ff_pos_top_corridor, height=_first_floor_height, bound="GF_Utilityroom", transitions=[
                RoomDoor(type=_indoor_door, width=0.823, height=2.102, isClosed=True)
            ]),
            Wall(direction=Direction.WEST,    type=_inner_17_wall,             width=3.236, height=_first_floor_height, bound="GF_Livingroom", transitions=[
                RoomDoor(type=_indoor_door, width=1.307, height=2.102)
            ]),
            Wall(direction=Direction.NORTH,   type=_inner_17_wall,             width=3.485, height=_first_floor_height, bound="GF_Workroom", transitions=[
                RoomDoor(type=_indoor_door, width=0.822, height=2.100)
            ])
        ],

    ),
    Room(
        name='FF_Corridor',
        ventilation=None,
        heatingVolume=42.0,
        volume=(3.237 * 5.619 * _second_floor_height) + (3.237 * 2.961 * _first_floor.getSize() / 2) - (3.237 * 1.532 * 1.533 / 2),
        walls=[
            Wall(direction=Direction.FLOOR,   type=_first_floor,               width=3.237, height=sf_pos_bottom_corridor - ff_pos_top_corridor + _inner_17_wall.getSize() / 2, skipped_area_offsets=[Direction.WEST], bound="GF_Corridor", transitions=[
                Airspace(type=_indoor_airspace, width=3.237, height=2.961)
            ]),
            Wall(direction=Direction.FLOOR,   type=_first_floor,               width=3.237, height=ff_pos_bottom_livingroom_2 - sf_pos_top_corridor + _inner_17_wall.getSize() / 2, skipped_area_offsets=[Direction.EAST],  bound="GF_Livingroom"),
            Wall(direction=Direction.CEILING, type=_first_sloping_ceiling,     width=3.237, height=2.167, skipped_area_offsets=[Direction.WEST],  transitions=[
                Window(type=_first_sloping_window, width=0.78, height=1.40)
            ]),
            Wall(direction=Direction.CEILING, type=_first_ceiling,             width=3.244, height=5.619 - 1.532, skipped_area_offsets=[Direction.EAST], bound="FF_Attic"),

            Wall(direction=Direction.EAST,    type=_outer_36_wall,             width=3.244, height=(_second_floor_height + _first_floor.getSize() / 2) - 1.532),

            # Stück hinter dem Bad-Drempel (Abseite)
            Wall(direction=Direction.SOUTH,   type=_inner_17_tiles_reverse_wall, width=sf_pos_bottom_corridor - sf_pos_bottom_bathroom - _outer_36_tiles_wall.getSizeInner(), height=_second_floor_height, area_offset=1.532 * 1.533 / -2 + 0.940 * 0.940 / 2),

            # Wand zum Bad
            Wall(direction=Direction.SOUTH,   type=_inner_17_tiles_reverse_wall, width=sf_pos_bottom_bathroom + _outer_36_tiles_wall.getSizeInner() - (sf_pos_bottom_dressingroom + _inner_11_tiles_wall.getSize() / 2), height=_second_floor_height, area_offset=0.940 * 0.940 / -2, bound="FF_Bathroom", transitions=[
                RoomDoor(type=_indoor_door, width=0.820, height=2.107)
            ]),

            Wall(direction=Direction.SOUTH,   type=_inner_17_wall,             width=(sf_pos_bottom_dressingroom + _inner_11_tiles_wall.getSize() / 2) - sf_pos_top_corridor, height=_second_floor_height, bound="FF_Bedroom"), # Dressingroom

            Wall(direction=Direction.WEST,    type=_inner_11_wall,             width=3.237, height=_second_floor_height, bound="FF_Bedroom", transitions=[
                RoomDoor(type=_indoor_door, width=0.825, height=2.105)
            ]),
            Wall(direction=Direction.NORTH,   type=_inner_17_wall,             width=(sf_pos_bottom_makeuproom + _inner_11_wall.getSize() / 2) - sf_pos_top_corridor, height=_second_floor_height, bound="FF_Makeuproom", transitions=[
                RoomDoor(type=_indoor_door, width=0.821, height=2.106)
            ]),
            Wall(direction=Direction.NORTH,   type=_inner_17_wall,             width=sf_pos_bottom_corridor - (sf_pos_bottom_makeuproom + _inner_11_wall.getSize() / 2), height=_second_floor_height, area_offset=1.532 * 1.533 / -2, bound="FF_Fitnessroom", transitions=[
                RoomDoor(type=_indoor_door, width=0.821, height=2.109, isClosed=True)
            ])
        ]
    ),
    Room(
        name='FF_Fitnessroom',
        ventilation = Ventilation(supply=20),
        heatingVolume=45.0,
        volume=(3.291 * 4.372 * _second_floor_height) - (3.291 * 1.532 * 1.533 / 2),
        walls=[
            Wall(direction=Direction.FLOOR,   type=_first_floor, width=3.291, height=sf_pos_bottom_fitnessroom - ff_pos_top_workroom + _inner_17_wall.getSize() / 2, skipped_area_offsets=[Direction.WEST], bound="GF_Workroom"),
            Wall(direction=Direction.FLOOR,   type=_first_floor, width=3.291, height=ff_pos_bottom_livingroom_3 - sf_pos_top_fitnessroom + _inner_17_wall.getSize() / 2, skipped_area_offsets=[Direction.EAST], bound="GF_Livingroom"),

            Wall(direction=Direction.CEILING, type=_first_ceiling, width=3.291, height=2.839, skipped_area_offsets=[Direction.EAST], bound="FF_Attic"),
            Wall(direction=Direction.CEILING, type=_first_sloping_ceiling, width=3.291, height=2.167, skipped_area_offsets=[Direction.WEST]),


            Wall(direction=Direction.EAST,    type=_outer_36_wall, width=3.291, height=0.900),
            Wall(direction=Direction.SOUTH,   type=_inner_17_wall, width=4.372, height=_second_floor_height, area_offset=1.532 * 1.533 / -2, bound="FF_Corridor", transitions=[
                RoomDoor(type=_indoor_door, width=0.821, height=2.109, isClosed=True)
            ]),
            Wall(direction=Direction.WEST,    type=_inner_11_wall, width=3.291, height=_second_floor_height, bound="FF_Makeuproom"),
            Wall(direction=Direction.NORTH,   type=_outer_36_wall, width=4.372, height=_second_floor_height, area_offset=1.532 * 1.533 / -2, transitions=[
                Window(type=_outer_window, width=1.490, height=1.253, contactItem='pFF_Fitnessroom_Openingcontact_Window_State', shutterItem='pFF_Fitnessroom_Shutter_Control', shutterArea=0.2567)
            ]),
        ]
    ),
    Room(
        name='FF_Makeuproom',
        ventilation = Ventilation(supply=20),
        heatingVolume=45.0,
        volume=(3.294 * 4.449 * _second_floor_height) - (3.294 * 1.532 * 1.533 / 2),
        walls=[
            Wall(direction=Direction.FLOOR,   type=_first_floor,               width=3.294, height=4.449, bound="GF_Livingroom"),
            Wall(direction=Direction.CEILING, type=_first_ceiling,             width=3.294, height=2.917, skipped_area_offsets=[Direction.WEST], bound="FF_Attic"),
            Wall(direction=Direction.CEILING, type=_first_sloping_ceiling,     width=3.294, height=2.167, skipped_area_offsets=[Direction.EAST]),
            Wall(direction=Direction.EAST,    type=_inner_11_wall,             width=3.294, height=_second_floor_height, bound="FF_Fitnessroom"),
            Wall(direction=Direction.SOUTH,   type=_inner_17_wall,             width=sf_pos_bottom_makeuproom - (sf_pos_top_corridor - _inner_11_wall.getSize() / 2), height=_second_floor_height, bound="FF_Corridor", transitions=[
                RoomDoor(type=_indoor_door, width=0.821, height=2.106)
            ]),
            Wall(direction=Direction.SOUTH,   type=_inner_17_wall,             width=(sf_pos_top_corridor - _inner_11_wall.getSize() / 2) - sf_pos_top_makeuproom, height=_second_floor_height, area_offset=1.532 * 1.533 / -2, skipped_area_offsets=[Direction.WEST], bound="FF_Bedroom"),
            Wall(direction=Direction.WEST,    type=_outer_36_wall,             width=3.294, height=0.900),
            Wall(direction=Direction.NORTH,   type=_outer_36_wall,             width=4.449, height=_second_floor_height, area_offset=1.532 * 1.533 / -2, transitions=[
                Window(type=_outer_window, width=1.490, height=2.106, contactItem='pFF_Makeuproom_Openingcontact_Window_State', shutterItem='pFF_Makeuproom_Shutter_Control', shutterArea=0.2567)
            ]),
        ]
    ),
    Room(
        name='FF_Bedroom',
        ventilation = Ventilation(supply=40),
        heatingVolume=42.0 + 42.0,
        volume=(3.239 * 4.244 * _second_floor_height) + (3.272 * 4.487 * _second_floor_height) - (3.272 * 1.532 * 1.533 / 2) + (0.225 * 3.177 * _second_floor_height) - (0.225 * 1.532 * 1.533 / 2),
        walls=[
            # Bedroom
            Wall(direction=Direction.FLOOR,   type=_first_floor,               width=3.239, height=4.244, skipped_area_offsets=[Direction.SOUTH], bound="GF_Livingroom"),
            Wall(direction=Direction.CEILING, type=_first_ceiling,             width=3.239, height=4.244, skipped_area_offsets=[Direction.SOUTH], bound="FF_Attic"),
            Wall(direction=Direction.EAST,    type=_inner_11_wall,             width=3.239, height=_second_floor_height, bound="FF_Corridor", transitions=[
                RoomDoor(type=_indoor_door, width=0.825, height=2.105)
            ]),
            Wall(direction=Direction.SOUTH,   type=_first_sloping_ceiling, width=1.518, height=1.526, area_offset=1.518 * 1.526 / -2 - 1.518 * _first_floor.getSizeInner(), skipped_area_offsets=[Direction.EAST]), # Dreieck über der Ankleide-Schräge
            Wall(direction=Direction.SOUTH,   type=_outer_36_wall, width=1.004, height=_second_floor_height),
            Wall(direction=Direction.WEST,    type=_outer_36_wall, width=3.239, height=_second_floor_height, transitions=[
                Window(type=_outer_window, width=2.489, height=1.254, contactItem='pFF_Bedroom_Openingcontact_Window_State', shutterItem='pFF_Bedroom_Shutter_Control', shutterArea=0.4267, radiationArea=0.615*1.00*3.0, sunProtectionItem="pOther_Automatic_State_Sunprotection_Bedroom"),
            ]),
            Wall(direction=Direction.NORTH,   type=_outer_36_wall, width=1.004, height=_second_floor_height, area_offset=1.518 * 1.526 / 2), # is the oposite part of the next area_offset
            Wall(direction=Direction.NORTH,   type=_inner_17_wall, width=4.244-1.004, height=_second_floor_height, area_offset=1.518 * 1.526 / -2, bound="FF_Makeuproom"),

            # Dressingroom
            #Wall(direction=Direction.FLOOR,   type=_first_floor,               width=3.272, height=4.487 ,bound="GF_Livingroom"),
            Wall(direction=Direction.FLOOR,   type=_first_floor,               width=3.272, height=ff_pos_bottom_livingroom_1 - sf_pos_top_dressingroom + _inner_17_wall.getSize() / 2, skipped_area_offsets=[Direction.EAST, Direction.NORTH], bound="GF_Livingroom"),
            Wall(direction=Direction.FLOOR,   type=_first_floor,               width=0.225, height=3.177, skipped_area_offsets=[Direction.SOUTH, Direction.NORTH], bound="GF_Livingroom"),
            Wall(direction=Direction.FLOOR,   type=_first_floor,               width=3.272, height=sf_pos_bottom_dressingroom - ff_pos_top_boxroom + _inner_17_wall.getSize() / 2, skipped_area_offsets=[Direction.WEST], bound="GF_Boxroom"),

            Wall(direction=Direction.CEILING, type=_first_ceiling,             width=3.272, height=2.971, skipped_area_offsets=[Direction.NORTH], bound="FF_Attic"),
            Wall(direction=Direction.CEILING, type=_first_ceiling,             width=0.225, height=1.651, skipped_area_offsets=[Direction.SOUTH, Direction.NORTH], bound="FF_Attic"),
            Wall(direction=Direction.CEILING, type=_first_sloping_ceiling,     width=3.497, height=2.167),
            Wall(direction=Direction.EAST,    type=_inner_11_tiles_reverse_wall, width=3.272, height=_second_floor_height, bound="FF_Bathroom"),
            Wall(direction=Direction.SOUTH,   type=_outer_36_wall,             width=4.487, height=_second_floor_height, area_offset=1.518 * 1.526 / -2, transitions=[
                Window(type=_outer_window, width=1.109, height=1.255, contactItem='pFF_Dressingroom_Openingcontact_Window_State', shutterItem='pFF_Dressingroom_Shutter_Control', shutterArea=0.19295, radiationArea=0.86*1.00, sunProtectionItem="pOther_Automatic_State_Sunprotection_Dressingroom")
            ]),
            Wall(direction=Direction.WEST,    type=_outer_36_wall,             width=3.497, height=0.900),

            Wall(direction=Direction.NORTH,   type=_inner_17_wall,             width=sf_pos_bottom_dressingroom - (sf_pos_top_corridor - _inner_11_wall.getSize() / 2), height=_second_floor_height, skipped_area_offsets=[Direction.WEST], bound="FF_Corridor")
        ]
    ),
    Room(
        name='FF_Bathroom',
        ventilation = Ventilation(extract=36),
        additionalRadiator=True,
        heatingVolume=42.0,
        volume=(3.274 * 3.769 * _second_floor_height) - (3.274 * 0.940 * 0.940 / 2),
        walls=[
            #                                                                                             Ankleide - (Küche + (17erWand HWR / 2)) = Rest welcher für den Boxroom verwendet wird
            Wall(direction=Direction.FLOOR,   type=_first_floor,               width=3.274, height=ff_pos_bottom_boxroom - sf_pos_top_bathroom + _inner_11_wall.getSize() / 2, skipped_area_offsets=[Direction.EAST], bound="GF_Boxroom"),
            Wall(direction=Direction.FLOOR,   type=_first_floor,               width=3.274, height=ff_pos_bottom_utilityroom - ff_pos_top_utilityroom + _inner_11_wall.getSize() / 2 + _inner_11_tiles_wall.getSize() / 2, skipped_area_offsets=[Direction.EAST, Direction.WEST], bound="GF_Utilityroom"),
            Wall(direction=Direction.FLOOR,   type=_first_floor,               width=3.274, height=sf_pos_bottom_bathroom - ff_pos_top_guesttoilet + _inner_11_tiles_wall.getSize() / 2, skipped_area_offsets=[Direction.WEST], bound="GF_Guesttoilet"),

            Wall(direction=Direction.CEILING, type=_first_ceiling,             width=3.274, height=2.845, skipped_area_offsets=[Direction.EAST], bound="FF_Attic"),
            Wall(direction=Direction.CEILING, type=_first_sloping_ceiling,     width=3.274, height=1.335, skipped_area_offsets=[Direction.WEST]),
            Wall(direction=Direction.EAST,    type=_outer_36_tiles_wall,       width=3.274, height=1.483),
            Wall(direction=Direction.SOUTH,   type=_outer_36_tiles_wall,       width=3.769, height=_second_floor_height, area_offset=0.940 * 0.940 / -2, transitions=[
                Window(type=_outer_window, width=1.089, height=1.259, contactItem='pFF_Bathroom_Openingcontact_Window_State', shutterItem='pFF_Bathroom_Shutter_Control', shutterArea=0.19295, radiationArea=0.86*1.00, sunProtectionItem="pOther_Automatic_State_Sunprotection_Bathroom")
            ]),
            Wall(direction=Direction.WEST,    type=_inner_11_tiles_wall,       width=3.274, height=_second_floor_height, bound="FF_Bedroom"), # Dressingroom
            Wall(direction=Direction.NORTH,   type=_inner_17_tiles_wall,       width=3.769, height=_second_floor_height, area_offset=0.940 * 0.940 / -2, bound="FF_Corridor", transitions=[
                RoomDoor(type=_indoor_door, width=0.820, height=2.107)
            ])
        ]
    ),
    Room(
        name='FF_Attic',
        ventilation = Ventilation(supply=22, extract=20),
        volume=((3.244 * (5.619 - 1.532)) +  (3.291 * 2.839) + (3.294 * 2.917) + (3.239 * 4.244) + (3.272 * 2.971) + (0.225 * 1.651) + (3.274 * 2.845)) * _attic_floor_height / 2.0,
        walls=[
            Wall(direction=Direction.FLOOR,   type=_attic_floor,               width=3.244, height=5.619 - 1.532, skipped_area_offsets=[Direction.EAST], bound="FF_Corridor"),
            Wall(direction=Direction.FLOOR,   type=_attic_floor,               width=3.291, height=2.839, skipped_area_offsets=[Direction.EAST], bound="FF_Fitnessroom"),
            Wall(direction=Direction.FLOOR,   type=_attic_floor,               width=3.294, height=2.917 + _inner_11_wall.getSizeInner(), skipped_area_offsets=[Direction.WEST], bound="FF_Makeuproom"),
            Wall(direction=Direction.FLOOR,   type=_attic_floor,               width=3.239, height=4.244 + _inner_11_wall.getSizeInner(), skipped_area_offsets=[Direction.SOUTH], bound="FF_Bedroom"),
            Wall(direction=Direction.FLOOR,   type=_attic_floor,               width=3.272, height=2.971 + _inner_11_tiles_wall.getSizeInner(), skipped_area_offsets=[Direction.NORTH], bound="FF_Bedroom"),
            Wall(direction=Direction.FLOOR,   type=_attic_floor,               width=0.225, height=1.651 + _inner_11_tiles_wall.getSizeInner(), skipped_area_offsets=[Direction.SOUTH, Direction.NORTH], bound="FF_Bedroom"),
            Wall(direction=Direction.FLOOR,   type=_attic_floor,               width=3.274, height=2.845, skipped_area_offsets=[Direction.EAST], bound="FF_Bathroom"),
            Wall(direction=Direction.CEILING, type=_first_sloping_ceiling,     width=10.27, height=3.369),
            Wall(direction=Direction.CEILING, type=_first_sloping_ceiling,     width=10.27, height=3.369, transitions=[
                Window(type=_first_sloping_window, width=0.7676, height=1.000)
            ]),
            Wall(direction=Direction.CEILING, type=_first_sloping_ceiling,     width=2.00, height=3.369),
            Wall(direction=Direction.CEILING, type=_first_sloping_ceiling,     width=2.00, height=3.369),
            #Wall(direction=Direction.FLOOR, area=59.871875, type=_attic_floor, bound="FF_Bedroom" ),
            Wall(direction=Direction.WEST,    type=_outer_36_wall,             width=3.020, height=_attic_floor_height, area_offset=3.020 * _attic_floor_height / -2),
            Wall(direction=Direction.NORTH,   type=_outer_36_wall,             width=5.270, height=_attic_floor_height, area_offset=5.270 * _attic_floor_height / -2),
            Wall(direction=Direction.SOUTH,   type=_outer_36_wall,             width=5.270, height=_attic_floor_height, area_offset=5.270 * _attic_floor_height / -2, transitions=[
                Window(type=_outer_window, width=0.7676, height=1.000, contactItem='pFF_Attic_Openingcontact_Window_State', shutterItem='pFF_Attic_Shutter_Control', shutterArea=0.19295, radiationArea=0.72*1.00, sunProtectionItem="pOther_Automatic_State_Sunprotection_Attic")
            ])
        ]
    )
])
