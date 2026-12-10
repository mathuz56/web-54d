# app/content.py
import asyncio, base64, json, httpx, logging

log = logging.getLogger(__name__)
from . import config

def uv(v: dict):
    k = next(iter(v)); val = v[k]
    if k == "mapValue":   return {kk: uv(vv) for kk, vv in val.get("fields", {}).items()}
    if k == "arrayValue": return [uv(x) for x in val.get("values", [])]
    if k == "integerValue": return int(val)
    if k == "doubleValue":  return float(val)
    if k == "booleanValue": return val
    if k == "nullValue":  return None
    return val

def _wk(s):
    try: return int(s[1:])
    except Exception: return 999

def _dk(s):
    try: return int(s[1:])
    except Exception: return 9

def walk_calendar(data: dict):
    out = []
    for w in sorted((data or {}).keys(), key=_wk):
        days = data[w] or {}
        for d in sorted(days.keys(), key=_dk):
            for wid in (days[d] or {}).get("wo", []):
                if wid and wid != "rest":
                    out.append((wid, w, d))
    return out

def _name_from_token(id_token: str) -> str:
    try:
        p = id_token.split(".")[1]; p += "=" * (-len(p) % 4)
        return json.loads(base64.urlsafe_b64decode(p)).get("name", "")
    except Exception:
        return ""

async def _fs_get(c: httpx.AsyncClient, path: str, token: str) -> dict:
    r = await c.get(f"{config.FS}/{path}", headers={"Authorization": f"Bearer {token}"})
    r.raise_for_status()
    return r.json()

async def _fetch_workout(c, wid, token):
    try:
        wf = (await _fs_get(c, f"companies/{config.CID}/workouts/{wid}", token)).get("fields", {})
    except Exception:
        return None
    title = uv(wf.get("title", {"stringValue": wid}))
    detail = {
        "duration": uv(wf.get("duration", {"nullValue": None})),
        "target_area": uv(wf.get("target_area", {"nullValue": None})),
        "equipments": uv(wf.get("equipments", {"nullValue": None})),
        "desc": uv(wf.get("desc", {"nullValue": None})),
        "intensity": uv(wf.get("intensity", {"nullValue": None})),
    }
    media = uv(wf.get("media", {"nullValue": None})) or []
    for m in media:
        if isinstance(m, dict) and m.get("type") == "video" and m.get("url"):
            return {"id": wid, "title": title, "url": m["url"],
                    "thumb": m.get("thumbnailUrl"), "detail": detail, "exercises": []}
    return None  # v1: solo workouts con video a nivel workout; ejercicios -> iteracion futura

# rank de slot para ordenar programas (primary antes que secondary)
_SLOT_RANK = {"primary": 0, "a": 0, "secondary": 1, "b": 1}


async def member_explore_ctx(c, uid: str, id_token: str):
    """Contexto que bfe usa para GATEAR el explore: `user_state` = purchasesJWT (JWT firmado
    con los packs que posee el member) y `plan_id` (del aplan). Sin estos, bfe trata al member
    como si no tuviera packs -> las colecciones de paga vuelven vacias aunque este suscrito."""
    try:
        f = (await _fs_get(c, f"user_profiles/{config.CID}:{uid}", id_token)).get("fields", {})
    except Exception:
        return "", ""
    user_state = (f.get("purchasesJWT") or {}).get("stringValue", "") or ""
    aplan = (f.get("aplan") or {}).get("stringValue", "") or ""
    plan_id = aplan.split(":")[-1] if aplan else ""
    return user_state, plan_id


async def _bfe_collection(c, coll_id: str, id_token: str, user_state: str = "", plan_id: str = ""):
    """Lee una coleccion explore de FitBudd via bfe. Devuelve {title, free, items[]} o None.
    bfe expande y GATEA por acceso: sin user_state/plan_id validos -> items=[] en las de paga."""
    # Todo el cuerpo va dentro del try: bfe es un API de terceros; una forma inesperada
    # (data=list, items no iterable, etc.) NO debe tumbar el endpoint entero -> degrada
    # esta coleccion a None y build_on_demand la salta (if not col: continue).
    try:
        params = {"workouts": "true", "custom": "true"}
        if user_state:
            params["user_state"] = user_state
        if plan_id:
            params["plan_id"] = plan_id
        r = await c.get(f"{config.BFE}/explore/{config.CID}/workout/collection/{coll_id}",
                        params=params,
                        headers={"fb-token": id_token, "fb-project": config.FB_PROJECT})
        r.raise_for_status()
        d = (r.json() or {}).get("data", {}) or {}
        if not isinstance(d, dict):
            return None
        items = [it for it in (d.get("items") or [])
                 if isinstance(it, dict) and it.get("type") == "workouts" and it.get("id")]
        return {"title": d.get("title") or "", "free": bool(d.get("free")), "items": items}
    except Exception:
        return None


async def build_on_demand(id_token: str, uid: str) -> dict:
    """Videos on-demand: colecciones explore de FitBudd, gateadas por suscripcion 54D ON.
    Independiente de aplan/programa principal — cualquier suscriptor los ve."""
    async with httpx.AsyncClient(timeout=30, headers={"User-Agent": config.UA}) as c:
        user_state, plan_id = await member_explore_ctx(c, uid, id_token)
        cols = await asyncio.gather(*[_bfe_collection(c, cid, id_token, user_state, plan_id)
                                      for cid in config.ON_DEMAND_COLLECTIONS])

        # ids de workout unicos -> resolver URL de video a nivel workout (concurrente, acotado)
        wanted = {}
        for col in cols:
            if col:
                for it in col["items"]:
                    wanted.setdefault(it["id"], it)
        sem = asyncio.Semaphore(12)
        async def _one(wid):
            async with sem:
                return wid, await _fetch_workout(c, wid, id_token)
        cache = {}
        if wanted:
            for wid, wk in await asyncio.gather(*[_one(w) for w in wanted]):
                if wk:
                    cache[wid] = wk

        collections, locked = [], False
        for cid, col in zip(config.ON_DEMAND_COLLECTIONS, cols):
            if not col:
                continue
            vids = []
            for it in col["items"]:
                wk = cache.get(it["id"])
                if not wk:
                    continue
                vids.append({**wk,
                             "thumb": wk.get("thumb") or it.get("thumbnail"),
                             "duration": (wk.get("detail") or {}).get("duration") or it.get("duration"),
                             "_collection": col["title"]})
            if vids:
                collections.append({"id": cid, "title": col["title"],
                                    "free": col["free"], "videos": vids})
            elif not col["free"]:
                locked = True  # coleccion de paga sin items => member sin acceso 54D ON

        return {"collections": collections, "subscribe_cta": locked,
                "subscribe_url": config.SUBSCRIBE_URL}

async def build_content(id_token: str, uid: str) -> dict:
    async with httpx.AsyncClient(timeout=30, headers={"User-Agent": config.UA}) as c:
        prof = (await _fs_get(c, f"user_profiles/{config.CID}:{uid}", id_token)).get("fields", {})
        aplan = prof.get("aplan", {}).get("stringValue")
        name = (prof.get("displayName", {}).get("stringValue")
                or prof.get("name", {}).get("stringValue")
                or prof.get("profile", {}).get("mapValue", {}).get("fields", {}).get("name", {}).get("stringValue")
                or _name_from_token(id_token))
        if not aplan:
            return {"name": name, "startDate": None, "planId": None, "programs": [], "calendar": []}

        plan = (await _fs_get(c, f"plans/{aplan}", id_token)).get("fields", {})
        cal_data = uv(plan.get("data", {"nullValue": None})) or {}
        # wom2 ya viene DECODIFICADO por uv(); sus entries son dicts planos (no Firestore)
        wom2 = uv(plan.get("wom2", {"nullValue": None})) or {}
        start_ymd = uv(plan.get("startDate", {"nullValue": None}))
        plan_id = aplan.split(":")[-1] if aplan else None

        # cada programa (schedule) -> items (workoutId, week, day)
        progs = []
        native = uv(plan.get('wom', {'nullValue': None})) or {}
        refs = uv(plan.get('weeks', {'nullValue': None})) or []
        async def read_week(ref):
            if not isinstance(ref, str) or not ref or '/' in ref or ref in ('.', '..'):
                raise ValueError('Invalid plan week reference')
            try:
                doc = await _fs_get(c, f'plans/{aplan}/weeks/{ref}', id_token)
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code != 404:
                    raise
                return {}  # unused future week
            return uv({'mapValue': doc})

        for i in range(0, len(refs), 8):
            for week in await asyncio.gather(*(read_week(ref) for ref in refs[i:i+8])):
                offset = week.get('offset')
                if type(offset) is not int or offset < 0 or offset % 7:
                    continue
                days = cal_data.setdefault(f'w{offset//7+1}', {})
                for day, cell in (week.get('data') or {}).items():
                    if day not in {f'd{n}' for n in range(1,8)} or not isinstance(cell, dict):
                        continue
                    # Preserve explicit inline edits/rest. Fill missing workout cells only.
                    if 'wo' in (days.get(day) or {}):
                        continue
                    primary = cell.get('wa') if cell.get('wa') is not None else cell.get('wprimary')
                    secondary = cell.get('wb') if cell.get('wb') is not None else cell.get('wsecondary')
                    ids = [wid for slot in (primary, secondary) if isinstance(slot, list)
                           for wid in slot if isinstance(wid,str) and wid]
                    if ids:
                        days[day] = {'wo': list(dict.fromkeys(ids))}
        for sid, entries in {**native, **wom2}.items():
            e = entries[0] if isinstance(entries, list) and entries else (entries if isinstance(entries, dict) else {})
            title = e.get("title", sid)
            slot = e.get("slot", "")
            try:
                sched = (await _fs_get(c, f"companies/{config.CID}/schedules/{sid}", id_token)).get("fields", {})
                title = e.get("title") or uv(sched.get("title", {"stringValue": sid}))
                sdata = uv(sched.get("data", {"nullValue": None})) or {}
            except Exception:
                sdata = {}
            items = walk_calendar(sdata)
            progs.append((sid, title, slot, items))
            # A repeated self-assignment can exist only in wom2. Project its
            # template into the response; never write back to the member plan.
            for segment in entries[1:] if isinstance(entries, list) else ():
                if not isinstance(segment, dict) or segment.get('self') is not True or segment.get('o') != 0:
                    continue
                start, duration = segment.get('s'), segment.get('d')
                if type(start) is not int or type(duration) is not int or start < 0 or duration <= 0:
                    continue
                for week, days in sdata.items():
                    for day, cell in days.items():
                        if not (week.startswith('w') and week[1:].isdigit() and int(week[1:]) > 0 and day in {f'd{i}' for i in range(1, 8)}):
                            continue
                        index = (int(week[1:]) - 1) * 7 + int(day[1:]) - 1
                        if index >= duration or not isinstance(cell, dict) or not cell.get('wo'):
                            continue
                        w, d = divmod(start + index, 7)
                        # Explicit calendar entries (including rest) win.
                        cal_data.setdefault(f'w{w+1}', {}).setdefault(f'd{d+1}', cell)
        progs.sort(key=lambda p: _SLOT_RANK.get(p[2], 2))

        # workout ids: calendario + todos los programas
        ids = set(w for w, _, _ in walk_calendar(cal_data))
        for _, _, _, items in progs:
            ids.update(w for w, _, _ in items)
        ids = list(ids)

        # fetch concurrente acotado (asyncio.gather + semaforo)
        sem = asyncio.Semaphore(12)
        async def _one(wid):
            async with sem:
                return wid, await _fetch_workout(c, wid, id_token)
        cache = {}
        if ids:
            for wid, wk in await asyncio.gather(*[_one(w) for w in ids]):
                if wk:
                    cache[wid] = wk

        # programas con sus videos
        programs = []
        wid_to_prog = {}
        for sid, title, slot, items in progs:
            vids = []
            for wid, w, d in items:
                wid_to_prog.setdefault(wid, title)
                wk = cache.get(wid)
                if wk:
                    vids.append({**wk, "week": w, "day": d})
            if not vids:
                log.warning("Assigned schedule has no readable videos: %s", sid)
            if vids:
                programs.append({"title": title, "slot": slot, "count": len(vids), "videos": vids})

        # calendario (con _prog para distinguir videos del mismo dia)
        weeks = {}
        for wid, w, d in walk_calendar(cal_data):
            wk = cache.get(wid)
            if not wk:
                continue
            weeks.setdefault(w, {}).setdefault(d, []).append(
                {**wk, "week": w, "day": d, "_prog": wid_to_prog.get(wid)})
        calendar = [{"week": w, "days": [{"day": d, "videos": weeks[w][d]}
                                         for d in sorted(weeks[w], key=_dk)]}
                    for w in sorted(weeks, key=_wk)]

        start_d = None
        if start_ymd:
            try:
                from datetime import date
                start_d = date(int(start_ymd[0:4]), int(start_ymd[4:6]), int(start_ymd[6:8])).isoformat()
            except Exception:
                pass
        return {"name": name, "startDate": start_d, "planId": plan_id,
                "programs": programs, "calendar": calendar}