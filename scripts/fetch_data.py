#!/usr/bin/env python3
"""Fetch the exact training data (not bundled): USGS NWIS daily discharge
(public domain) + Open-Meteo ERA5 precip/ET0 (CC BY 4.0) for the 24 arid
basins, into data-work/ as npz + basins.json for scripts/train.py.
Requires: requests, numpy (training only; runtime is stdlib-only)."""
import json, os, time
import numpy as np, requests
BASINS = [('09482000', 'SANTA CRUZ RIVER AT CONTINENTAL, AZ', 'AZ', 31.87150114, -110.980125, 4356.4, 0.14), ('09447800', 'BONITA CREEK NEAR MORENCI, AZ.', 'AZ', 32.9556458, -109.5312047, 782.2, 0.152), ('09471380', 'UPPER BABOCOMARI RIVER NEAR HUACHUCA CITY, AZ', 'AZ', 31.63201389, -110.4020472, 408.4, 0.177), ('09473000', 'ARAVAIPA CREEK NEAR MAMMOTH, AZ.', 'AZ', 32.84467778, -110.6292861, 1390.8, 0.191), ('09513780', 'NEW RIVER NEAR ROCK SPRINGS, AZ.', 'AZ', 33.97436667, -112.09909444, 176.9, 0.174), ('09504500', 'OAK CREEK NEAR CORNVILLE, AZ', 'AZ', 34.764817, -111.891319, 919.4, 0.214), ('09505350', 'DRY BEAVER CREEK NEAR RIMROCK, AZ', 'AZ', 34.72863146, -111.775708, 367.8, 0.222), ('08408500', 'DELAWARE RIVER NR RED BLUFF, NM', 'NM', 32.02314167, -104.0544556, 1784.5, 0.106), ('09367500', 'LA PLATA RIVER NEAR FARMINGTON, NM', 'NM', 36.737575, -108.2503361, 1510.0, 0.151), ('07208500', 'RAYADO CREEK NEAR CIMARRON, NM', 'NM', 36.37234444, -104.9692889, 168.3, 0.363), ('08380500', 'GALLINAS CREEK NEAR MONTEZUMA, NM', 'NM', 35.65199444, -105.3188306, 217.6, 0.406), ('08267500', 'RIO HONDO NEAR VALDEZ, NM', 'NM', 36.5417972, -105.5565222, 93.8, 0.341), ('09419665', 'SLOAN CHANNEL AT CHARLESTON BLVD NR LAS VEGAS, NV', 'NV', 36.159722, -115.044444, 373.0, 0.062), ('094196781', 'FLAMINGO WASH AT NELLIS BLVD NR LAS VEGAS, NV', 'NV', 36.14302819, -115.0655537, 556.8, 0.062), ('10324500', 'ROCK CK NR BATTLE MOUNTAIN, NV', 'NV', 40.83040556, -116.5883417, 2237.1, 0.228), ('10352500', 'MCDERMITT CK NR MCDERMITT, NV', 'NV', 41.9665572, -117.831812, 582.7, 0.221), ('10321950', 'MAGGIE CK AT MAGGIE CR CYN NR CARLIN, NV', 'NV', 40.80324824, -116.2000813, 865.1, 0.256), ('10297500', 'W WALKER RV AT HOYE BRG NR WELLINGTON, NV', 'NV', 38.72806389, -119.427861, 1287.2, 0.305), ('10316500', 'LAMOILLE CK NR LAMOILLE, NV', 'NV', 40.69076057, -115.477003, 64.5, 0.336), ('10189000', 'EAST FORK SEVIER RIVER NEAR KINGSTON, UT', 'UT', 38.19636955, -112.1477005, 3126.1, 0.257), ('09409100', 'SANTA CLARA RIVER ABV BAKER RES, NR CENTRAL, UT', 'UT', 37.38470108, -113.6319052, 300.4, 0.233), ('09288000', 'CURRANT CREEK NEAR FRUITLAND, UT', 'UT', 40.20023128, -110.9076623, 362.6, 0.368), ('09277500', 'DUCHESNE RIVER NEAR TABIONA, UT', 'UT', 40.2997472, -110.6042556, 914.3, 0.233), ('10215900', 'MANTI CREEK BLW DUGWAY CREEK, NR MANTI, UT', 'UT', 39.25912877, -111.579916, 68.4, 0.367)]
OUT = os.path.join(os.path.dirname(__file__), "..", "data-work")
def main():
    os.makedirs(OUT, exist_ok=True); meta = []
    for site, name, state, lat, lon, area, aridity in BASINS:
        r = requests.get("https://waterservices.usgs.gov/nwis/dv/", params=dict(
            format="rdb", sites=site, startDT="2005-01-01", endDT="2025-12-31",
            parameterCd="00060", statCd="00003"), timeout=180)
        r.raise_for_status()
        lines = [l for l in r.text.splitlines() if not l.startswith("#")]
        hdr = lines[0].split("\t")
        vi = [i for i, h in enumerate(hdr) if "00060" in h and not h.endswith("_cd")][0]
        di = hdr.index("datetime"); q = {}
        for l in lines[2:]:
            p = l.split("\t")
            try: q[p[di]] = float(p[vi])
            except Exception: pass
        m = requests.get("https://archive-api.open-meteo.com/v1/archive", params=dict(
            latitude=lat, longitude=lon, start_date="2005-01-01", end_date="2025-12-31",
            daily="precipitation_sum,et0_fao_evapotranspiration", timezone="UTC"), timeout=180)
        m.raise_for_status(); d = m.json()["daily"]
        dates = d["time"]
        np.savez_compressed(os.path.join(OUT, site + ".npz"), dates=np.array(dates),
            q=np.array([q.get(x, np.nan) for x in dates], float),
            rain=np.array(d["precipitation_sum"], float),
            et0=np.array(d["et0_fao_evapotranspiration"], float))
        meta.append(dict(site=site, name=name, state=state, lat=lat, lon=lon,
                         area_km2=area, aridity=aridity))
        print(site, name, flush=True); time.sleep(0.5)
    json.dump(meta, open(os.path.join(OUT, "basins.json"), "w"), indent=1)
if __name__ == "__main__":
    main()
