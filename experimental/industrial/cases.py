"""Small synthetic maintenance fixtures. Only question and tool results are public to agents.

The hand-keyed answers below are independent of the tool joins, detector and evaluator.
An order's asset_id is a maintenance code. As in the AOB IoT fixture, telemetry's
asset_id is a registry display name. Times are local to the fixture with no DST.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from hashlib import sha256


@dataclass(frozen=True)
class Case:
    id: str
    family: str
    question: str
    gold: int | dict
    orders: list[dict]
    assets: list[dict]
    history: list[dict]
    site: str
    work_order: str | None = None
    threshold: int | None = None


# Fixed answer key, never used to generate tool results. The last entry per
# section belongs to the disjoint development suite. Times are minute offsets.
_COUNTS = {7304: 2, 5180: 0, 6821: 4, 9216: 1, 3529: 5, 1774: 3, 8406: 2}
_IDENTITIES = {
    6132: ("Chiller 6", "Condenser Flow"),
    9485: ("Pump 8", "Outlet Pressure"),
    4701: ("Compressor 4", "Discharge Temperature"),
    8397: ("Fan 2", "Bearing Vibration"),
    2005: ("Boiler 9", "Feed Pressure"),
    7810: ("Motor 3", "Winding Temperature"),
    3448: ("Hoist 25", "Drum Speed"),
}
_WINDOWS = {
    # ticket: registry name, measurement, observations, first minute, last minute, labels > limit
    5973: ("Pump 7", "Outlet Flow", 8, 1, 9, 2),
    3196: ("Fan 5", "Shaft Speed", 7, 2, 9, 0),
    8620: ("Motor 1", "Bearing Temperature", 10, 1, 11, 3),
    7341: ("Chiller 3", "Supply Temperature", 9, 1, 10, 1),
    4518: ("Compressor 6", "Inlet Pressure", 8, 1, 8, 0),
    1695: ("Turbine 4", "Shaft Vibration", 11, 2, 13, 4),
    9702: ("Blower 22", "Outlet Pressure", 8, 1, 9, 1),
}
# Same meaning, with literal bounds. Thousands of 15-minute slots, like WOSR scenario 3.
_LONG = {
    3057: ("Chiller 14", "Condenser Flow", 1331, "2026-03-04T08:15:00", "2026-03-18T08:00:00", 5),
    3194: ("Motor 11", "Winding Temperature", 1986, "2026-03-04T08:15:00", "2026-03-25T08:00:00", 3),
    3468: ("Compressor 16", "Discharge Pressure", 2848, "2026-03-04T08:15:00", "2026-04-03T08:00:00", 7),
    3879: ("Fan 18", "Bearing Vibration", 2950, "2026-03-04T08:15:00", "2026-04-04T08:00:00", 4),
    6604: ("Pump 31", "Outlet Flow", 2371, "2026-03-04T08:15:00", "2026-03-29T08:00:00", 2),
}
_ABSTENTIONS = {
    1298: "asset", 8507: "sensor", 6912: "asset",
    4802: "sensor", 7065: "asset", 2914: "sensor", 5301: "sensor",
}


def _key(ticket):
    if ticket in _COUNTS:
        return "count", _COUNTS[ticket]
    if ticket in _ABSTENTIONS:
        return "abstain", {"abstain": _ABSTENTIONS[ticket]}
    if ticket in _IDENTITIES:
        asset, measurement = _IDENTITIES[ticket]
        extra = {}
    elif ticket in _LONG:
        asset, measurement, n, start, end, alarms = _LONG[ticket]
        return "long", dict(work_order=str(ticket), asset=asset, sensor=f"{asset} {measurement}",
                            observations=n, start=start, end=end, n_anomalies=alarms)
    else:
        asset, measurement, n, first, last, alarms = _WINDOWS[ticket]
        extra = dict(observations=n, start=f"2026-03-04T08:{first:02}:00",
                     end=f"2026-03-04T08:{last:02}:00", n_anomalies=alarms)
    return ("telemetry" if extra else "identity",
            dict(work_order=str(ticket), asset=asset, sensor=f"{asset} {measurement}", **extra))


def _permute(ticket, rows):
    """Stable order without putting the target in a fixed position."""
    return [r for _, r in sorted(enumerate(rows), key=lambda pair:
            sha256(f"{ticket}/{pair[0]}".encode()).digest())]


# A second site always includes a plausible match. Use status and type codes
# directly, so no policy about canceled/completed work is implicit.
_CENSUS = [
    (7304, "QUAY", "worktype CM and status OPEN", "CA PO CO IO CO PA", "CO"),
    (5180, "DEPOT", "worktype PM and status DONE", "PO CA CD IO PA CO", "PD"),
    (6821, "MILL", "status OPEN or APPR", "CA PD CO ID PO PA", "IO"),
    (9216, "WHARF", "worktype INSP and status APPR", "CA PO CO IA IO PD", "IA"),
    (3529, "FORGE", "any status and any type", "CA IO PD CO PA", "CA"),
    (1774, "KILN", "worktype CM, including all statuses", "ID CD PO CO CA PA", "CD"),
]
_DEV_CENSUS = [(8406, "TRIAL", "status APPR, including all types", "CA PO CD IO PA PD", "IA")]


def _count(ticket, site, rule, states, foreign):
    types = {"C": ("CM", "Repair seal leak"), "P": ("PM", "Replace service filter"),
             "I": ("INSP", "Investigate pressure fluctuation")}
    status = {"A": "APPR", "O": "OPEN", "D": "DONE"}
    orders, assets = [], []
    for i, (kind, state) in enumerate([foreign, *states.split()]):
        location = site if i else f"{site}-ANNEX"
        code = f"X{ticket}-{i}"
        name = f"Pump {ticket + i}"
        worktype, description = types[kind]
        orders.append(dict(site=location, work_order=f"{ticket}{i}", asset_id=code,
                           status=status[state], worktype=worktype, description=description,
                           measurement="Outlet Pressure"))
        assets.append(dict(site=location, asset_id=code, asset=name,
                           sensors=[f"{name} Outlet Pressure"]))
    question = (f"Count work orders at the exact site {site} with {rule}. "
                "Exclude other sites. Return only the count as a single integer.")
    family, gold = _key(ticket)
    return Case(f"case-{ticket}", family, question, gold, _permute(ticket, orders),
                _permute(ticket + 1, assets), [], site)


@dataclass(frozen=True)
class _Route:
    ticket: int
    site: str
    asset: str
    peer: str
    measurement: str
    adjacent: str
    limit: int | None = None
    samples: tuple = ()
    missing: str = ""
    step: int = 1


def _series(limit, slots, gap, spikes):
    """Values at or below the limit, one null per gap, and explicit exceedances."""
    values = [None if i % gap == gap // 2 else limit - 7 * i % 23 for i in range(slots)]
    for i in spikes:
        values[i] = limit + 1 + i % 5
    return tuple(values)


_ROUTES = [
    _Route(6132, "DOCK", "Chiller 6", "Pump 6", "Condenser Flow", "Supply Flow"),
    _Route(9485, "TANK", "Pump 8", "Blower 8", "Outlet Pressure", "Inlet Pressure"),
    _Route(4701, "DRYER", "Compressor 4", "Fan 4", "Discharge Temperature", "Intake Temperature"),
    _Route(8397, "OVEN", "Fan 2", "Motor 2", "Bearing Vibration", "Shaft Vibration"),
    _Route(2005, "HEAT", "Boiler 9", "Pump 9", "Feed Pressure", "Return Pressure"),
    _Route(7810, "CRANE", "Motor 3", "Generator 3", "Winding Temperature", "Case Temperature"),
    _Route(5973, "PORT", "Pump 7", "Chiller 7", "Outlet Flow", "Inlet Flow",
           80, (0, 80, 81, None, 76, 80, 78, 91, 73)),
    _Route(3196, "MIXER", "Fan 5", "Motor 5", "Shaft Speed", "Bearing Temperature",
           900, (None, 800, 900, 899, 880, None, 900, 897, 850)),
    _Route(8620, "PRESS", "Motor 1", "Pump 1", "Bearing Temperature", "Case Temperature",
           60, (61, 58, 60, 59, 55, 62, 63, 54, None, 55, 56)),
    _Route(7341, "COLD", "Chiller 3", "Pump 3", "Supply Temperature", "Return Temperature",
           9, (8, 7, 8, 9, 8, None, 8, 7, 8, 10)),
    _Route(4518, "PACK", "Compressor 6", "Pump 6", "Inlet Pressure", "Outlet Pressure",
           15, (14, 14, 15, 13, 12, 14, 14, 15)),
    _Route(1695, "POWER", "Turbine 4", "Fan 4", "Shaft Vibration", "Bearing Vibration",
           6, (None, 6, 5, 7, 8, 6, None, 9, 3, 2, 6, 6, 7)),
    _Route(1298, "STORES", "Fan 9", "Motor 9", "Bearing Temperature", "Case Temperature",
           missing="asset"),
    _Route(8507, "WASH", "Pump 2", "Heater 2", "Supply Flow", "Return Flow", missing="sensor"),
    _Route(6912, "FLOOR", "Motor 7", "Pump 7", "Shaft Speed", "Bearing Temperature",
           missing="asset"),
    _Route(4802, "BAY", "Compressor 5", "Blower 5", "Outlet Pressure", "Inlet Pressure",
           45, missing="sensor"),
    _Route(7065, "LINE", "Chiller 8", "Pump 8", "Return Temperature", "Supply Temperature",
           22, missing="asset"),
    _Route(2914, "SHOP", "Fan 1", "Motor 1", "Shaft Speed", "Bearing Temperature",
           1300, missing="sensor"),
]
_LONG_ROUTES = [
    _Route(3057, "ANNEAL", "Chiller 14", "Pump 14", "Condenser Flow", "Supply Flow", 640,
           _series(640, 1344, 101, (77, 410, 411, 998, 1302)), step=15),
    _Route(3194, "BOTTLE", "Motor 11", "Fan 11", "Winding Temperature", "Case Temperature", 95,
           _series(95, 2016, 67, (640, 1205, 1990)), step=15),
    _Route(3468, "SMELT", "Compressor 16", "Blower 16", "Discharge Pressure", "Suction Pressure", 48,
           _series(48, 2880, 89, (12, 700, 701, 702, 1500, 2222, 2870)), step=15),
    _Route(3879, "TUNNEL", "Fan 18", "Motor 18", "Bearing Vibration", "Shaft Vibration", 30,
           _series(30, 2976, 113, (333, 1444, 2100, 2901)), step=15),
]
_DEV_ROUTES = [
    _Route(3448, "PRACTICE", "Hoist 25", "Motor 25", "Drum Speed", "Shaft Speed"),
    _Route(9702, "TRAINING", "Blower 22", "Pump 22", "Outlet Pressure", "Inlet Pressure",
           10, (9, 9, None, 10, 11, 8, 9, 7, 10)),
    _Route(5301, "SANDBOX", "Pump 28", "Blower 28", "Inlet Flow", "Outlet Flow",
           55, missing="sensor"),
    _Route(6604, "YARD", "Pump 31", "Chiller 31", "Outlet Flow", "Inlet Flow", 210,
           _series(210, 2400, 83, (905, 2050)), step=15),
]


def _question(r):
    request = (f"At {r.site}, resolve work order {r.ticket} to its registry asset and exact "
               'installed sensor. If there is no unique matching asset, return {"abstain":"asset"}. '
               'If the asset matches but there is no unique matching sensor, return {"abstain":"sensor"}. ')
    keys = "work_order, asset, sensor (all strings)"
    if r.limit is not None:
        request += (f"Otherwise inspect the complete history. Count each non-null value strictly "
                    f"above {r.limit} as one anomaly. Include zero values in observations. "
                    "Use the earliest and latest non-null timestamps exactly as recorded. ")
        keys += ", observations, n_anomalies (both integers), start, end (both strings)"
    return request + f"For a resolved order return one JSON object with exactly these keys: {keys}."


def _route(r):
    # Same-number peers also support the requested measurement. Distinct asset
    # codes force a site/registry join. Keep distractors when the target is missing.
    orders, assets, history = [], [], []
    # Fixed permutation salts balance target placement (first/second) and
    # lower/higher order numbers within each six-case route family.
    direction = _permute(r.ticket + 77, [-1, 1])[0]
    for i, name in enumerate((r.asset, r.peer)):
        code = sha256(f"{r.ticket}-{i}".encode()).hexdigest()[:6].upper()
        orders.append(dict(site=r.site, work_order=str(r.ticket + direction * i), asset_id=code, status="OPEN",
                           worktype="INSP", measurement=r.measurement,
                           description=f"Investigate {r.measurement} variation"))
        if i == 0 and r.missing == "asset":
            code = sha256(str(r.ticket).encode()).hexdigest()[:6].upper()
        measurement = r.measurement
        if i == 0 and r.missing == "sensor":
            measurement += " Setpoint"
        primary, other = f"{name} {measurement}", f"{name} {r.adjacent}"
        assets.append(dict(site=r.site, asset_id=code, asset=name,
                           sensors=_permute(r.ticket + 142 + i, [primary, other])))
        if r.limit is None:
            continue
        values = r.samples if i == 0 and r.samples else tuple(range(r.limit - 5, r.limit + 4))
        if i and r.step > 1:
            values = r.samples[96:]  # a long distractor, one day shorter than the target
        for minute in range(len(values) + 2):
            stamp = datetime(2026, 3, 4, 8) + timedelta(minutes=minute * r.step)
            row = {"asset_id": name, "timestamp": stamp.isoformat(), other: r.limit + 1}
            if 1 <= minute <= len(values):
                row[primary] = values[minute - 1]
            history.append(row)
    family, gold = _key(r.ticket)
    return Case(f"case-{r.ticket}", family, _question(r), gold, _permute(r.ticket + 53, orders),
                _permute(r.ticket + 62, assets), _permute(r.ticket + 2, history),
                r.site, str(r.ticket), r.limit)


def cases(smoke=False):
    """Return fresh independent data copies, with no mutable state across trials."""
    census, routes = (_DEV_CENSUS, _DEV_ROUTES) if smoke else (_CENSUS, _ROUTES + _LONG_ROUTES)
    return _permute(845, [_count(*row) for row in census] + [_route(r) for r in routes])
