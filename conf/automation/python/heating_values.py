from openhab import rule, Registry
from openhab.triggers import GenericCronTrigger, ItemStateChangeTrigger, SystemStartlevelTrigger
from openhab.actions import Transformation

from datetime import datetime, timedelta

from shared.toolbox import ToolboxHelper
from custom.energy import EnergyHelper
from custom.format import FormatHelper

import scope


@rule(
    triggers = [
        GenericCronTrigger("0 */5 * * * ?"),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_S_Fehlerfrei")
    ]
)
class ErrorMessage:
    def execute(self, module, input):
        if Registry.getItemState("pGF_Utilityroom_Heatpump_S_Fehlerfrei").intValue() == 0:
            Registry.getItem("eOther_Error_Heating_Message").postUpdateIfDifferent(Transformation.transform("MAP", "heatpump_fehlerliste.map", Registry.getItemState("pGF_Utilityroom_Heatpump_S_Fehler").toString() ))
            return

        Registry.getItem("eOther_Error_Heating_Message").postUpdateIfDifferent("")

@rule(
    triggers = [
        SystemStartlevelTrigger(80),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_Mode"),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_S_Betriebstatusanzeige")
    ]
)
class SummaryMessage:
    def execute(self, module, input):
        mode = Registry.getItemState("pGF_Utilityroom_Heatpump_Mode")
        status = Registry.getItemState("pGF_Utilityroom_Heatpump_S_Betriebstatusanzeige")

        msg = "{} - {}".format(Transformation.transform("MAP", "heatpump_mode.map", mode.toString()), Transformation.transform("MAP", "heatpump_betriebstatusanzeige.map", status.toString()))

        Registry.getItem("pGF_Utilityroom_Heatpump_Summary_Message").postUpdateIfDifferent(msg)

@rule(
    triggers = [
        SystemStartlevelTrigger(80),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_WP_Leistungsanforderung"),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_WP_Sole_Eintritt"),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_WP_Sole_Austritt")
    ]
)
class HeatpumpSummaryMessage:
    def execute(self, module, input):
        power = Registry.getItemState("pGF_Utilityroom_Heatpump_WP_Leistungsanforderung").intValue()
        in_temperature = Registry.getItemState("pGF_Utilityroom_Heatpump_WP_Sole_Eintritt").doubleValue()
        out_temperature = Registry.getItemState("pGF_Utilityroom_Heatpump_WP_Sole_Austritt").doubleValue()

        msg = "{} %, → {} °C, ← {} °C".format(power, in_temperature, out_temperature) if power > 0 else "OFF"

        Registry.getItem("pGF_Utilityroom_Heatpump_WP_Summary_Message").postUpdateIfDifferent(msg)

@rule(
    triggers = [
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_S_Betriebstatusanzeige"),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_WP_Leistungsanforderung"),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_HK2_Vorlaufsolltemperatur")
    ]
)
class HeatpumpState:
    def execute(self, module, input):
        wp_status = Registry.getItemState("pGF_Utilityroom_Heatpump_S_Betriebstatusanzeige").intValue()
        wp_power = Registry.getItemState("pGF_Utilityroom_Heatpump_WP_Leistungsanforderung").doubleValue()

        ww_status = hw_status = hk2_status = scope.OFF
        if wp_power > 0:
            if wp_status == 20:
                ww_status = scope.ON
            elif wp_status in [19,35,43]:
                hw_status = scope.ON

        # 4 Handbetrieb
        # 5 Schornsteinfeger
        # 15 Taktsperre
        # 18 Frostschutz
        # 19 Heizen
        # 35 Absenk
        # 43 Ölrückführung
        if wp_status in [4,5,15,18,19,35,43] and Registry.getItemState("pGF_Utilityroom_Heatpump_HK2_Vorlaufsolltemperatur").doubleValue() > 20.0:
            #temperature_pipe_out = Registry.getItemState("pGF_Utilityroom_Heatpump_HK2_Temperature_Pipe_Out").doubleValue()
            #temperature_pipe_in = Registry.getItemState("pGF_Utilityroom_Heatpump_HK2_Temperature_Pipe_In").doubleValue()
            #if temperature_pipe_out - temperature_pipe_in > 1.0:
            hk2_status = scope.ON

        Registry.getItem("pGF_Utilityroom_Heatpump_HK2_State").postUpdateIfDifferent(hk2_status)
        Registry.getItem("pGF_Utilityroom_Heatpump_HW_State").postUpdateIfDifferent(hw_status)
        Registry.getItem("pGF_Utilityroom_Heatpump_WW_State").postUpdateIfDifferent(ww_status)

@rule(
    triggers = [
        SystemStartlevelTrigger(80),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_WP_Vorlauftemperatur"),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_WP_Ruecklauftemperatur"),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_WW_State"),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_HW_State")
    ]
)
class HeatpumpEnergyState:
    def execute(self, module, input):
        hw_active = Registry.getItemState("pGF_Utilityroom_Heatpump_HW_State") == scope.ON
        ww_active = Registry.getItemState("pGF_Utilityroom_Heatpump_WW_State") == scope.ON

        in_temperature = Registry.getItemState("pGF_Utilityroom_Heatpump_WP_Vorlauftemperatur").doubleValue()
        out_temperature = Registry.getItemState("pGF_Utilityroom_Heatpump_WP_Ruecklauftemperatur").doubleValue()

        volumenstrom = 0

        # 0.7 => 42%
        # 0.8 => 43 - 45%

        # 0.9 => 46 - 48%
        # 1.0 => 49 - 50%
        # 1.1 => 51 - 53% ???
        # 1.2 => 54 - 56% ???
        # 1.3 => 57 - 59% ???
        # 1.4 => 60 - 63% ???
        ### 1.5 => 65% ???
        # 1.4 => 65%
        # 1.4 => 66%
        # 1.5 => 67%
        # 1.5 => 68%
        # 1.5 => 69%
        # 1.6 => 70%
        # 1.7 => 75% ???
        # 1.8 m³ => 80% TODO => eventuell 2.0

        if ww_active:
            volumenstrom = 1.5
            msg = "ON, → {} °C, ← {} °C".format(in_temperature, out_temperature)
            Registry.getItem("pGF_Utilityroom_Heatpump_WW_State_Info").postUpdateIfDifferent(msg)
        else:
            Registry.getItem("pGF_Utilityroom_Heatpump_WW_State_Info").postUpdateIfDifferent("OFF")

        if hw_active:
            wp_status = Registry.getItemState("pGF_Utilityroom_Heatpump_S_Betriebstatusanzeige").intValue()
            volumenstrom = 2.4 if wp_status == 43 else 0.8 # heizkreis gemessen max 0.723
            msg = "ON, → {} °C, ← {} °C".format(in_temperature, out_temperature)
            Registry.getItem("pGF_Utilityroom_Heatpump_HW_State_Info").postUpdateIfDifferent(msg)
        else:
            Registry.getItem("pGF_Utilityroom_Heatpump_HW_State_Info").postUpdateIfDifferent("OFF")

        energy_in_kw = volumenstrom * max(in_temperature - out_temperature, 0) * 1.162

        Registry.getItem("pGF_Utilityroom_Heatpump_HW_Energy").postUpdateIfDifferent(energy_in_kw if hw_active else 0)
        Registry.getItem("pGF_Utilityroom_Heatpump_WW_Energy").postUpdateIfDifferent(energy_in_kw if ww_active else 0)

#now = datetime.now().astimezone()
#energy_since_today_morning = Registry.getItem("pGF_Utilityroom_Heatpump_WW_Energy").getPersistence("jdbc").riemannSumBetween(now.replace(hour=0, minute=0, second=0, microsecond=0), now).doubleValue()
#energy_since_today_morning = energy_since_today_morning / 60 / 60 # KWs => KWh
#print(energy_since_today_morning)

#Registry.getItem("pGF_Utilityroom_Heatpump_HW_Energy").postUpdateIfDifferent(0)
#Registry.getItem("pGF_Utilityroom_Heatpump_WW_Energy").postUpdateIfDifferent(0)

@rule(
    triggers = [
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_HK2_State"),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_HK2_Volumenstrom"),
    ]
)
class HeatpumpInfo:
    def execute(self, module, input):
        hk2_state = Registry.getItemState("pGF_Utilityroom_Heatpump_HK2_State") == scope.ON
        hk2_volume = Registry.getItemState("pGF_Utilityroom_Heatpump_HK2_Volumenstrom").doubleValue()

        if hk2_state and hk2_volume > 0:
            info = "Pumpe an und HK {} l/min".format(FormatHelper.format(hk2_volume, 1))
        elif hk2_state:
            info = "Pumpe an und HK aus"
        elif hk2_volume > 0:
            info = "Pumpe aus und HK an"
        else:
            info = "Pumpe aus und HK aus"
        Registry.getItem("pGF_Utilityroom_Heatpump_HK2_Info").postUpdateIfDifferent(info)

@rule(
    triggers = [
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_HK2_Temperature_Pipe_Out"),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_HK2_Vorlauftemperatur"),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_HK2_Vorlaufsolltemperatur")
    ]
)
class HeatpumpVorlaufInfo:
    def execute(self, module, input):
        vorlauf_sensor = Registry.getItemState("pGF_Utilityroom_Heatpump_HK2_Temperature_Pipe_Out").doubleValue()
        vorlauf_ist_wp = Registry.getItemState("pGF_Utilityroom_Heatpump_HK2_Vorlauftemperatur").doubleValue()
        vorlauf_soll_wp = Registry.getItemState("pGF_Utilityroom_Heatpump_HK2_Vorlaufsolltemperatur").doubleValue()

        Registry.getItem("pGF_Utilityroom_Heatpump_HK2_Vorlauf_Info").postUpdateIfDifferent("{}/{} ({}) °C".format(FormatHelper.format(vorlauf_sensor, 1), FormatHelper.format(vorlauf_ist_wp, 1), FormatHelper.format(vorlauf_soll_wp, 1)))

#now = datetime.now().astimezone()
#slot_start = now.replace(year=2026, month=5, day=1, hour=0, minute=0, second=0, microsecond=0)

#while slot_start < now:
#    slot_end = slot_start + timedelta(days=1)

#    energy_in_watt_seconds_slot = Registry.getItem("pGF_Utilityroom_Heatpump_Solar_Power").getPersistence("jdbc").riemannSumBetween(slot_start, slot_end)
#    if energy_in_watt_seconds_slot is None:
#        print("SKIP {}".format(slot_start))
#    else:
#        energy_in_watt_hours_slot = round(energy_in_watt_seconds_slot.doubleValue() / 60 / 60 / 1000, 3) # W/s => kW/h
#        energy_in_watt_hours_total = ToolboxHelper.getPersistedState("pGF_Utilityroom_Heatpump_Solar_Energy_Total", slot_start ).doubleValue()

#        print("PROCESS {} {} {} {}".format(slot_start, slot_end, energy_in_watt_hours_total, energy_in_watt_hours_slot))

#        Registry.getItem("pGF_Utilityroom_Heatpump_Solar_Energy_Total").getPersistence("jdbc").persist(slot_end, round(energy_in_watt_hours_total + energy_in_watt_hours_slot, 3))

#    slot_start = slot_start + timedelta(days=1)

#Registry.getItem("pGF_Utilityroom_Heatpump_Solar_Energy_Total").postUpdate(17890.359)

@rule(
    triggers = [
        #SystemStartlevelTrigger(80),
        GenericCronTrigger("0 */5 * * * ?")
    ]
)
class HeatpumpSolarEnergy:
    def execute(self, module, input):
        now = datetime.now().astimezone()
        today_morning = now.replace(hour=0, minute=0, second=0, microsecond=0)

        energy_in_watt_second_since_today_morning = Registry.getItem("pGF_Utilityroom_Heatpump_Solar_Power").getPersistence("jdbc").riemannSumBetween(today_morning, now).doubleValue()

        energy_in_watt_hours_since_today_morning = round(energy_in_watt_second_since_today_morning / 60 / 60 / 1000, 3) # W/s => kW/h
        energy_in_watt_hours_total_today_morning = ToolboxHelper.getPersistedState("pGF_Utilityroom_Heatpump_Solar_Energy_Total", today_morning ).doubleValue()

        EnergyHelper.calculateStats(
          logger                = self.logger,
          meter_value           = energy_in_watt_hours_total_today_morning + energy_in_watt_hours_since_today_morning,
          meter_offset          = 0,
          total_item            = "pGF_Utilityroom_Heatpump_Solar_Energy_Total",
          daily_item            = "pGF_Utilityroom_Heatpump_Solar_Energy_Daily",
          annual_current_item   = "pGF_Utilityroom_Heatpump_Solar_Energy_Annual",
          annual_forecast_item  = "pGF_Utilityroom_Heatpump_Solar_Energy_Annual_Forecast",
          annual_last_year_item = "pGF_Utilityroom_Heatpump_Solar_Energy_Annual_Last",
          annual_message_item   = "pGF_Utilityroom_Heatpump_Solar_Energy_Annual_Msg"
        )

@rule(
    triggers = [
        #SystemStartlevelTrigger(80),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_Solar_Pump_State"),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_Solar_Temperature_Vorlauf"),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_Solar_Temperature_Ruecklauf")
    ]
)
class HeatpumpSolarPower:
    def execute(self, module, input):
        #messured_power = Registry.getItemState("pGF_Utilityroom_Heatpump_Solar_Power_Current").doubleValue()
        pump_level = Registry.getItemState("pGF_Utilityroom_Heatpump_Solar_Pump_State").intValue()

        vorlauf = Registry.getItemState("pGF_Utilityroom_Heatpump_Solar_Temperature_Vorlauf").doubleValue()
        ruecklauf = Registry.getItemState("pGF_Utilityroom_Heatpump_Solar_Temperature_Ruecklauf").doubleValue()
        temp_diff = vorlauf - ruecklauf
        if temp_diff < 0:
            temp_diff = 0

        if pump_level == 0:
          current_flow = 0
          #self.logger.info("SOLAR THERMIE DEBUG: INACTIVE")
        else:
          # P0(51,90) P1(53,100) P2(56,115) P4(57,120) P5(60,150) P6(67,180) P7(70,198) P8(74,220) P9(76,240) P10(100,310)
          # Tendlinie = 4.6x-149
          # https://www.desmos.com/calculator?lang=de
          # ask ai to create a function which includes two point P1(100,310) P2(60,180) P3(50,80)
          # 100% => 310l/h
          # 60%  => 180l/h
          # 50%  => 80l/h
          # result is 0.03x^2+0.1x

          """messpunkte = [
              {"percent": 0,  "flow": 0},
              {"percent": 10,  "flow": 0},
              {"percent": 20,  "flow": 0},
              {"percent": 30,  "flow": 0},
              {"percent": 40,  "flow": 0},
              {"percent": 51,  "flow": 90},
              {"percent": 53,  "flow": 100},
              {"percent": 56,  "flow": 115},
              {"percent": 57,  "flow": 120},
              {"percent": 60,  "flow": 150},
              {"percent": 67,  "flow": 180},
              {"percent": 70,  "flow": 198},
              {"percent": 74,  "flow": 220},
              {"percent": 76,  "flow": 240},
              {"percent": 100, "flow": 310}
          ]


          for data in messpunkte:
            ref = 4.6 * data["percent"] - 149
            print(data["percent"], ref / 60, ref, data["flow"])"""

          current_flow = min(max(4.6 * pump_level - 149, 0), 310)
          #current_flow = 0.03 * pump_level ** 2 + 0.1 * pump_level #0.03x^{2}+0.1x
          current_flow = current_flow / 60 # l/h => l/min
          #print(current_flow, pump_level)
          #max_flow = 310 / 60 # l/min
          #current_flow = ( pump_level * max_flow / 100.0 )




        #self.logger.info(str(current_flow))
        Registry.getItem("pGF_Utilityroom_Heatpump_Solar_Flow").postUpdate(current_flow)

        calculated_power = round(((current_flow * 3.7 * temp_diff) / 60) * 1000)

        Registry.getItem("pGF_Utilityroom_Heatpump_Solar_Power").postUpdate(calculated_power)

        #self.logger.info("SOLAR THERMIE DEBUG: MESSURED POWER: {}, CALC POWER: {}, Flow: {}, Vorlauf: {}, Rücklauf: {}, Diff: {}, Pump Level: {}".format(messured_power, calculated_power, current_flow, vorlauf, ruecklauf, temp_diff, pump_level))

#Registry.getItem("pGF_Utilityroom_Heatpump_Solar_Flow").postUpdate(2.1)

@rule(
    triggers = [
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_Solar_Energy_Current"),
        ItemStateChangeTrigger("pGF_Utilityroom_Heatpump_Solar_Energy_Daily")
    ]
)
class HeatpumpSolarMessage:
    def execute(self, module, input):
        current = Registry.getItemState("pGF_Utilityroom_Heatpump_Solar_Energy_Current").doubleValue()
        daily = Registry.getItemState("pGF_Utilityroom_Heatpump_Solar_Energy_Daily").doubleValue()

        Registry.getItem("pGF_Utilityroom_Heatpump_Solar_Energy_Message").postUpdateIfDifferent("{:.0f} W • {} KWh".format(round(current * 1000, 0), FormatHelper.format(daily, 1)))
