import requests

API_KEY = 'dd68cbb1f89a85e7e069c97c56db5ec4'

r = requests.get(
    'https://restapi.amap.com/v3/direction/transit/integrated',
    params={
        'origin':      '117.1993,39.1439',
        'destination': '117.2219,39.1136',
        'city':        '天津',
        'cityd':       '天津',
        'strategy':    '0',
        'key':         API_KEY,
    },
    timeout=8
)
print(r.json())
