from openhab import rule, Registry, logger
from openhab.triggers import GenericCronTrigger, ItemStateChangeTrigger, SystemStartlevelTrigger, ThingStatusChangeTrigger

from shared.toolbox import ToolboxHelper
from shared.notification import NotificationHelper

from custom.energy import EnergyHelper
from custom.format import FormatHelper

from datetime import datetime

from configuration import customConfigs

import scope


start_electricity_meter_consumption_offset = 52934.152 #52934.145 # 52934.018 #52933.991 #52933.980 #52933.973 #52933.935 #52933.913 #52933.875 #52933.840 #52933.821 #52933.754 #25559.396
start_electricity_meter_production_offset = 16261.726 # 16261.692 #16261.303 #16261.281 #16261.268 #16261.245 #16261.244 #16260.991

@rule(
    triggers = [
#        SystemStartlevelTrigger(80),
        ThingStatusChangeTrigger("http:url:fenecon-slow")
    ]
)
class ErrorMessage:
    def execute(self, module, input):
        thing = Registry.getThing("http:url:fenecon-slow")

        msg = "Thing: {}".format(thing.getStatusInfo().toString()) if thing.getStatus().toString() != "ONLINE" else ""
        Registry.getItem("pOther_Error_Solar_Inverter_Message").postUpdateIfDifferent(msg)

@rule(
    triggers = [
        SystemStartlevelTrigger(80),
        ItemStateChangeTrigger("pGF_Garage_Solar_Inverter_State"),
        ItemStateChangeTrigger("pGF_Garage_Solar_Inverter_GridEnabled")
    ]
)
class StateMessage:
    def execute(self, module, input):
        active = []
        if Registry.getItemState("pGF_Garage_Solar_Inverter_State").toString() not in ["0","1","2"]:
            active.append("Error")

        if Registry.getItemState("pGF_Garage_Solar_Inverter_GridEnabled").intValue() == 2:
            active.append("Stromausfall")

        if len(active) == 0:
            active.append("Alles ok")

        msg = ", ".join(active)
        Registry.getItem("pGF_Garage_Solar_State_Message").postUpdate(msg)

#start_of_the_day = datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
#zaehler_stand_current = Registry.getItemState("pGF_Utilityroom_Electricity_Inverter_Meter_Total_Consumption").doubleValue()

#for item in ["pGF_Utilityroom_Electricity_Inverter_Meter_Total_Consumption","pGF_Utilityroom_Electricity_Inverter_Meter_Total_Production"]:
#    zaehler_stand_old = ToolboxHelper.getPersistedState(item, datetime.now()).doubleValue()
#    #Registry.getItem(item).postUpdateIfDifferent(zaehler_stand_old)
#    print(item, zaehler_stand_old, Registry.getItemState(item))

#logger.info("CONSUMPTION: {} => {}, SUM: {}".format(zaehler_stand_old, zaehler_stand_current, zaehler_stand_current - zaehler_stand_old))

@rule(
    triggers = [
      GenericCronTrigger("1 0 0 * * ?"),
      ItemStateChangeTrigger("pGF_Garage_Solar_Inverter_ConsumptionTotalEnergy")
    ]
)
class DailyConsumptionTotalCalculation:
    def execute(self, module, input):
        EnergyHelper.calculateStats(
          logger                = self.logger,
          meter_value           = Registry.getItemState("pGF_Garage_Solar_Inverter_ConsumptionTotalEnergy").doubleValue(),
          meter_offset          = start_electricity_meter_consumption_offset,
          total_item            = "pGF_Utilityroom_Electricity_Inverter_Meter_Total_Consumption",
          daily_item            = "pGF_Utilityroom_Electricity_Inverter_Meter_Daily_Consumption",
          annual_current_item   = "pGF_Utilityroom_Electricity_Inverter_Meter_Annual_Consumption",
          annual_forecast_item  = "pGF_Utilityroom_Electricity_Inverter_Meter_Annual_Consumption_Forecast",
          annual_last_year_item = "pGF_Utilityroom_Electricity_Inverter_Meter_Annual_Consumption_Last",
          annual_message_item   = "pGF_Utilityroom_Electricity_Inverter_Meter_Annual_Consumption_Msg"
        )

@rule(
    triggers = [
      GenericCronTrigger("1 0 0 * * ?"),
      ItemStateChangeTrigger("pGF_Garage_Solar_Inverter_ProductionTotalEnergy")
    ]
)
class DailyProductionTotalCalculation:
    def execute(self, module, input):
        EnergyHelper.calculateStats(
          logger                = self.logger,
          meter_value           = Registry.getItemState("pGF_Garage_Solar_Inverter_ProductionTotalEnergy").doubleValue(),
          meter_offset          = start_electricity_meter_production_offset,
          total_item            = "pGF_Utilityroom_Electricity_Inverter_Meter_Total_Production",
          daily_item            = "pGF_Utilityroom_Electricity_Inverter_Meter_Daily_Production",
          annual_current_item   = "pGF_Utilityroom_Electricity_Inverter_Meter_Annual_Production",
          annual_forecast_item  = "pGF_Utilityroom_Electricity_Inverter_Meter_Annual_Production_Forecast",
          annual_last_year_item = "pGF_Utilityroom_Electricity_Inverter_Meter_Annual_Production_Last",
          annual_message_item   = "pGF_Utilityroom_Electricity_Inverter_Meter_Annual_Production_Msg"
        )

@rule(
    triggers = [
      ItemStateChangeTrigger("pGF_Utilityroom_Electricity_Meter_Daily_Demand"),
      ItemStateChangeTrigger("pGF_Utilityroom_Electricity_Inverter_Meter_Daily_Consumption")
    ]
)
class AutarkyCalculation:
    def execute(self, module, input):
        daily_demand = Registry.getItemState("pGF_Utilityroom_Electricity_Meter_Daily_Demand").floatValue()
        daily_consumption = Registry.getItemState("pGF_Utilityroom_Electricity_Inverter_Meter_Daily_Consumption").floatValue()
        autarky = round((100 - ((daily_demand * 100) / daily_consumption)) if daily_consumption > 0 else 100, 0)
        Registry.getItem("pGF_Garage_Solar_State_Autarky").postUpdate(autarky)

@rule
class DailyProductionChargerCalculation:
    def __init__(self):
        self.mapping = {
            'pGF_Garage_Solar_Inverter_ChargerEastActualPower': [ 'pGF_Utilityroom_Electricity_Inverter_Meter_Total_East_Production', 'pGF_Utilityroom_Electricity_Inverter_Meter_Daily_East_Production' ],
            'pGF_Garage_Solar_Inverter_ChargerSouthActualPower': [ 'pGF_Utilityroom_Electricity_Inverter_Meter_Total_South_Production', 'pGF_Utilityroom_Electricity_Inverter_Meter_Daily_South_Production' ],
            'pGF_Garage_Solar_Inverter_ChargerWestActualPower': [ 'pGF_Utilityroom_Electricity_Inverter_Meter_Total_West_Production', 'pGF_Utilityroom_Electricity_Inverter_Meter_Daily_West_Production' ]
        }
        self.total_value = {}
        for key, value in self.mapping.items():
            #Registry.getItem(value).postUpdate();
            self.total_value[key] = [Registry.getItemState(value[0]).doubleValue(), Registry.getItem(key).getLastStateChange()]

    def buildTriggers(self):
        triggers = []
        for key in self.mapping.keys():
            triggers.append(ItemStateChangeTrigger(key))
        return triggers

    def execute(self, module, input):
        source = input['event'].getItemName()
        total_target, daily_target = self.mapping[source]
        time = Registry.getItem(source).getLastStateChange()
        value = input['event'].getOldItemState().intValue() / 1000.0

        ref_value, ref_time = self.total_value[source]

        duration = (time - ref_time).total_seconds()
        zaehler_stand_current = round(ref_value + (value * (duration / 60 / 60)), 3)

        self.total_value[source] = [zaehler_stand_current, time]

        #print(zaehler_stand_current)

        Registry.getItem(total_target).postUpdateIfDifferent(zaehler_stand_current)

        start_of_the_day = datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
        zaehler_stand_old = ToolboxHelper.getPersistedState(total_target, start_of_the_day).doubleValue()
        current_production = zaehler_stand_current - zaehler_stand_old
        Registry.getItem(daily_target).postUpdateIfDifferent(current_production);

@rule(
    runtime_measurement = False,
    triggers = [
      ItemStateChangeTrigger("pGF_Garage_Solar_Inverter_ConsumptionActivePower"),
      ItemStateChangeTrigger("pGF_Garage_Solar_Inverter_ProductionActivePower"),
      ItemStateChangeTrigger("pGF_Garage_Solar_Storage_ChargerPower"),
      ItemStateChangeTrigger("pGF_Garage_Solar_Storage_DischargerPower")
    ]
)
class RatioCalculation:
    def execute(self, module, input):
        current_demand = Registry.getItemState("pGF_Garage_Solar_Inverter_ConsumptionActivePower").intValue()
        current_production = Registry.getItemState("pGF_Garage_Solar_Inverter_ProductionActivePower").intValue()
        current_charge = Registry.getItemState("pGF_Garage_Solar_Storage_ChargerPower").intValue()
        current_discharge = Registry.getItemState("pGF_Garage_Solar_Storage_DischargerPower").intValue()

        production = current_production + current_discharge
        consumption = current_demand + current_charge

        if consumption  != 0:
            ratio = production * 100 / consumption
            if ratio > 100:
                ratio = 100
            Registry.getItem("pGF_Garage_Solar_State_Ratio").postUpdate(ratio)

@rule(
    runtime_measurement = False,
    triggers = [
      ItemStateChangeTrigger("pGF_Garage_Solar_Inverter_GridActivePower")
    ]
)
class GridCalculation:
    def execute(self, module, input):
        power = Registry.getItemState("pGF_Garage_Solar_Inverter_GridActivePower").intValue()
        if power < 0:
            Registry.getItem("pGF_Garage_Solar_Inverter_BuyFromGridPower").postUpdate(0)
            Registry.getItem("pGF_Garage_Solar_Inverter_SellToGridPower").postUpdate(power * -1)
        else:
            Registry.getItem("pGF_Garage_Solar_Inverter_BuyFromGridPower").postUpdate(power)
            Registry.getItem("pGF_Garage_Solar_Inverter_SellToGridPower").postUpdate(0)

@rule(
    runtime_measurement = False,
    triggers = [
      ItemStateChangeTrigger("pGF_Garage_Solar_Storage_ActivePower"),
      ItemStateChangeTrigger("pGF_Garage_Solar_Storage_EssSoc")
    ]
)
class StorageCalculation:
    def execute(self, module, input):
        percent = Registry.getItemState("pGF_Garage_Solar_Storage_EssSoc").intValue()
        if percent > 100:
            return

        power = Registry.getItemState("pGF_Garage_Solar_Storage_ActivePower").intValue()

        if input["event"].getItemName() == "pGF_Garage_Solar_Storage_ActivePower":
            if power < 0:
                Registry.getItem("pGF_Garage_Solar_Storage_DischargerPower").postUpdate(0)
                Registry.getItem("pGF_Garage_Solar_Storage_ChargerPower").postUpdate(power * -1)
            else:
                Registry.getItem("pGF_Garage_Solar_Storage_DischargerPower").postUpdate(power)
                Registry.getItem("pGF_Garage_Solar_Storage_ChargerPower").postUpdate(0)

        if input["event"].getItemName() == "pGF_Garage_Solar_Storage_EssSoc":
            capacity = Registry.getItemState("pGF_Garage_Solar_Storage_Capacity").doubleValue()
            energy_soc = percent * capacity / 100.0
            Registry.getItem("pGF_Garage_Solar_Storage_EnergySoc").postUpdate(round(percent * capacity / 100.0, 1))
        else:
            energy_soc = Registry.getItemState("pGF_Garage_Solar_Storage_EnergySoc").floatValue()

        Registry.getItem("pGF_Garage_Solar_State_Battery_Msg").postUpdate(u"{} W ({} % • {} kWh)".format(power, percent, FormatHelper.format(energy_soc, 1)))


@rule(
    runtime_measurement = False
)
class InfoMsg:
    def __init__(self):
        self.mapping = {
            "FromGrid": [ 'pGF_Garage_Solar_Inverter_BuyFromGridPower', 'pGF_Utilityroom_Electricity_Meter_Daily_Demand', 'pGF_Garage_Solar_State_Demand_Msg'],
            "ToGrid": [ 'pGF_Garage_Solar_Inverter_SellToGridPower', 'pGF_Utilityroom_Electricity_Meter_Daily_Supply', 'pGF_Garage_Solar_State_Supply_Msg'],
            "production": [ 'pGF_Garage_Solar_Inverter_ProductionActivePower', 'pGF_Utilityroom_Electricity_Inverter_Meter_Daily_Production', 'pGF_Garage_Solar_State_Production_Msg'],
            "consumption": [ 'pGF_Garage_Solar_Inverter_ConsumptionActivePower', 'pGF_Utilityroom_Electricity_Inverter_Meter_Daily_Consumption', 'pGF_Garage_Solar_State_Consumption_Msg'],
        }

        self.lookupMap = {}
        for key, mapping in self.mapping.items():
            self.lookupMap[mapping[0]] = key
            self.lookupMap[mapping[1]] = key

    def buildTriggers(self):
        triggers = []
        for mapping in self.mapping.values():
            triggers.append(ItemStateChangeTrigger(mapping[0]))
            triggers.append(ItemStateChangeTrigger(mapping[1]))
        return triggers

    def execute(self, module, input):
        mappingType = self.lookupMap[input['event'].getItemName()]
        mapping = self.mapping[mappingType]

        #print(mapping)

        current = Registry.getItemState(mapping[0]).intValue()
        daily = Registry.getItemState(mapping[1]).floatValue()

        Registry.getItem(mapping[2]).postUpdate(u"{} W ({} kWh)".format(current, FormatHelper.format(daily, 1)))
