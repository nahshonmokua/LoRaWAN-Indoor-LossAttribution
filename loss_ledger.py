"""Shared code of the notebooks: the data files, the frame table, the packet-counter reconstruction and the shared silences.

A frame is one LoRaWAN uplink of one device, identified by its session (one over-the-air join) and its frame counter. The raw
export stores every frame that reached the database through any gateway, many of them two to six times; the frame table holds
each frame once, with the gateways that received it and whether the two published kerlink001 files hold it."""
import base64
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path("../all_data_files")                             # the three Zenodo files, as get_data.sh stores them
RAW = DATA / "unsorted_combined_measurements_data.csv"       # Zenodo v3, file 1: every uplink, with every gateway that received it
KERLINK = DATA / "combined_measurements_data.csv"            # Zenodo v4, file 1: the uplinks kerlink001 received, before the cleaning
CLEANED = DATA / "cleaned_dataset_per_device.csv"            # Zenodo v4, file 3: the same uplinks after the sensor cleaning
FRAMES = Path("Data_Files/frames.parquet")                   # the frame table, written by notebook 01
RESULTS = Path("Results")

DEVICES = {"pilotdevice": "ED0", "pilotdevice01": "ED1", "pilotdevice02": "ED2",
           "pilotdevice03": "ED3", "pilotdevice04": "ED4", "pilotdevice05": "ED5"}
START, END = pd.Timestamp("2024-10-01", tz="UTC"), pd.Timestamp("2025-10-01", tz="UTC")
GATEWAY = "kerlink001"
GATEWAY_NAMES = {"kerlink001": "kerlink", "eui-a84041ffff22def8": "def8", "eui-a84041ffff22dea4": "dea4"}   # the three gateways
                                                             # with more than a few dozen frames; two others received 47 between them
SLOTS = [f"uplink_message_rx_metadata_{i}_gateway_ids_gateway_id" for i in range(4)]
THRESHOLD = 4                                                # minutes of silence of all six devices that make a shared silence
SCHEDULE_DAY = (pd.Timestamp("2025-07-04", tz="UTC") - START).days  # day 276: the sketch was updated on 4 July 2025 (UTC); from this day the second schedule
READINGS = ["co2", "pm25", "temperature", "humidity", "pressure"]   # the sensor readings in each payload: ppm, ug/m3, degC, % RH, hPa

RAW_COLUMNS = {"time": "db_time", "received_at": "received_at", "end_device_ids_device_id": "device",
               "uplink_message_session_key_id": "session_key", "uplink_message_f_cnt": "f",
               "uplink_message_decoded_payload_packetCount": "p", "uplink_message_confirmed": "confirmed",
               "uplink_message_f_port": "port", "uplink_message_frm_payload": "payload",
               "uplink_message_settings_data_rate_lora_spreading_factor": "sf", "uplink_message_settings_frequency": "freq",
               "uplink_message_consumed_airtime": "toa", "uplink_message_received_at": "ns_received_at",
               **{f"uplink_message_decoded_payload_{r}": r for r in READINGS},
               **{slot: f"gw{i}" for i, slot in enumerate(SLOTS)},
               **{f"uplink_message_rx_metadata_{i}_time": f"gt{i}" for i in range(3)},   # slot 3 has no time in the export
               **{f"uplink_message_rx_metadata_{i}_{c}": f"{a}{i}" for i in range(4)
                  for c, a in (("timestamp", "ts"), ("channel_rssi", "rssi"), ("snr", "snr"))}}


def read_raw():
    """Rows of the raw export for the six devices in the year, columns renamed; a frame counter of 0, which TTN leaves out, as 0."""
    raw = pd.read_csv(RAW, usecols=list(RAW_COLUMNS), low_memory=False).rename(columns=RAW_COLUMNS)
    raw = raw[raw["device"].isin(DEVICES)].copy()
    raw["device"] = raw["device"].map(DEVICES)
    for c in ("db_time", "received_at", "ns_received_at", "gt0", "gt1", "gt2"):
        raw[c] = pd.to_datetime(raw[c], utc=True, format="mixed")
    raw = raw[(raw["received_at"] >= START) & (raw["received_at"] < END)].copy()
    raw["f"] = raw["f"].fillna(0).astype("int64")
    raw["toa"] = raw["toa"].str.rstrip("s").astype(float)
    raw["freq"] = raw["freq"] / 1e6
    raw["pressure"] = (raw["pressure"] + 655.36).round(2)   # the sketch sends hPa x 100 in 16 bits: the decoded value is hPa - 655.36
    return raw.reset_index(drop=True)


def modem_text(payloads):
    """True where the 18 payload bytes hold the modem's command text ("AT+...") instead of sensor values and the packet counter."""
    unique = pd.Series(payloads.unique())
    flag = dict(zip(unique, unique.map(lambda s: b"AT+" in base64.b64decode(s))))
    return payloads.map(flag).astype(bool)


def adjusted_rssi(rssi, snr):
    """The measure by which The Things Stack ranks the gateways that received an uplink for its downlink (lorawan-stack,
    pkg/networkserver/downlink.go, buildMetadataComparator, with lora.AdjustedRSSI): the channel RSSI plus the SNR when the SNR
    is -5 dB or less, plus SNR/3 - 10/3 when it lies between -5 and 10 dB."""
    rssi, snr = np.asarray(rssi, float), np.asarray(snr, float)
    return rssi + np.where(snr <= -5, snr, np.where(snr < 10, snr / 3 - 10 / 3, 0.0))


def schedule_sf(p, new):
    """The SF the sketch sets for attempt p: five attempts per SF, SF12 down to SF7 until the update of the sketch on 4 July 2025,
    SF7 up to SF10 after it (new = True)."""
    block = p // 5
    return np.where(new, 7 + block % 4, 12 - block % 6)


def build_frames(raw):
    """One row per frame: when the network received it, its counters, settings and sensor readings, the gateways that received it,
    the rows of the raw export that store it, and whether Zenodo v4 file 1 (kerlink001, before the cleaning) and file 3 (after it)
    hold it, with the database time of its row in file 3, the clock of that file. Two more times: the network server's time of the
    first copy it received (ns_received_at) and kerlink001's own clock at reception (kerlink_time; the community gateways give
    none). For each of the three gateways: its concentrator counter at the end of the reception (ts_*, microseconds), channel
    RSSI and SNR; and the gateway that the network server tries first for the frame's downlink (first_gateway)."""
    gw = raw[[f"gw{i}" for i in range(4)]]
    kerlink_time = raw["gt0"].where(gw["gw0"].eq(GATEWAY))
    for i in (1, 2):
        kerlink_time = kerlink_time.fillna(raw[f"gt{i}"].where(gw[f"gw{i}"].eq(GATEWAY)))
    raw = raw.assign(by_kerlink=gw.eq(GATEWAY).any(axis=1), by_community=(gw.notna() & gw.ne(GATEWAY)).any(axis=1),
                     kerlink_time=kerlink_time)
    # each gateway's concentrator counter (microseconds, 32 bits), channel RSSI and SNR, and the gateway that the network server
    # tries first for the downlink: the highest adjusted RSSI. The export leaves out an SNR of exactly 0 dB, as it leaves out other
    # zero values, so a gateway entry without an SNR has 0 dB.
    per_gw = {}
    for gid, name in GATEWAY_NAMES.items():
        for c in ("ts", "rssi", "snr"):
            v = pd.Series(np.nan, index=raw.index)
            for i in range(4):
                v = v.fillna(raw[f"{c}{i}"].where(gw[f"gw{i}"].eq(gid)))
            per_gw[f"{c}_{name}"] = v
        per_gw[f"snr_{name}"] = per_gw[f"snr_{name}"].mask(per_gw[f"rssi_{name}"].notna() & per_gw[f"snr_{name}"].isna(), 0.0)
    adj = np.column_stack([np.where(gw[f"gw{i}"].notna(), adjusted_rssi(raw[f"rssi{i}"], raw[f"snr{i}"].fillna(0.0)), -np.inf)
                           for i in range(4)])
    first_gateway = np.take_along_axis(gw.to_numpy(dtype=object), adj.argmax(axis=1)[:, None], axis=1)[:, 0]   # ties: the earlier slot
    raw = raw.assign(**per_gw, first_gateway=first_gateway)
    key = ["device", "session_key", "f"]
    g = raw.groupby(key, sort=False)
    assert g["received_at"].nunique().eq(1).all() and g["payload"].nunique().eq(1).all()   # copies of a frame are identical
    assert g["ns_received_at"].nunique().eq(1).all()
    assert all(g[c].nunique(dropna=False).le(1).all() for c in [*per_gw, "first_gateway"])
    frames = g.agg(received_at=("received_at", "first"), ns_received_at=("ns_received_at", "first"),
                   kerlink_time=("kerlink_time", "max"), copies=("received_at", "size"), by_kerlink=("by_kerlink", "max"),
                   by_community=("by_community", "max"), p=("p", "first"), sf=("sf", "first"), freq=("freq", "first"),
                   toa=("toa", "first"), payload=("payload", "first"), **{r: (r, "first") for r in READINGS},
                   **{c: (c, "first") for c in [*per_gw, "first_gateway"]}).reset_index()
    frames["modem_text"] = modem_text(frames["payload"])
    frames.loc[frames["modem_text"], ["p"] + READINGS] = np.nan                 # neither counter nor sensor values in these frames
    # sessions numbered per device in the order they began
    first = frames.groupby(["device", "session_key"])["received_at"].min().reset_index()
    first["session"] = first.sort_values("received_at").groupby("device").cumcount()
    frames = frames.merge(first[["device", "session_key", "session"]], on=["device", "session_key"])
    # the schedule: SF7 to SF10 in every session that began on or after 4 July 2025, the day the sketch was updated
    frames["new_schedule"] = frames.groupby(["device", "session"])["received_at"].transform("min") >= pd.Timestamp("2025-07-04", tz="UTC")
    # Zenodo v4 file 1: kerlink001's frames before the cleaning
    k1 = pd.read_csv(KERLINK, usecols=["end_device_ids_device_id", "uplink_message_session_key_id", "uplink_message_f_cnt"])
    k1 = k1[k1["end_device_ids_device_id"].isin(DEVICES)]
    k1 = pd.DataFrame({"device": k1["end_device_ids_device_id"].map(DEVICES), "session_key": k1["uplink_message_session_key_id"],
                       "f": k1["uplink_message_f_cnt"].fillna(0).astype("int64")}).drop_duplicates()
    frames = frames.merge(k1, on=key, how="left", indicator=True)
    frames["kerlink"] = frames.pop("_merge").eq("both")
    # Zenodo v4 file 3: each cleaned row is a stored copy of a frame, found by device, frame counter and database time
    # (some copies share their database time, so the copies are taken once each)
    cl = pd.read_csv(CLEANED, usecols=["time", "device_id", "f_count"])
    cl = pd.DataFrame({"device": cl["device_id"], "f": cl["f_count"].fillna(0).astype("int64"),
                       "db_time": pd.to_datetime(cl["time"], utc=True, format="mixed")})
    hit = raw[["device", "f", "db_time", "session_key"]].drop_duplicates().merge(cl, on=["device", "f", "db_time"])
    assert len(hit) == len(cl)                                                   # every cleaned row is one copy of one frame
    rows = hit.groupby(key).agg(cleaned_rows=("db_time", "size"), cleaned_time=("db_time", "min")).reset_index()
    frames = frames.merge(rows, on=key, how="left")
    frames["cleaned_rows"] = frames["cleaned_rows"].fillna(0).astype("int64")
    columns = ["device", "session", "f", "received_at", "ns_received_at", "kerlink_time", "p", "sf", "freq", "toa"] + READINGS + [
               "copies", "by_kerlink", "by_community", "kerlink", "cleaned_rows", "cleaned_time", "modem_text", "new_schedule",
               *per_gw, "first_gateway"]
    return frames[columns].sort_values(["device", "session", "f"]).reset_index(drop=True)


def read_frames():
    return pd.read_parquet(FRAMES)


def steps(frames, received):
    """For the received frames of each session, in frame-counter order: the frames missing since the previous received frame
    of the session (none before the first) and the time of that frame. received: a boolean mask on frames."""
    r = frames.loc[received, ["device", "session", "f", "received_at"]]
    g = r.groupby(["device", "session"], sort=False)
    out = pd.DataFrame({"missing": (g["f"].diff() - 1).fillna(0).astype("int64"), "prev_time": g["received_at"].shift()}, index=r.index)
    assert (out["missing"] >= 0).all()
    return out


def placed_missing(frames, received):
    """One row per frame that a record lacks between two of its received frames of a session, placed in time between them:
    the k-th of n missing frames at start + (end - start) * k / (n + 1). Columns: at (the index of the later received frame),
    device, new_schedule and time."""
    st = steps(frames, received)
    s = st[st["missing"] > 0]
    n = s["missing"].to_numpy()
    at = np.repeat(s.index.to_numpy(), n)
    k = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + 1                # 1 to n within each interval
    ns = lambda t: t.dt.tz_convert(None).to_numpy(dtype="datetime64[ns]").astype("int64")
    a, b = np.repeat(ns(s["prev_time"]), n), np.repeat(ns(frames.loc[s.index, "received_at"]), n)
    t = a + np.round((b - a) * (k / np.repeat(n + 1, n))).astype("int64")
    return pd.DataFrame({"at": at, "device": frames.loc[at, "device"].to_numpy(),
                         "new_schedule": frames.loc[at, "new_schedule"].to_numpy(), "time": pd.to_datetime(t, unit="ns", utc=True)})


def dropped(frames):
    """Attempts that sent no frame, between consecutive frames of a session that carry the packet counter: delta p - delta f,
    booked to the later frame (attempts before a session's first frame are not counted)."""
    r = frames.loc[frames["p"].notna(), ["device", "session", "f", "p"]]
    g = r.groupby(["device", "session"], sort=False)
    d = (g["p"].diff() - g["f"].diff()).fillna(0)
    assert (d >= 0).all()
    return d.astype("int64").reindex(frames.index, fill_value=0)


def shared_silences(device, time, minutes=THRESHOLD):
    """Intervals of at least `minutes` in which none of the devices has a frame: where the gaps of all devices of at least that
    length overlap. device, time: one entry per frame. Returns a frame with start, end and hours."""
    d = pd.DataFrame({"device": device.reset_index(drop=True), "t": time.reset_index(drop=True)}).sort_values(["device", "t"])
    thr = np.timedelta64(int(minutes * 60e9), "ns")
    events = []
    for _, grp in d.groupby("device", sort=False):
        t = grp["t"].dt.tz_convert(None).to_numpy(dtype="datetime64[ns]")
        a, b = t[:-1], t[1:]
        keep = (b - a) >= thr
        events += [(s, 1) for s in a[keep]] + [(e, -1) for e in b[keep]]
    events.sort(key=lambda x: (x[0], x[1]))                                     # a gap that ends closes before one that starts
    n, depth, start, out = d["device"].nunique(), 0, None, []
    for t, step in events:
        depth += step
        if step == 1 and depth == n:
            start = t
        elif step == -1 and depth == n - 1 and start is not None:
            if t - start >= thr:
                out.append((start, t))
            start = None
    s = pd.DataFrame(out, columns=["start", "end"])
    s["start"], s["end"] = s["start"].dt.tz_localize("UTC"), s["end"].dt.tz_localize("UTC")
    s["hours"] = (s["end"] - s["start"]).dt.total_seconds() / 3600
    return s


def overlaps(start, end, silences):
    """True where the interval (start, end) overlaps one of the silences (sorted, disjoint); False where start is missing."""
    out = np.zeros(len(start), bool)
    has = start.notna().to_numpy()
    if len(silences) == 0 or not has.any():
        return out
    ns = lambda s: s.dt.tz_convert(None).to_numpy(dtype="datetime64[ns]").astype("int64")
    s0, s1 = ns(silences["start"]), ns(silences["end"])
    a, b = ns(start[has]), ns(end[has])
    k = np.searchsorted(s1, a, side="right")                                    # the first silence that ends after the start
    hit = np.zeros(a.size, bool)
    ok = k < len(s0)
    hit[ok] = s0[k[ok]] < b[ok]
    out[has] = hit
    return out


def inside(time, silences):
    """True where the time lies inside one of the silences (sorted, disjoint)."""
    if len(silences) == 0:
        return np.zeros(len(time), bool)
    ns = lambda s: s.dt.tz_convert(None).to_numpy(dtype="datetime64[ns]").astype("int64")
    s0, s1, t = ns(silences["start"]), ns(silences["end"]), ns(time)
    k = np.searchsorted(s0, t, side="right") - 1
    ok = k >= 0
    out = np.zeros(t.size, bool)
    out[ok] = t[ok] < s1[k[ok]]
    return out


def day_of_year(time):
    """The day of the year of each time: 0 for 1 October 2024 (UTC) to 364 for 30 September 2025."""
    d = ((pd.Series(time) - START) // pd.Timedelta(days=1)).to_numpy(dtype="int64")
    assert ((d >= 0) & (d < (END - START).days)).all()
    return d


def per_day(day, values=None):
    """The count of each day of the year, or the sum of the values on it."""
    return np.bincount(day, weights=values, minlength=(END - START).days)


def block_bootstrap(counts, block=7, draws=2000, seed=20261215, split=SCHEDULE_DAY):
    """Moving-block bootstrap over the days of the year (Kuensch 1989), within each SF schedule: each draw joins blocks of `block`
    consecutive days, each starting on a day drawn at random among the days of the first schedule (before `split`), into a stretch
    as long as that schedule, and blocks drawn among the days of the second schedule (from `split` on) into the rest, so that every
    draw holds the days of each schedule in their real number; it sums `counts` (one row per day, one column per count) over the
    year so drawn. Every column is summed over the same days, so that ratios of columns and their differences come from the same
    years. The day of the update, 4 July 2025, counts with the second schedule. Returns one row per draw."""
    counts = np.asarray(counts, float)
    rng = np.random.default_rng(seed)
    total = 0
    for part in (counts[:split], counts[split:]):
        n = len(part)
        starts = rng.integers(0, n - block + 1, size=(draws, -(-n // block)))
        days = (starts[:, :, None] + np.arange(block)).reshape(draws, -1)[:, :n]
        total = total + np.stack([part[d].sum(axis=0) for d in days])
    return total


def draft_reconstruction(clean, minutes=THRESHOLD):
    """The draft's reconstruction, rule for rule, on the cleaned file (Zenodo v4, file 3): per device in time order, delta p and
    delta f between consecutive rows; delta f < 0 is a reset and its interval is not reconstructed; firmware-level drops
    max(0, delta p - delta f); missing uplinks max(0, delta f - 1); a shared interruption is a silence of all six devices of at
    least `minutes`; an interval that overlaps one is set apart with its closing row. Returns the rows with these columns and the
    interruptions."""
    df = clean.sort_values(["device_id", "time"], kind="stable").reset_index(drop=True)
    g = df.groupby("device_id", sort=False)
    df["prev_time"] = g["time"].shift()
    dp, dfc = g["p_count"].diff(), g["f_count"].diff()
    df["reset"] = dfc.lt(0)
    df["valid"] = df["prev_time"].notna() & ~df["reset"]
    df["fw"] = (dp - dfc).clip(lower=0).where(df["valid"], 0).fillna(0)
    df["miss"] = (dfc - 1).clip(lower=0).where(df["valid"], 0).fillna(0)
    sil = shared_silences(df["device_id"], df["time"], minutes)
    df["shared"] = overlaps(df["prev_time"], df["time"], sil)
    return df, sil
