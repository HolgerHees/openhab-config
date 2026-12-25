import json
import urllib.parse
import threading
import subprocess
import math
import traceback

from datetime import datetime, timedelta

from org.openhab.core.types import TimeSeries

from openhab import rule, Registry, logger
from openhab.actions import HTTP
from openhab.triggers import GenericCronTrigger

from custom.suncalculation import SunRadiation

from configuration import customConfigs

from scope import actions

astroAction = actions.get("astro","astro:sun:local")

solar_map = {
    SunRadiation.DIRECTION_EAST: { "power": 8.90, "azimut": 90.0, "elevation": 45.0, "coefficient": 0.29 },
    SunRadiation.DIRECTION_SOUTH: { "power": 5.44, "azimut": 180.0, "elevation": 25.0, "coefficient": 0.38 }, # 12 x 0.41 & 4 x 0.29
    SunRadiation.DIRECTION_WEST: { "power": 4.45, "azimut": 270.0, "elevation": 45.0, "coefficient": 0.29 }
}

"""okta_reduction_map = {
    0:  0.0,
    1:  5.0,  # 10.0,
    2: 17.0,  # 20.0,
    3: 20.0,  # 30.0,
    4: 29.0,  # 40.0,
    5: 39.0,  # 50.0,
    6: 50.0,  # 60.0,
    7: 62.0,  # 70.0,
    8: 75.0,  # 80.0,
    9: 90.0   # 90.0,
}"""

@rule(
    triggers = [
      GenericCronTrigger("0 6 * * * ?") # weather data are fetched every hour at 5 past
#      GenericCronTrigger("*/15 * * * * ?")
    ]
)
class ExpectedSolar:
    TIMESPAN = 4

    def __init__(self):
        #self.check(logger)
        #self.fetch(logger)
        pass

    def check(self, logger):
        now = datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)

        rebuild = False
        if rebuild:
            start = now.replace(day=1, month=1)
            end = now + timedelta(days=2)
        else:
            #now = now - timedelta(days=1)
            start = now
            end = now + timedelta(days=self.TIMESPAN)

        self.calculateDumpedValues(rebuild, logger, start, end)

        #total = 0
        #dumped_states = Registry.getItem("pGF_Garage_Solar_State_Expected_Solar_East").getPersistence("jdbc").getAllStatesBetween(start, end)
        #for dumped_state in dumped_states:
        #    total += dumped_state.getState().doubleValue()
        #    print(dumped_state.getTimestamp(), dumped_state.getState().doubleValue())
        #print(total)

    def calculateExpectedValue(self, direction, start_time, end_time, direct_radiation, diffuse_radiation, temperature):
        panel = solar_map[direction]
        duration = (end_time - start_time).total_seconds()
        hours = duration / 3600
        mid_time = start_time + timedelta(seconds=int(duration / 2))

        # *** EFFICIENCE BASED ON TEMPERATURE ***
        efficienceFactor = 1 + ((25.0 - temperature) * panel["coefficient"]) / 100

        sun_azimut, sun_elevation, min_elevation, min_factor = SunRadiation.getSunData(mid_time.timestamp(), direction)
        tilt = math.radians(panel["elevation"])

        # *** DIRECT RADIATION ***
        active_direct_radiation = 0.0
        if sun_elevation > 0 and direct_radiation > 0:
            el = math.radians(sun_elevation)
            cos_incidence = math.sin(el) * math.cos(tilt) + math.cos(el) * math.sin(tilt) * math.cos(math.radians(sun_azimut - panel["azimut"]))
            if cos_incidence > 0: # sun is in front of the panel
                # horizontal direct radiation => direct normal radiation (limited at low sun elevation)
                dni = min(direct_radiation / max(math.sin(el), math.sin(math.radians(5))), 1000.0)
                horizon_factor = min_factor if sun_elevation <= min_elevation else 1.0
                active_direct_radiation = panel["power"] * (dni * cos_incidence) / 984 * hours * horizon_factor * efficienceFactor

        # *** DIFFUSE RADIATION (isotropic sky) ***
        active_diffuse_radiation = panel["power"] * (diffuse_radiation * (1 + math.cos(tilt)) / 2) / 984 * hours * efficienceFactor

        return active_direct_radiation + active_diffuse_radiation

    def calculateDumpedValues(self, persist, logger, start, end):
        total_expected = 0

        #max_radiation = astroAction.getTotalRadiation(start.replace(day=21, month=6, hour=13, minute=0, second=0)).doubleValue()

        #sunshine_states = Registry.getItem("pOutdoor_WeatherService_Sunshine_Duration").getPersistence("jdbc").getAllStatesBetween(start,end)
        #cloud_states = Registry.getItem("pOutdoor_WeatherService_Cloud_Cover").getPersistence("jdbc").getAllStatesBetween(start,end)

        end = end - timedelta(microseconds=1) # needed to exclude ending slot from the upcomming day

        direct_radiation_states = Registry.getItem("pOutdoor_WeatherService_Direct_Radiation").getPersistence("jdbc").getAllStatesBetween(start,end)
        diffuse_radiation_states = Registry.getItem("pOutdoor_WeatherService_Diffuse_Radiation").getPersistence("jdbc").getAllStatesBetween(start,end)
        temperature_states = Registry.getItem("pOutdoor_WeatherService_Temperature").getPersistence("jdbc").getAllStatesBetween(start,end)

        # Reihen über den Zeitstempel verknüpfen, nicht über die Position
        diffuse_by_time = {s.getTimestamp(): s.getState().intValue() for s in diffuse_radiation_states}
        temperature_by_time = {s.getTimestamp(): s.getState().doubleValue() for s in temperature_states}

        states = {"east": TimeSeries(TimeSeries.Policy.ADD), "south": TimeSeries(TimeSeries.Policy.ADD), "west": TimeSeries(TimeSeries.Policy.ADD)}
        for direct_radiation_state in direct_radiation_states:
            timeslot = direct_radiation_state.getTimestamp()
            direct_radiation = direct_radiation_state.getState().intValue()

            diffuse_radiation = diffuse_by_time.get(timeslot)
            if diffuse_radiation is None:
                logger.warn("No diffuse radiation for {}, slot skipped".format(timeslot))
                continue

            temperature = temperature_by_time.get(timeslot)
            if temperature is None:
                logger.warn("No temperature for {}, slot skipped".format(timeslot))
                continue

            for i in [0, 15, 30, 45]:
                start_time = timeslot + timedelta(minutes=i)
                if start_time > end:
                    continue
                end_time = start_time + timedelta(minutes=15)

                east_expected = self.calculateExpectedValue( SunRadiation.DIRECTION_EAST, start_time, end_time, direct_radiation, diffuse_radiation, temperature)

                states["east"].add(start_time, east_expected)
                south_expected = self.calculateExpectedValue(SunRadiation.DIRECTION_SOUTH, start_time, end_time, direct_radiation, diffuse_radiation, temperature)
                states["south"].add(start_time, south_expected)
                west_expected = self.calculateExpectedValue(SunRadiation.DIRECTION_WEST, start_time, end_time, direct_radiation, diffuse_radiation, temperature)
                states["west"].add(start_time, west_expected)

                total_expected += east_expected + south_expected + west_expected

        #print(total_expected)

        if persist:
            Registry.getItem("pGF_Garage_Solar_State_Expected_Solar_East").getPersistence("jdbc").persist(states["east"])
            Registry.getItem("pGF_Garage_Solar_State_Expected_Solar_South").getPersistence("jdbc").persist(states["south"])
            Registry.getItem("pGF_Garage_Solar_State_Expected_Solar_West").getPersistence("jdbc").persist(states["west"])

        logger.info("TOTAL EXPECTED: {} - START: {}, END: {}".format(total_expected, start, end))

    def execute(self, module, input):
        start = datetime.now().astimezone().replace(minute=0, second=0, microsecond=0)
        end = start + timedelta(days=self.TIMESPAN)

        self.calculateDumpedValues(True, logger, start, end)

@rule(
    triggers = [
      GenericCronTrigger("0 0 * * * ?")
#      GenericCronTrigger("*/15 * * * * ?")
    ]
)
class CustomerPrices:
    def __init__(self):
        last_price = Registry.getItem("pGF_Garage_Solar_State_Customer_Price").getPersistence("jdbc").persistedState(datetime.now().astimezone() + timedelta(days=2))
        self.last_date = last_price.getTimestamp() if last_price else None
        self.fetch(logger)

    def fetchData(self, now, logger):
        logger.info("Customer price fetching started")

        query = "mutation ObtainToken($email: String!, $password: String!) { obtainKrakenToken(input: {email: $email, password: $password}) { token } }"
        payload = {
            "query": query,
            "operationName": "ObtainToken",
            "variables": {
                "email": customConfigs["octupus_api"]["username"],
                "password": customConfigs["octupus_api"]["password"]
            }
        }
        response = HTTP.sendHttpPostRequest(customConfigs["octupus_api"]["url"], "application/json", json.dumps(payload), {}, 10000)
        data = json.loads(response)
        if "errors" in data:
            raise Exception("Login failed: {}".format(data["errors"]))
        token = data["data"]["obtainKrakenToken"]["token"]

        query = """
        query getDayAheadPrices($accountNumber: String!) {
            account(accountNumber: $accountNumber) {
                properties {
                    electricityMalos {
                        agreements {
                            unitRateForecast {
                                validFrom
                                validTo
                                unitRateInformation {
                                    ... on TimeOfUseProductUnitRateInformation {
                                        rates {
                                            netUnitRateCentsPerKwh
                                            latestGrossUnitRateCentsPerKwh
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        """

        payload = {
            "query": query,
            "operationName": "getDayAheadPrices",
            "variables": {
                "accountNumber": customConfigs["octupus_api"]["account_number"]
            }
        }

        content = json.dumps(payload)
        response = HTTP.sendHttpPostRequest(customConfigs["octupus_api"]["url"], "application/json", content, {"Authorization": token}, 10000)
        data = json.loads(response)

        if "errors" in data:
            raise Exception("Price query failed: {}".format(data["errors"]))

        last_date = None
        series = TimeSeries(TimeSeries.Policy.ADD)
        for agreement in data["data"]["account"]["properties"][0]["electricityMalos"][0]["agreements"]:
            if len(agreement["unitRateForecast"]) == 0:
                continue

            for slot in agreement["unitRateForecast"]:
                print(slot)

                validFrom = datetime.strptime(slot["validFrom"], "%Y-%m-%dT%H:%M:%S%z").replace(microsecond=0)
                validTo = datetime.strptime(slot["validTo"], "%Y-%m-%dT%H:%M:%S%z").replace(microsecond=0)
                price = round(float(slot["unitRateInformation"]["rates"][0]["latestGrossUnitRateCentsPerKwh"]) / 100, 7)

                series.add(validFrom.astimezone(), price)
                last_date = validFrom

        if series.size() == 0:
            logger.warn("Customer prices: no slots received")
            return

        Registry.getItem("pGF_Garage_Solar_State_Customer_Price").getPersistence("jdbc").persist(series)

        logger.info("Customer prices updated. COUNT: {}".format(series.size()))

        self.last_date = last_date

    def _fetchDataSafe(self, now, logger):
        try:
            self.fetchData(now, logger)
        except Exception as e:
            logger.error("{} fetching failed: {}\n{}".format(self.__class__.__name__, e, traceback.format_exc()))

    def fetch(self, logger):
        now = datetime.now().astimezone()
        max_date = now + timedelta(days=1)

        # skip if
        # 1. last_date == tomorrow => we already have all data
        # 2. last_date == today and current < 2pm
        if self.last_date is not None and ( self.last_date.date() >= max_date.date() or ( self.last_date.date() == now.date() and now.hour < 14 ) ):
            logger.info("Customer price fetching skipped")
            return

        threading.Thread(target=self._fetchDataSafe, args=(now, logger,)).start()

    def execute(self, module, input):
        self.fetch(self.logger)

@rule(
    triggers = [
      GenericCronTrigger("0 0 * * * ?")
#      GenericCronTrigger("*/15 * * * * ?")
    ]
)
class StockPrices:
    def __init__(self):
        """CLIENT_ID = ""
        CLIENT_SECRET = ""

        ACCESS_TOKEN_URL = "https://identity.netztransparenz.de/users/connect/token"

        cmd = "curl --request POST --url '{}' --header 'accept: application/json' --header 'content-type: application/x-www-form-urlencoded' --data grant_type='client_credentials' --data 'client_id={}' --data 'client_secret={}'".format(ACCESS_TOKEN_URL, CLIENT_ID, CLIENT_SECRET)
        print(cmd)
        result = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE).stdout.read()
        data = json.loads(result)
        print(data)

        token = data["access_token"]

        DATA_URL = "https://ds.netztransparenz.de/api/v1/data/Spotmarktpreise/2026-01-22T23:45:00/2026-01-23T23:45:00/"
        cmd = "curl --url '{}' --header 'accept: application/json' --header 'authorization: Bearer {}'".format(DATA_URL, token)
        print(cmd)
        result = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE).stdout.read()
        print(result)"""

        #client_id = customConfigs["ostrom_api"]["client_id"]
        #client_secret = customConfigs["ostrom_api"]["client_secret"]
        #encoded_credentials = base64.b64encode(f"{client_id}:{client_secret}".encode("ascii"))
        #hashed_credentials = hashlib.sha256(encoded_credentials).hexdigest()

        #result = subprocess.Popen("curl --request POST --url https://auth.production.ostrom-api.io/oauth2/token --header 'accept: application/json' --header 'authorization: Basic {}' --header 'content-type: application/x-www-form-urlencoded' --data #grant_type=client_credentials".format(hashed_credentials), shell=True, stdout=subprocess.PIPE).stdout.read()
        #print(result)
        #return
        #headers = {
        #    'Authorization' : 'Basic {}'.format(hashed_credentials),
        #    'Accept': 'application/json',
        #    'Content-type': 'application/x-www-form-urlencoded',
        #}
        #data = HTTP.sendHttpPostRequest("https://auth.production.ostrom-api.io/oauth2/token", "application/x-www-form-urlencoded", "grant_type=client_credentials", headers, 5000)
        #print(data)

        #for i in range(0,365):
        #    values = self.fetch(datetime.now().astimezone() - timedelta(days=i) )
        #    print(i)
        #    #for slot, value in values.items():
        #    #    print( str(slot) + " " + str(value))

        last_price = Registry.getItem("pGF_Garage_Solar_State_Stock_Price").getPersistence("jdbc").persistedState(datetime.now().astimezone() + timedelta(days=2))
        self.last_date = last_price.getTimestamp() if last_price else None

        self.fetch(logger)

    def fetchData(self, now, logger):
        logger.info("Epexspot price fetching started")

        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

        start_date = ( self.last_date + timedelta(minutes=15) if self.last_date is not None else today_start )
        start_date_str = urllib.parse.quote_plus(start_date.isoformat().split("T")[0])

        end_date = today_start + timedelta(days=2)
        end_date_str = urllib.parse.quote_plus(end_date.isoformat().split("T")[0])

        url = "https://api.energy-charts.info/price?bzn=DE-LU&start={}&end={}".format(start_date_str,end_date_str)
        response = HTTP.sendHttpGetRequest(url, { "Accept": "application/json" }, 10000)
        #print(url)
        #print(response)

        if response is None or response == 'no content available':
            if now.hour > 15:
                logger.error("Epexspot price response is not valid")
                self.last_date = None
            return

        try:
            data = json.loads(response)
        except ValueError:
            data = None

        if data is None:
            logger.error("Epexspot price response is not valid")
            logger.error(url)
            logger.error(response)
            return

        timeslots = data.get("unix_seconds") or []
        prices = data.get("price") or []
        if len(timeslots) == 0 or len(timeslots) != len(prices):
            logger.warn("Epexspot prices: invalid or empty response")
            return

        series = TimeSeries(TimeSeries.Policy.ADD)
        for i in range(0,len(timeslots)):
            price = prices[i]
            if price is None:
                continue

            timeslot = datetime.fromtimestamp(timeslots[i]).astimezone().replace(microsecond=0)
            series.add(timeslot, round(price / 1000, 7))

        Registry.getItem("pGF_Garage_Solar_State_Stock_Price").getPersistence("jdbc").persist(series)
        logger.info("Epexspot prices updated. COUNT: {}".format(series.size()))

        self.last_date = datetime.fromtimestamp(timeslots[-1]).astimezone().replace(microsecond=0)

    def _fetchDataSafe(self, now, logger):
        try:
            self.fetchData(now, logger)
        except Exception as e:
            logger.error("{} fetching failed: {}\n{}".format(self.__class__.__name__, e, traceback.format_exc()))

    def fetch(self, logger):
        now = datetime.now().astimezone()
        max_date = now + timedelta(days=1)

        # skip if
        # 1. last_date == tomorrow => we already have all data
        # 2. last_date == today and current < 2pm
        if self.last_date is not None and ( self.last_date.date() >= max_date.date() or ( self.last_date.date() == now.date() and now.hour < 14 ) ):
            logger.info("Epexspot price fetching skipped")
            return

        threading.Thread(target=self._fetchDataSafe, args=(now, logger,)).start()

    def execute(self, module, input):
        self.fetch(self.logger)

