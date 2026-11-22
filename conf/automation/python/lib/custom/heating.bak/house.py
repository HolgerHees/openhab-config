from enum import Enum

class Slot(): # Enum does not work. Needs to be a string
    CURRENT    = "0"
    IN_4_HOURS = "4"
    IN_8_HOURS = "8"

class Direction(Enum):
    FLOOR = 1
    CEILING = 2
    WEST = 3
    NORTH = 4
    EAST = 5
    SOUTH = 6

class Ventilation():
    def __init__(self, supply=None, extract=None, bound=None):
        self.supply = supply
        self.extract = extract
        self.bound = bound

    def getSupplyVolume(self):
        return self.supply

    def getExtractVolume(self):
        return self.extract

    def getBound(self):
        return self.bound

class ThermalBridgeType():
    def __init__(self, uValue, uOffset):
        self.uValue = uValue
        self.uOffset = uOffset
        
    def getUValue(self):
        return self.uValue
        
    def getUOffset(self):
        return self.uOffset

class ThermalStorageType(ThermalBridgeType):
    def __init__(self, uValue, uOffset, capacityInKiloJoulePerSquareMeter, effectiveCapacityInKiloJoulePerSquareMeter = None, uValueInner=None, uValueOuter=None):
        super().__init__(uValue, uOffset)
        self.uValueInner = uValueInner
        self.uValueOuter = uValueOuter
        self.capacityInKiloJoulePerSquareMeter = capacityInKiloJoulePerSquareMeter
        self.effectiveCapacityInKiloJoulePerSquareMeter = effectiveCapacityInKiloJoulePerSquareMeter if effectiveCapacityInKiloJoulePerSquareMeter is not None else capacityInKiloJoulePerSquareMeter
       
    def getUValueInner(self):
        return self.uValueInner

    def getUValueOuter(self):
        return self.uValueOuter

    def getCapacityInWattPerSquareMeter(self):
        return self.capacityInKiloJoulePerSquareMeter / 3.6

    def getEffectiveCapacityInWattPerSquareMeter(self):
        return self.effectiveCapacityInKiloJoulePerSquareMeter / 3.6

class Wall():
    def __init__(self, direction, area, type, bound= None):
        self.direction = direction
        self.area = area
        self.type = type
        self.bound = bound
    
    def getDirection(self):
        return self.direction

    def getArea(self):
        return self.area

    def getType(self):
        return self.type

    def getBound(self):
        return self.bound

    def getCapacityInWattHours(self):
        return (self.type.capacityInKiloJoulePerSquareMeter / 3.6) * self.area

    def isWindow(self):
        return False

class Door(Wall):
    def __init__(self, direction, area, type, bound= None, contactItem=None):
        super(Door,self).__init__(direction, area, type, bound)
        self.contactItem = contactItem
        
    def getContactItem(self):
        return self.contactItem

class Window(Door):
    def __init__(self, direction, area, type, bound= None, contactItem=None, shutterItem=None, shutterArea=None, radiationArea=None, sunProtectionItem=None):
        super().__init__(direction, area, type, bound, contactItem)
        self.shutterItem = shutterItem
        self.shutterArea = shutterArea
        self.radiationArea = radiationArea
        self.sunProtectionItem = sunProtectionItem
        
    def getShutterItem(self):
        return self.shutterItem
      
    def getShutterArea(self):
        return self.shutterArea

    def getRadiationArea(self):
        return self.radiationArea

    def getSunProtectionItem(self):
        return self.sunProtectionItem

    def isWindow(self):
        return True

class Room():
    def __init__(self, name, ventilation=None, additionalRadiator=False, heatingVolume=None, volume=None, walls=[], transitions=[]):
        self.name = name
        self.ventilation = ventilation
        self.additionalRadiator = additionalRadiator
        self.heatingVolume = heatingVolume
        self.volume = volume
        self.walls = walls
        self.transitions = transitions
  
    def getName(self):
        return self.name

    def getVentilation(self):
        return self.ventilation

    def hasAdditionalRadiator(self):
        return self.additionalRadiator

    def getHeatingVolume(self):
        return self.heatingVolume

    def getVolume(self):
        return self.volume

    def getWalls(self):
        return self.walls

    def getTransitions(self):
        return self.transitions
