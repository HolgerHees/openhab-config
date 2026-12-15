#import http.client
import json

from openhab import Registry
from openhab.actions import HTTP

from configuration import customConfigs

from datetime import datetime

import calendar

token =  "eyJhbGciOiJSUzI1NiIsImlzcyI6Imh0dHBzOi8vYXBpLm9lZy1rcmFrZW4uZW5lcmd5L3YxL2dyYXBocWwvIiwiamt1IjoiaHR0cHM6Ly9hdXRoLm9lZy1rcmFrZW4uZW5lcmd5Ly53ZWxsLWtub3duL2p3a3MuanNvbiIsImtpZCI6InVVRG5Iak9nczBPOFZvMjhtYmMxWnlFYmZoWVlUdGNmS3Y3OHQ1U2xCNnciLCJ0eXAiOiJKV1QifQ.eyJzdWIiOiJrcmFrZW58YWNjb3VudC11c2VyOjE4OTMxMTUiLCJndHkiOiJFTUFJTC1BTkQtUEFTU1dPUkQiLCJ0b2tlblVzZSI6ImFjY2VzcyIsImVtYWlsIjoiaG9sZ2VyLmhlZXNAZ21haWwuY29tIiwiaXNzIjoiaHR0cHM6Ly9hcGkub2VnLWtyYWtlbi5lbmVyZ3kvdjEvZ3JhcGhxbC8iLCJpYXQiOjE3OTczMjczNjcsImV4cCI6MTc5NzMzMDk2Nywib3JpZ0lhdCI6MTc5NzMyNzM2NywiYXV0aF90aW1lIjoxNzk3MzI3MzY3LCJhY3IiOiI1MCJ9.AfW0hGotx7DPgqdvZ2bL_p6yZBw0v-Dnv6VIDf4JQNLivc0IYGjIAwJB-099kCM5KHesXj7-L8i2GYygU4fg80FdHJYwMLUPFUCRoU-9zIE9QqOZ3C0Xdwk0MBi8p_uJxufEhAVe-Ll0UxyKAnMZf55grdyXSIVSVU68XYm-BzgJScZd-2yFBm2hia99EuY2kXw5SiJD31BUAReJe42YWAGFZLfRCW8lAo2DnJKMzocCrxo7tYMuXr1SEU6LZjy1jdf832mn9U-W1Lz1no8wWaEGGQt7siTmhfnzu_Iy5ckfBJ8-I3cY_ceRsIYhG1pKYVpNckL_7xBfjf1Ji3vRYQ"

if token is None:
    query = "mutation MyMutation { obtainKrakenToken(input: {email: \"" + customConfigs["octupus_api"]["username"] + "\", password: \"" + customConfigs["octupus_api"]["password"] + "\"}) { token } }"
    payload = { "query": query, "operationName": "MyMutation" }
    response = HTTP.sendHttpPostRequest(customConfigs["octupus_api"]["url"], "application/json", json.dumps(payload), {}, 10000)
    data = json.loads(response)
    token = data["data"]["obtainKrakenToken"]["token"]
    print(token)

query = """
query getDayAheadPrices($accountNumber: String!, $from: DateTime) {
    account(accountNumber: $accountNumber) {
        properties {
            electricityMalos {
                agreements {
                    unitRateForecast(startAt: $from) {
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

#query = "query MyQuery { epexDayAheadPrices(periodStart: \"2026-09-21 00:00:00+02:00\", periodEnd: \"2026-09-22 00:00:00+02:00\", first: 100) { edges { node { unit value periodEnd periodStart }}}}"
payload = {
    "query": query,
    "operationName": "getDayAheadPrices",
    "variables": {
        "accountNumber": customConfigs["octupus_api"]["account_number"],
        "from": "2026-01-001T00:00:00+00:00"
    }
}

content = json.dumps(payload)
#print(content)
response = HTTP.sendHttpPostRequest(customConfigs["octupus_api"]["url"], "application/json", content, {"Authorization": token}, 10000)
data = json.loads(response)
print(data)
for slot in data["data"]["account"]["properties"][0]["electricityMalos"][0]["agreements"][0]["unitRateForecast"]:
  validFrom = datetime.strptime(slot["validFrom"], "%Y-%m-%dT%H:%M:%S%z")
  validTo = datetime.strptime(slot["validTo"], "%Y-%m-%dT%H:%M:%S%z")

  price = slot["unitRateInformation"]["rates"][0]["latestGrossUnitRateCentsPerKwh"]

  Registry.getItem("pGF_Utilityroom_Electricity_Customer_Price").getPersistence("jdbc").persist(validFrom.astimezone(), price)



