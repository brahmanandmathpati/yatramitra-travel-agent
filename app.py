"""YatraMitra on the web: the travel agent of lab 08 behind a small API, with one web page in front of it.
YatraMitra is FICTIONAL and all travel data is SYNTHETIC (made by travel_data.py, seed 2026). Nothing is really booked.

Run on your laptop:   pip install -r requirements.txt      then      uvicorn app:app --reload      then open http://127.0.0.1:8000
Run on Render:        build command  pip install -r requirements.txt     start command  uvicorn app:app --host 0.0.0.0 --port $PORT

WHICH MODEL runs the agent (settings are environment variables: a .env file on your laptop, the Environment page on Render):
  GROQ_API_KEY set      a REAL model through Groq (GROQ_MODEL chooses which one)
  no key                the offline scripted stand-in (NOT a real LLM), so the app always works
The page says which of the two is running. If the key is wrong, the app falls back to the stand-in and says why.
ACCESS_CODE set       the page asks for this code before it runs the agent (use it with a real key: every run spends your quota)."""
import hashlib, json, os, pathlib, threading, time, uuid
from collections import OrderedDict, deque
from typing import Optional

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import travel_data
def _stale():
    try: return json.loads(travel_data.OUT.read_text(encoding="utf-8")).get("version") != travel_data.VERSION
    except (OSError, ValueError): return True
if _stale():                                                       # the synthetic travel market, (re)made at start-up when missing or old
    travel_data.OUT.parent.mkdir(exist_ok=True)
    travel_data.OUT.write_text(json.dumps(travel_data.build()), encoding="utf-8")
DB = json.loads(travel_data.OUT.read_text(encoding="utf-8"))       # read once; each request gets its own World (bookings) over it

import agent, fw, tools
from llm import make_request, parse_request

HERE = pathlib.Path(__file__).resolve().parent
CITIES, DATES = sorted(travel_data.CITIES), travel_data.DATES

# --- 1. Which model? A real one if there is a key, the stand-in if not -----------------------------------------------------------
fw.load_env()                                                      # reads .env on a laptop; on Render the settings are already there
KEY = os.environ.get("GROQ_API_KEY", "").strip().replace("your-key-here", "")
os.environ.setdefault("AGENT_PROVIDER", "groq" if KEY else "scripted")
NOTE = ""
try:
    run = fw.runner()                                              # run(registry, request); a real model is pinged once here
except SystemExit as e:                                            # a wrong key or model name: say so on the page, do not crash
    NOTE = f"The real model could not be used, so the stand-in is running. Reason: {str(e).splitlines()[0][:220]}"
    os.environ["AGENT_PROVIDER"] = "scripted"
    run = fw.runner()
PROVIDER = fw.provider()
REAL = PROVIDER not in ("scripted", "selftest")
MODEL = f"Groq: {fw.model_name()}" if REAL else "scripted stand-in (not a real LLM)"

ACCESS_CODE = os.environ.get("ACCESS_CODE", "").strip()
MAX_PER_MINUTE = int(os.environ.get("MAX_PLANS_PER_MINUTE", 6))    # a real model costs calls: a limit for the whole app
recent, lock = deque(), threading.Lock()
PLANS = OrderedDict()                                              # plan_id -> what the Approve button needs. In memory: lost on restart.

app = FastAPI(title="YatraMitra travel agent (fictional)")
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")      # the page's photos (static/img) and other files


class TripRequest(BaseModel):
    origin: str
    destination: str
    date: str
    nights: int = Field(ge=1, le=7)
    travellers: int = Field(ge=1, le=6)
    budget: int = Field(ge=1000, le=500000)


class BookRequest(BaseModel):
    plan_id: str
    approve: bool


def guard(code):
    """The two guards in front of the agent: the access code, and a limit on runs per minute when a real model is paying."""
    if ACCESS_CODE and code != ACCESS_CODE:
        raise HTTPException(401, "Wrong or missing access code.")
    if REAL:
        with lock:
            now = time.time()
            while recent and now - recent[0] > 60: recent.popleft()
            if len(recent) >= MAX_PER_MINUTE:
                raise HTTPException(429, f"Too many requests: at most {MAX_PER_MINUTE} plans a minute. Wait a little and try again.")
            recent.append(now)


def short(obs):
    """A tool result, cut down for the page."""
    if isinstance(obs, list): return {"rows": len(obs), "first": obs[:3]}
    return obs if not isinstance(obs, str) else obs[:300]


# --- 2. The page and the facts it needs -------------------------------------------------------------------------------------------
@app.get("/")
def page():
    return FileResponse(HERE / "static" / "index.html")


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/api/info")
def info():
    return {"model": MODEL, "real_model": REAL, "note": NOTE, "cities": CITIES, "dates": DATES, "needs_access_code": bool(ACCESS_CODE)}


# --- 3. Plan: run the agent, then CHECK its answer in code ------------------------------------------------------------------------
@app.post("/api/plan")
def plan(trip: TripRequest, x_access_code: Optional[str] = Header(default=None)):
    if trip.origin not in CITIES or trip.destination not in CITIES or trip.origin == trip.destination:
        raise HTTPException(422, f"Choose two different cities from: {', '.join(CITIES)}")
    if trip.date not in DATES:
        raise HTTPException(422, f"Choose a date from {DATES[0]} to {DATES[-1]}")
    guard(x_access_code)
    request = make_request(trip.origin, trip.destination, trip.date, trip.nights, trip.travellers, trip.budget)
    world = tools.World(DB); registry = tools.Registry(world)      # a fresh pretend travel market for this request
    res = run(registry, request)                                   # the agent loop: think, act, observe, stop
    final = res["final"] or {"status": "no_answer", "text": "The agent stopped at its step limit without an answer."}
    req = parse_request([{"role": "user", "content": request}])
    checks, bookable = None, False
    if final.get("transport"):                                     # there is a plan: never trust it unchecked
        problems = agent.verify_plan(final, res["trace"])
        sums, fits = agent.check_total(final, req), final["total"] <= req["budget"]
        checks = {"grounded": not problems, "problems": problems, "arithmetic": sums, "within_budget": fits}
        bookable = final["status"] == "ok" and not problems and sums and fits
    plan_id = uuid.uuid4().hex[:12]
    if bookable:
        PLANS[plan_id] = {"registry": registry, "world": world, "calls": 0,
                          "args": {"hotel_id": final["hotel"]["id"], "check_in": req["date"], "nights": req["nights"],
                                   "idempotency_key": hashlib.sha1((plan_id + request).encode()).hexdigest()[:10]}}
        while len(PLANS) > 200: PLANS.popitem(last=False)
    steps = [{"step": t["step"], "thought": t.get("thought", ""), "tool": t["action"]["tool"] if t["action"] else None,
              "args": t["action"]["args"] if t["action"] else None, "ok": t["ok"], "observation": short(t["obs"])} for t in res["trace"]]
    return {"plan_id": plan_id, "request": request, "model": MODEL, "steps": steps, "final": final, "checks": checks, "bookable": bookable,
            "details": details(final, trip),
            "stop": res["stop"], "model_calls": res["model_calls"], "tool_calls": res["tool_calls"], "tool_errors": res["tool_errors"],
            "chars_sent": res["ctx_chars"]}


def details(final, trip):
    """The full rows behind the plan (flight or train, hotel) and the weather on arrival, looked up by id for the page.
    Only ids the agent chose are looked up, so this adds facts for display and never changes what was checked."""
    by_id = lambda kind, i: next((dict(r) for r in DB[kind] if r["id"] == i), None)
    t, h = final.get("transport") or {}, final.get("hotel") or {}
    tid = t.get("id", "")
    return {"transport": by_id("trains" if tid.startswith("T") else "flights", tid) if tid else None,
            "hotel": by_id("hotels", h["id"]) if h.get("id") else None,
            "weather": next((w for w in DB["weather"] if w["city"] == trip.destination and w["date"] == trip.date), None)}


# --- 4. Book: only our code books, and only after a person says yes ---------------------------------------------------------------
@app.post("/api/book")
def book(b: BookRequest, x_access_code: Optional[str] = Header(default=None)):
    if ACCESS_CODE and x_access_code != ACCESS_CODE:
        raise HTTPException(401, "Wrong or missing access code.")
    p = PLANS.get(b.plan_id)
    if p is None:
        raise HTTPException(404, "This plan is not on record (it failed its checks, or the app restarted). Plan the trip again.")
    out = p["registry"].call("book_hotel", p["args"], confirm=(lambda name, args: True) if b.approve else None)
    if not out["ok"]:                                              # no approval: the tool layer itself refuses
        return {"booked": False, "message": out["error"], "bookings_on_record": len(p["world"].bookings)}
    p["calls"] += 1
    r = out["result"]
    return {"booked": True, "booking_id": r["booking_id"], "hotel": r["hotel"], "nights": r["nights"], "total_rs": r["total_rs"],
            "duplicate_request": bool(r.get("duplicate_request")), "approved_clicks": p["calls"], "bookings_on_record": len(p["world"].bookings)}
