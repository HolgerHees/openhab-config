import math
from datetime import datetime, timezone

from configuration import customConfigs

LATITUDE, LONGITUDE = [float(x) for x in customConfigs["location"].split(",")]

# https://azimut.polka-umwelt.de/
# https://www.sonnenverlauf.de/
horizon_slots = [
    { "azimut":   0.00,  "elevation_map": { 30.0: { 'all': 0.2 }                            } },   # Nachbar 1 (geradezu) - 15.0°
    { "azimut":  14.00,  "elevation_map": {  8.0: { 'all': 0.2 }, 11.0: { 'all': 0.3 }      } },   # Lücke - 8.0°
    { "azimut":  24.50,  "elevation_map": { 11.0: { 'all': 0.2 }                            } },   # Nachbar 2 - 11.0°
    { "azimut":  36.00,  "elevation_map": {  8.0: { 'all': 0.2 }, 11.0: { 'all': 0.3 }      } },   # Lücke - 8.0°
    { "azimut":  44.00,  "elevation_map": { 11.0: { 'all': 0.2 }                            } },   # Nachbar 3 - 11.0°
    { "azimut":  52.00,  "elevation_map": {  8.0: { 'all': 0.2 }, 11.0: { 'all': 0.3 }      } },   # Lücke - 8.0°
    { "azimut":  56.00,  "elevation_map": { 17.0: { 'all': 0.2 }                            } },   # Erster Großer Baum - 17.0
    { "azimut":  65.00,  "elevation_map": {  9.0: { 'all': 0.2 }, 17.0: { 'all': 0.3 }      } },   # Strasse - 9°
    { "azimut":  72.00,  "elevation_map": { 17.0: { 'all': 0.2 }                            } },   # Baumreihe bei Fam. Marder - 17.0°
    { "azimut":  84.00,  "elevation_map": { 17.0: { 'all': 0.2 }, 25.5: { 'all': 0.3, 'east': 0.7 } } },   # Zweiter Teil der Baumreihe bei Fam. Marder - 25.5°
    { "azimut":  99.00,  "elevation_map": { 10.0: { 'all': 0.2 }, 12.0: { 'all': 0.3 }      } },   # Lücke - 10.0°
    { "azimut": 102.00,  "elevation_map": { 12.0: { 'all': 0.2 }                            } },   # Lücke - 13.5°
    { "azimut": 111.50,  "elevation_map": { 12.0: { 'all': 0.2 }                            } },   # Lücke - 12.5°
    { "azimut": 120.50,  "elevation_map": { 10.0: { 'all': 0.2 }                            } },   # Lücke - 10.0°
    { "azimut": 126.00,  "elevation_map": {  8.0: { 'all': 0.2 }, 10.0: { 'all': 0.3 }      } },   # Lücke - 8.0°
    { "azimut": 131.00,  "elevation_map": { 10.0: { 'all': 0.2 }                            } },   # Lücke - 10.0°
    { "azimut": 137.50,  "elevation_map": {  8.0: { 'all': 0.2 }, 10.0: { 'all': 0.3 }      } },   # Lücke - 8.0°
    { "azimut": 152.00,  "elevation_map": { 12.5: { 'all': 0.2 }                            } },   # Große Tanne links von Brendel - 12.5°
    { "azimut": 159.00,  "elevation_map": { 10.0: { 'all': 0.2 }, 12.5: { 'all': 0.3 }      } },   # Nachbar (Brendel) - 10.0°
    { "azimut": 173.00,  "elevation_map": { 12.5: { 'all': 0.2 }                            } },   # Nachbar (hinten) - 12.5°
    { "azimut": 192.00,  "elevation_map": { 18.0: { 'all': 0.2 }                            } },   # Große Tanne hinten rechts - 18.0°
    { "azimut": 203.00,  "elevation_map": { 15.5: { 'all': 0.2 }                            } }    # 10.5°

    # { "azimut":   0.00,  "elevation_map": { 30.0: 0.2               } },   # Nachbar 1 (geradezu) - 15.0°
    # { "azimut":  14.00,  "elevation_map": {  8.0: 0.2, 11.0: 0.3    } },   # Lücke - 8.0°
    # { "azimut":  24.50,  "elevation_map": { 11.0: 0.2               } },   # Nachbar 2 - 11.0°
    # { "azimut":  36.00,  "elevation_map": {  8.0: 0.2, 11.0: 0.3    } },   # Lücke - 8.0°
    # { "azimut":  44.00,  "elevation_map": { 11.0: 0.2               } },   # Nachbar 3 - 11.0°
    # { "azimut":  52.00,  "elevation_map": {  8.0: 0.2, 11.0: 0.3    } },   # Lücke - 8.0°
    # { "azimut":  56.00,  "elevation_map": { 17.0: 0.2               } },   # Erster Großer Baum - 17.0
    # { "azimut":  65.00,  "elevation_map": {  9.0: 0.2, 17.0: 0.3    } },   # Strasse - 9°
    # { "azimut":  72.00,  "elevation_map": { 17.0: 0.2               } },   # Baumreihe bei Fam. Marder - 17.0°
    # { "azimut":  86.00,  "elevation_map": { 17.0: 0.2, 25.5: 0.4    } },   # Zweiter Teil der Baumreihe bei Fam. Marder - 25.5°
    # { "azimut":  99.00,  "elevation_map": { 10.0: 0.2, 12.0: 0.3    } },   # Lücke - 10.0°
    # { "azimut": 102.00,  "elevation_map": { 12.0: 0.2               } },   # Lücke - 13.5°
    # { "azimut": 111.50,  "elevation_map": { 12.0: 0.2               } },   # Lücke - 12.5°
    # { "azimut": 120.50,  "elevation_map": { 10.0: 0.2               } },   # Lücke - 10.0°
    # { "azimut": 126.00,  "elevation_map": {  8.0: 0.2, 10.0: 0.3    } },   # Lücke - 8.0°
    # { "azimut": 131.00,  "elevation_map": { 10.0: 0.2               } },   # Lücke - 10.0°
    # { "azimut": 137.50,  "elevation_map": {  8.0: 0.2, 10.0: 0.3    } },   # Lücke - 8.0°
    # { "azimut": 152.00,  "elevation_map": { 12.5: 0.2               } },   # Große Tanne links von Brendel - 12.5°
    # { "azimut": 159.00,  "elevation_map": { 10.0: 0.2, 12.5: 0.3    } },   # Nachbar (Brendel) - 10.0°
    # { "azimut": 173.00,  "elevation_map": { 12.5: 0.2               } },   # Nachbar (hinten) - 12.5°
    # { "azimut": 192.00,  "elevation_map": { 18.0: 0.2               } },   # Große Tanne hinten rechts - 18.0°
    # { "azimut": 203.00,  "elevation_map": { 15.5: 0.2               } }    # 10.5°

#    { "azimut":   0.00,  "elevation_map": { 15.0: 0.0, 30.0: 0.5 } },   # Nachbar 1 (geradezu)
#    { "azimut":  14.00,  "elevation_map": {  6.0: 0.0,  8.0: 0.1, 12.0: 0.2 } },
#    { "azimut":  24.50,  "elevation_map": { 11.0: 0.0, 12.0: 0.1 } },   # Nachbar 2
#    { "azimut":  36.00,  "elevation_map": {  6.0: 0.0,  8.0: 0.1, 12.0: 0.2 } },
#    { "azimut":  44.00,  "elevation_map": { 11.0: 0.0, 12.0: 0.1 } },   # Nachbar 3
#    { "azimut":  52.00,  "elevation_map": {  6.0: 0.0,  8.0: 0.1, 12.0: 0.2 } },
#    { "azimut":  56.00,  "elevation_map": { 17.0: 0.0, 19.2: 0.1 } },   # Erster Großer Baum
#    { "azimut":  65.00,  "elevation_map": {  8.0: 0.0,  9.0: 0.1, 14.0: 0.2 } },   # Strasse
#    { "azimut":  72.00,  "elevation_map": { 13.0: 0.0, 22.0: 0.1, 23.0: 0.2 } },   # Baumreihe bei Fam. Marder
#    { "azimut":  86.00,  "elevation_map": { 25.5: 0.0, 27.5: 0.1 } },   # Zweiter Teil der Baumreihe bei Fam. Marder
#    { "azimut":  99.00,  "elevation_map": {  8.0: 0.0, 10.0: 0.1, 12.0: 0.2, 16.0: 0.3 } },
#    { "azimut": 102.00,  "elevation_map": { 11.5: 0.0, 13.5: 0.1, 15.5: 0.2, 17.5: 0.3 } },
#    { "azimut": 111.50,  "elevation_map": { 10.5: 0.0, 12.5: 0.1, 14.5: 0.2, 16.5: 0.3 } },
#    { "azimut": 120.50,  "elevation_map": {  8.0: 0.0, 10.0: 0.1, 12.0: 0.2, 16.0: 0.3 } },
#    { "azimut": 126.00,  "elevation_map": {  6.0: 0.0,  8.0: 0.1 } },
#    { "azimut": 131.00,  "elevation_map": {  8.0: 0.0, 10.0: 0.1 } },
#    { "azimut": 137.50,  "elevation_map": {  6.0: 0.0,  8.0: 0.1 } },
#    { "azimut": 152.00,  "elevation_map": { 10.5: 0.0, 12.5: 0.1 } },   # Große Tanne links von Brendel
#    { "azimut": 159.00,  "elevation_map": {  8.0: 0.0, 10.0: 0.1 } },   # Nachbar (Brendel)
#    { "azimut": 173.00,  "elevation_map": { 12.5: 0.0, 12.5: 0.1 } },   # Nachbar (hinten)
#    { "azimut": 192.00,  "elevation_map": { 18.0: 0.0, 20.0: 0.1 } },   # Große Tanne hinten rechts
#    { "azimut": 203.00,  "elevation_map": { 10.5: 0.0, 12.5: 0.1 } }
]

# Inkscape ist 0 Grad rechts, also Osten
# Astro Binding fängt oben im Norden an
# d.h. die Inkscape Gradzahlen müssen + 90 Grad gerechnen werden

class AstronCalculator():
    @staticmethod
    def solar_position(ts: float, latitude: float, longitude: float, refraction: bool = True):
        """
        Compute the sun's elevation and azimuth.

        tz         : timestamp
        latitude   : geographic latitude in degrees (north positive)
        longitude  : geographic longitude in degrees (east positive)
        refraction : apply atmospheric refraction correction (apparent elevation)

        Returns    : (elevation_deg, azimuth_deg)
                     Azimuth: 0° = north, 90° = east, 180° = south, 270° = west
        """
        # Julian date and Julian centuries since J2000
        jd = ts / 86400.0 + 2440587.5
        t = (jd - 2451545.0) / 36525.0

        # Mean longitude and mean anomaly of the sun
        mean_long = (280.46646 + t * (36000.76983 + t * 0.0003032)) % 360
        mean_anom = 357.52911 + t * (35999.05029 - 0.0001537 * t)
        ecc = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)  # Earth orbit eccentricity

        m_rad = math.radians(mean_anom)
        eq_of_center = (math.sin(m_rad) * (1.914602 - t * (0.004817 + 0.000014 * t))
                        + math.sin(2 * m_rad) * (0.019993 - 0.000101 * t)
                        + math.sin(3 * m_rad) * 0.000289)
        true_long = mean_long + eq_of_center

        omega = 125.04 - 1934.136 * t
        apparent_long = true_long - 0.00569 - 0.00478 * math.sin(math.radians(omega))

        # Obliquity of the ecliptic
        obliq_mean = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60
        obliq = obliq_mean + 0.00256 * math.cos(math.radians(omega))

        # Solar declination
        declination = math.degrees(math.asin(math.sin(math.radians(obliq))
                                             * math.sin(math.radians(apparent_long))))

        # Equation of time (minutes)
        y = math.tan(math.radians(obliq / 2)) ** 2
        l0_rad = math.radians(mean_long)
        eq_of_time = 4 * math.degrees(
            y * math.sin(2 * l0_rad)
            - 2 * ecc * math.sin(m_rad)
            + 4 * ecc * y * math.sin(m_rad) * math.cos(2 * l0_rad)
            - 0.5 * y * y * math.sin(4 * l0_rad)
            - 1.25 * ecc * ecc * math.sin(2 * m_rad)
        )

        # True solar time -> hour angle
        utc_minutes = (ts % 86400) / 60
        #utc_minutes = utc.hour * 60 + utc.minute + utc.second / 60 + utc.microsecond / 6e7
        true_solar_time = (utc_minutes + eq_of_time + 4 * longitude) % 1440
        hour_angle = true_solar_time / 4 - 180  # degrees

        # Horizontal coordinates
        phi = math.radians(latitude)
        delta = math.radians(declination)
        h_rad = math.radians(hour_angle)

        cos_zenith = (math.sin(phi) * math.sin(delta)
                      + math.cos(phi) * math.cos(delta) * math.cos(h_rad))
        cos_zenith = max(-1.0, min(1.0, cos_zenith))
        zenith = math.degrees(math.acos(cos_zenith))
        elevation = 90 - zenith

        # Azimuth (clockwise from north)
        azimuth = math.degrees(math.atan2(
            math.sin(h_rad),
            math.cos(h_rad) * math.sin(phi) - math.tan(delta) * math.cos(phi)
        )) + 180
        azimuth %= 360

        # Atmospheric refraction (NOAA formula)
        if refraction and elevation > -0.575:
            te = math.tan(math.radians(elevation))
            if elevation > 85:
                corr = 0
            elif elevation > 5:
                corr = 58.1 / te - 0.07 / te**3 + 0.000086 / te**5
            else:
                corr = 1735 + elevation * (-518.2 + elevation * (103.4 + elevation * (-12.79 + elevation * 0.711)))
            elevation += corr / 3600
        elif refraction:
            elevation += (-20.774 / math.tan(math.radians(elevation))) / 3600

        return elevation, azimuth

class SunRadiation():
    # haus um 3.2 grad gedreht
    # 3.2492105921044496
    AZIMUT_GARDEN_DEVIATION  = 3.3

    DIRECTION_EAST = "east"
    DIRECTION_SOUTH = "south"
    DIRECTION_WEST = "west"

    @staticmethod
    def getElevationFactor(ts: float, direction = None ):
        azimut, elevation, min_elevation, min_factor = SunRadiation.getSunData(ts, direction)
        return [min_factor if elevation <= min_elevation else 1.0, azimut]

    @staticmethod
    def getSunData(ts: float, direction = None ):
        elevation, azimut = AstronCalculator.solar_position(ts, LATITUDE, LONGITUDE) # 3 times faster then astro binding

        active_horizon_slot = horizon_slots[0]
        for horizon_slot in horizon_slots:
            if azimut < horizon_slot["azimut"] + 90.0:
                break
            active_horizon_slot = horizon_slot

        elevation_slot = [0, 1.0]
        for _elevation, _factor_map in active_horizon_slot["elevation_map"].items():
            _factor = _factor_map.get(direction, _factor_map['all'])

            if direction is not None and direction == SunRadiation.DIRECTION_SOUTH:
                _elevation += 3.0
                _factor = _factor * 0.5

            if elevation <= _elevation:
                elevation_slot = [_elevation, _factor]
                break

        return azimut, elevation, elevation_slot[0], elevation_slot[1]

    @staticmethod
    def getSunPowerPerHour(ts: float, cloud_cover, sun_radiation = None ):

        azimut, elevation, min_elevation, min_factor = SunRadiation.getSunData(ts)
        
        east_multiplier = 0
        south_multiplier = 0
        west_multiplier = 0
        
        if sun_radiation is not None or elevation > 0:
            # https://rechneronline.de/funktionsgraphen/
            # x^2 * -1 + 1
            # x^4 * -1 + 1
            
            _start = 20.0 + SunRadiation.AZIMUT_GARDEN_DEVIATION
            _end = 160.0 + SunRadiation.AZIMUT_GARDEN_DEVIATION
            if azimut >= _start and azimut <= _end:
                # 20° (0) => -1 (0)
                # 160° (140) => 1 (2)
                eastX = ( ( azimut - _start ) * 2.0 / ( _end - _start ) ) - 1.0
                east_multiplier = ( math.pow( eastX, 10.0 ) * -1.0 ) + 1.0

            _start = 110.0 + SunRadiation.AZIMUT_GARDEN_DEVIATION
            _end = 250.0 + SunRadiation.AZIMUT_GARDEN_DEVIATION
            if azimut >= _start and azimut <= _end:
                # 110° (0) => -1 (0)
                # 250° (140) => 1 (2)
                southX = ( ( azimut - _start ) * 2.0 / ( _end - _start ) ) - 1.0
                south_multiplier = ( math.pow( southX, 10.0 ) * -1.0 ) + 1.0

            _start = 200.0 + SunRadiation.AZIMUT_GARDEN_DEVIATION
            _end = 340.0 + SunRadiation.AZIMUT_GARDEN_DEVIATION
            if azimut >= _start and azimut <= _end:
                # 200° (0) => -1 (0)
                # 340° (140) => 1 (2)           
                west_x = ( ( azimut - _start ) * 2.0 / ( _end - _start ) ) - 1.0
                west_multiplier = ( math.pow( west_x, 10.0 ) * -1.0 ) + 1.0

        if sun_radiation is None:
            _used_radians = math.radians(elevation)
            if _used_radians < 0.0: _used_radians = 0.0
            
            # Cloud Cover is between 0 and 9 - but converting to 0 and 8
            # https://en.wikipedia.org/wiki/Okta
            _cloud_cover = cloud_cover
            if _cloud_cover > 8.0: _cloud_cover = 8.0
            _cloud_coverFactor = _cloud_cover / 8.0
            
            # http://www.shodor.org/os411/courses/_master/tools/calculators/solarrad/
            # http://scool.larc.nasa.gov/lesson_plans/CloudCoverSolarRadiation.pdf
            _max_radiation = 990.0 * math.sin( _used_radians ) - 30.0
            if _max_radiation < 0.0: _max_radiation = 0.0
            _effective_radiation = _max_radiation * ( 1.0 - 0.75 * math.pow( _cloud_coverFactor, 3.4 ) )

            _effective_radiation = _effective_radiation * min_factor
        else:
            _effective_radiation = sun_radiation

        _effective_east_radiation = _effective_radiation * east_multiplier
        _effective_south_radiation = _effective_radiation * south_multiplier
        _effective_west_radiation = _effective_radiation * west_multiplier

        _active_directions = []
        if east_multiplier > 0.0: _active_directions.append("E")
        if south_multiplier > 0.0: _active_directions.append("S")
        if west_multiplier > 0.0: _active_directions.append("W")
        activeMsg = u" • {}".format("+".join(_active_directions)) if len(_active_directions) > 0 else u""
        
        sunElevationMsg = round( elevation, 1 )
        sunAzimutMsg = round( azimut, 1 )
      
        min_elevationMsg = u" (min {})".format( round( min_elevation,1) ) if min_elevation > 0 else ""
        
        debug_info = { "azimut": sunAzimutMsg, "elevation": sunElevationMsg, "min_elevation": min_elevationMsg, "effective_radiation": round(_effective_radiation / 60.0, 1), "active": activeMsg }

        return _effective_east_radiation, _effective_south_radiation, _effective_west_radiation, _effective_radiation, debug_info

    @staticmethod
    def getWindowSunPowerPerHour( area, radiation ):
        # https://de.wikipedia.org/wiki/Energiedurchlassgrad
        # https://www.fensterversand.com/info/qualitaet/g-wert-fenster.php
        # https://www.fensterversand.com/fenster/verglasung/dreifachverglasung.php
        # G Value of 0.55 "3-Windowpane heat reflecting glass"
        return area * radiation * 0.55

    @staticmethod
    def getWallSunPowerPerHour( area, radiation ):
        # 66.2 is the lazyness of the wall
        return area * radiation / 66.2
