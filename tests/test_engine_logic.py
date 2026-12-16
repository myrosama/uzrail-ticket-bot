"""Booking logic (offline: the railway is faked). Run: python tests/test_engine_logic.py"""
import os
import sys
import tempfile
import threading
import time

os.environ["UZRAILBOT_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from uzrailbot import eticket  # noqa: E402
from uzrailbot.engine import Engine, match_train, pick_seats  # noqa: E402
from uzrailbot.store import Store  # noqa: E402

# ---- matching: price is per ticket, classes and chosen trains filter
train = {"number": "056Ж", "departureDate": "08.11.2099 19:23", "arrivalDate": "09.11.2099 08:22",
         "cars": [{"freeSeats": 3, "type": "ПЛАЦ", "tariffs": [{"classServiceType": "3П", "tariff": 245140}]},
                  {"freeSeats": 2, "type": "КУПЕ", "tariffs": [{"classServiceType": "2К", "tariff": 390000}]}]}
trip = {"trains": [], "classes": ["3П", "2К"], "maxPrice": 250000}
assert [m["cls"] for m in match_train(trip, train)] == ["3П"], "a 390 000 ticket is over a 250 000 limit"
assert match_train(dict(trip, maxPrice=0), train)[1]["free"] == 2
assert match_train(dict(trip, trains=["058З"]), train) == []

# ---- seats: the tightest block, and never more than are free
assert pick_seats(["3", "10", "11", "12", "40"], 3) == [10, 11, 12]
assert pick_seats(["5"], 2) == []

# ---- together means one kupe compartment (4 berths) or one plaskart bay (4 + 2 side berths), not just one car
from uzrailbot.classes import seat_block, sits_together  # noqa: E402
assert pick_seats(["4", "5", "6", "20"], 2, "2К") == [5, 6], "4 and 5 are next to each other by number, but in two compartments"
assert not sits_together("2К", [20, 28]) and sits_together("2К", [17, 20]), "the user's case: kupe seats 20 and 28"
assert seat_block("3П", 53) == seat_block("3П", 1) == 0 and seat_block("3П", 37) == seat_block("3П", 36) == 8, \
    "plaskart side berths are numbered from the far end"
assert sits_together("3П", [35, 36, 37]) and not sits_together("3П", [4, 5])
assert sits_together("2Е", [3, 40]), "sitting cars have no compartments: one car is all we can tell"
assert sits_together("1Л", [1, 2, 3, 4]) and not sits_together("1Л", [1, 2, 7, 8]), "4 people in SV: two neighbouring compartments"

# ---- request budget: one pause for parallel 429s; repeated 429s double the pause; a normal answer resets it
b = eticket._Budget()
R = eticket.RESERVE_PATH
assert b.hit_429(R) == 30 and 29 < b.cooling(R) <= 30
assert b.hit_429(R) <= 30, "a second 429 from the same burst must not double the pause"
b.cooldown_until[R] = time.monotonic() - 1           # the pause just ended ...
assert b.hit_429(R) == 60                            # ... and the railway still says 429
b.cooldown_until[R] = time.monotonic() - 1
assert b.hit_429(R) == 120
b.ok(R)
b.cooldown_until[R] = time.monotonic() - 1
assert b.hit_429(R) == 30
try:
    b.take(R, priority=True)
    raise AssertionError("take() must refuse during a pause")
except eticket.RateLimited:
    pass

# ---- saving never crashes while another thread adds keys (it did with json.dump + indent)
store = Store()
stop = threading.Event()


def churn():                         # add and remove keys (the dict keeps changing size, but stays bounded)
    cars = store.state.setdefault("cars", {})
    cars.update({f"K|3П|{i}": {"carType": "ПЛАЦ", "service": "3П"} for i in range(2000)})   # old code: ~5% crashed
    i = 0
    while not stop.is_set():
        cars[f"X|3П|{i % 400}"] = {"carType": "ПЛАЦ"}
        cars.pop(f"X|3П|{(i + 200) % 400}", None)
        i += 1


t = threading.Thread(target=churn)
t.start()
try:
    for _ in range(100):
        store.save()
finally:
    stop.set()
    t.join()
store.state["cars"] = {}
from uzrailbot import paths  # noqa: E402
assert "\n" not in paths.state_path().read_text(encoding="utf-8"), "state must be encoded in one go (no indent)"


# ---- a seat the list shows but the railway won't give: one reserve, then wait for the list to change
class FakeLive:
    connected = True

    def stop(self):
        pass

    def seen(self, pred, since=0):
        ev = {"state": "ORDER_FAILED", "data": {"orderId": FakeClient.last}, "_t": time.time()}
        return ev if pred(ev) else None


class FakeClient:
    last = ""

    def __init__(self):
        self.budget, self.user_id, self.email, self.calls, self.reserves = eticket._Budget(), "u", "e", 0, 0

    def cars(self, date, frm, to, number):
        return [{"type": "ПЛАЦ", "tariff": 245140,
                 "cars": [{"number": "12", "schema": {"service": "3П"}, "places": ["25"]}]}]

    def reserve(self, payload):
        self.budget.take(R, priority=True)
        self.reserves += 1
        FakeClient.last = f"UO{self.reserves}"
        return FakeClient.last


class Notes:
    def __init__(self):
        self.seen = []

    def __getattr__(self, name):
        return lambda *a, **k: self.seen.append(name)


notes = Notes()
eng = Engine(store, notes)
eng.client, eng.live = FakeClient(), FakeLive()
t = store.upsert_trip({"from": {"code": "2900790", "name": "URGENCH"}, "to": {"code": "2900002", "name": "TASHKENT"},
                       "dates": ["2099-11-08"], "classes": ["3П"], "passengers": ["1"], "mode": "buy"})
person = {"friendId": 1, "firstname": "A", "lastname": "B", "birthDay": "01.01.1990", "doc": "X", "docType": "PASSPORT"}
hit = {"number": "056Ж", "cls": "3П", "price": 245140, "free": 1, "train": train}

got = eng._book_hit(t, "2099-11-08", hit, [person], fresh=False)
assert got == set() and eng.client.reserves == 1, f"expected 1 reserve, got {eng.client.reserves}"
assert eng._effective_free("2099-11-08", hit) == 0, "the next check must not book the same failed seat again"
assert eng._effective_free("2099-11-08", dict(hit, free=2)) == 2, "a change in the list books again"
assert "missed" in notes.seen

# ---- rate-limited: no false "missed", one alert, no reserve sent
notes.seen.clear()
eng.stuck.clear()
eng.bad_seats.clear()
eng.client.budget.hit_429(R)
eng.client.reserves = 0
eng._book_hit(t, "2099-11-08", hit, [person], fresh=False)
assert eng.client.reserves == 0 and "missed" not in notes.seen and notes.seen.count("problem") == 1, notes.seen

# ---- two trips with the same passenger never book them at the same time
eng.booking_pax.add("1")
assert eng._remaining(t) == [], "a passenger being booked by another trip must be skipped"
eng.booking_pax.clear()
assert eng._remaining(t) == ["1"]

# ---- together: a car where the party would sit in two compartments is skipped, and nothing is booked blind
def kupe(*cars):
    return [{"type": "КУПЕ", "tariff": 348550,
             "cars": [{"number": n, "schema": {"service": "2К"}, "places": p} for n, p in cars]}]


two = [dict(person, friendId=1), dict(person, friendId=2)]
rule = {"maxPrice": 0, "together": True}
assert eng._plan(kupe(("05", ["20", "28"])), "2К", rule, two) is None
assert eng._plan(kupe(("05", ["20", "28"]), ("07", ["9", "10", "30"])), "2К", rule, two)[:2] == \
    ({"number": "07", "carType": "КУПЕ", "service": "2К"}, [9, 10])
assert eng._plan(kupe(("05", ["20", "28"])), "2К", dict(rule, together=False), two)[1] == [20, 28], "switch off: a split still books"


class RangeClient(FakeClient):
    def __init__(self, places):
        super().__init__()
        self.places, self.ranges = places, []

    def cars(self, *a):
        return kupe(("05", self.places))

    def reserve(self, payload):
        self.ranges.append(payload["subItems"][0]["reserveSeatRequirements"]["seatsRange"])
        return super().reserve(payload)


tk = store.upsert_trip({"from": {"code": "2900790", "name": "URGENCH"}, "to": {"code": "2900002", "name": "TASHKENT"},
                        "dates": ["2099-11-08"], "classes": ["2К"], "passengers": ["1", "2"], "mode": "buy", "together": True})
store.state["cars"]["056Ж|2К|2099-11-08"] = {"05": {"carType": "КУПЕ", "service": "2К"}}     # a car the fan-out would use
hit2 = {"number": "056Ж", "cls": "2К", "price": 348550, "free": 2, "train": train}
eng.stuck.clear()
eng.bad_seats.clear()
eng.client = RangeClient(["20", "28"])
eng._book_hit(tk, "2099-11-08", hit2, two, fresh=True)
assert eng.client.ranges == [], f"seats in two compartments must not be booked, sent {eng.client.ranges}"
eng.client = RangeClient(["17", "18", "28"])
eng._book_hit(tk, "2099-11-08", hit2, two, fresh=True)
assert eng.client.ranges == ["17-18"], f"one exact booking inside the compartment, sent {eng.client.ranges}"
store.state["cars"].clear()


# ---- after a hold, the next passenger is not aimed at the seat we just took (the car lookup still lists it)
class HeldLive(FakeLive):
    def seen(self, pred, since=0):
        first = FakeClient.last == "UO1"
        ev = {"state": "PAYMENT_STARTED" if first else "ORDER_FAILED", "_t": time.time(),
              "data": {"orderId": FakeClient.last, "items": [{"tickets": [{"seatNumber": "025", "seatType": "Н"}]}] if first else []}}
        return ev if pred(ev) else None


eng.stuck.clear()
eng.bad_seats.clear()
eng.client, eng.live = FakeClient(), HeldLive()
eng.client.seconds_left = lambda oid: 700
eng._attach_pay_link = lambda hold, attempts=3: True
t2 = store.upsert_trip({"from": {"code": "2900790", "name": "URGENCH"}, "to": {"code": "2900002", "name": "TASHKENT"},
                        "dates": ["2099-11-08"], "classes": ["3П"], "passengers": ["1", "2"], "mode": "buy"})
got = eng._book_hit(t2, "2099-11-08", hit, two, fresh=False)
assert got == {"1"} and store.state["holds"]["UO1"]["seats"] == ["25"], got
assert eng.client.reserves == 1, f"the held seat was aimed at again: {eng.client.reserves} bookings sent"
store.state["holds"].clear()
del eng._attach_pay_link

# ---- pay links: a page the bank reports gone comes off the hold; two requests at once make one bank page
h = {"order": "UOP", "pay_url": "https://acq-invoice.hamkorbank.uz/?key=k&inv_type=4", "link_at": time.time() - 400}
real_dead, real_make = eticket.pay_link_dead, eticket.make_pay_link
eticket.pay_link_dead = lambda url: False
eng._check_pay_link(h)
assert h["pay_url"], "a link the bank still knows stays"
eticket.pay_link_dead = lambda url: True
eng._check_pay_link(h)
assert h["pay_url"] == "" and h["link_dead"], "a dead link must not stay on the Pay button"
made = []


def slow_link(client, live, oid, ok, bad):
    made.append(oid)
    time.sleep(0.05)
    return "P", "https://bank.example/?key=1"


eticket.make_pay_link = slow_link
both = [threading.Thread(target=eng._attach_pay_link, args=(h,)) for _ in range(2)]
[x.start() for x in both]
[x.join() for x in both]
assert made == ["UOP"] and h["pay_url"] == "https://bank.example/?key=1" and "link_dead" not in h, made
eticket.pay_link_dead, eticket.make_pay_link = real_dead, real_make


# ---- A+ (14 Dec): the railway refuses (409) a second booking for a passenger while one is pending, so there is
#      only ever one booking in flight: exact seats from the car lookup, else one blind booking on the likely car
class RuleRail(FakeClient):
    """seats: car -> free seats. blank_lookups: how many car lookups come back empty (the lookup lags new seats)."""
    def __init__(self, seats, blank_lookups=0):
        super().__init__()
        self.seats, self.blank, self.pending, self.sent, self.refused, self.decided = seats, blank_lookups, None, [], 0, {}

    def cars(self, *a):
        if self.blank:
            self.blank -= 1
            return []
        cars = [{"number": c, "schema": {"service": "3П"}, "places": [str(s) for s in p]} for c, p in self.seats.items() if p]
        return [{"type": "ПЛАЦ", "tariff": 245140, "cars": cars}] if cars else []

    def reserve(self, payload):
        item = payload["subItems"][0]
        car, rng, n = item["trainInfo"]["carNumber"], item["reserveSeatRequirements"]["seatsRange"], len(item["tickets"])
        self.sent.append((car, rng, n))
        if self.pending:
            self.refused += 1
            raise eticket.EticketError("reserve refused: this passenger already has an active booking", 409, "")
        lo, _, hi = rng.partition("-")
        free = sorted(s for s in self.seats.get(car, []) if int(lo) <= s <= int(hi))[:n]
        FakeClient.last = oid = f"UR{len(self.sent)}"
        self.pending, self.decided[oid] = oid, (free if len(free) == n else None)
        if self.decided[oid]:
            self.seats[car] = [s for s in self.seats[car] if s not in free]
        return oid

    def seconds_left(self, oid):
        return 700


class RuleLive(FakeLive):
    def __init__(self, rail):
        self.rail = rail

    def seen(self, pred, since=0):
        for oid, seats in self.rail.decided.items():
            data = {"orderId": oid, "items": [{"tickets": [{"seatNumber": str(s), "seatType": "Н"} for s in seats]}]} if seats else {"orderId": oid}
            ev = {"state": "PAYMENT_STARTED" if seats else "ORDER_FAILED", "data": data, "_t": time.time()}
            if pred(ev):
                if self.rail.pending == oid:
                    self.rail.pending = None
                return ev
        return None


def book(seats, people, fresh=True, blank_lookups=0, cached=("13",)):
    e = Engine(store, Notes())
    e.client = RuleRail({c: list(s) for c, s in seats.items()}, blank_lookups)
    e.live = RuleLive(e.client)
    e._attach_pay_link = lambda hold, attempts=3: True
    store.state["holds"].clear()
    store.state["cars"] = {f"056Ж|3П|2099-11-08": {c: {"carType": "ПЛАЦ", "service": "3П"} for c in cached}}
    tr = store.upsert_trip({"from": {"code": "2900790", "name": "URGENCH"}, "to": {"code": "2900002", "name": "TASHKENT"},
                            "dates": ["2099-11-08"], "classes": ["3П"], "passengers": [str(p["friendId"]) for p in people],
                            "mode": "buy"})
    got = e._book_hit(tr, "2099-11-08", dict(hit, free=sum(len(s) for s in seats.values())), people, fresh=fresh)
    e.stop()
    store.state["holds"].clear()
    return got, e.client.sent, e.client.refused


trio = [dict(person, friendId=i) for i in (1, 2, 3)]
got, sent, refused = book({"13": [], "12": [13]}, trio[:1])
assert got == {"1"} and sent == [("12", "13-13", 1)] and refused == 0, (got, sent, refused)   # the wrong blind guess is gone
got, sent, refused = book({"13": [5], "12": []}, trio[:1], blank_lookups=1)
assert got == {"1"} and sent == [("13", "1-99", 1)] and refused == 0, (got, sent, refused)    # lookup lags: one blind booking
got, sent, refused = book({"13": [], "12": [13]}, trio[:1], blank_lookups=1)
assert got == {"1"} and sent == [("13", "1-99", 1), ("12", "13-13", 1)] and refused == 0, (got, sent, refused)
got, sent, refused = book({"13": [5]}, trio[:1], fresh=False, blank_lookups=1)
assert sent[0][1] != "1-99", "no blind booking unless the seats just appeared"
got, sent, refused = book({"10": [7, 8], "12": [20]}, trio, fresh=False)     # 3 people, 2 seats in one car, 1 in another
assert got == {"1", "2", "3"} and sent == [("10", "7-8", 2), ("12", "20-20", 1)] and refused == 0, (got, sent, refused)
got, sent, refused = book({"10": [7, 8, 9]}, trio)                             # room for all: one booking
assert got == {"1", "2", "3"} and sent == [("10", "7-9", 3)] and refused == 0, (got, sent, refused)

eng.stop()
print("engine logic: all checks passed")


# ---- transfer: the new passenger takes the giver's place in the trip, but only once the old seat is released
import types  # noqa: E402
from uzrailbot import engine as engine_mod  # noqa: E402
engine_mod.time = types.SimpleNamespace(time=time.time, monotonic=time.monotonic, perf_counter=time.perf_counter,
                                        sleep=lambda s: None)   # no waiting


class XClient(FakeClient):
    def __init__(self, list_ok=True):
        super().__init__()
        self.list_ok, self.issued = list_ok, []

    def trains(self, *a):
        if not self.list_ok:
            raise eticket.EticketError("offline")
        return [train]

    def cancel(self, oid):
        return True

    def reserve(self, payload):
        self.issued.append(super().reserve(payload))
        return self.issued[-1]

    def cars(self, *a):
        return []


class XLive:                         # the railway refuses every re-booking (someone else got the seat)
    connected = True

    def __init__(self, client):
        self.client = client

    def seen(self, pred, since=0):
        for oid in ["UOX"] + self.client.issued:
            ev = {"state": "ORDER_FAILED", "data": {"orderId": oid}, "_t": time.time()}
            if pred(ev):
                return ev
        return None

    def wait_for(self, pred, timeout, since=0):
        return self.seen(pred, since)

    def stop(self):
        pass


def trip_after_transfer(passengers, frm, to, list_ok=True):
    e = Engine(store, Notes())
    tr = store.upsert_trip({"from": {"code": "2900790", "name": "URGENCH"}, "to": {"code": "2900002", "name": "TASHKENT"},
                            "dates": ["2099-11-08"], "classes": ["3П"], "passengers": passengers, "mode": "buy"})
    store.state["holds"]["UOX"] = {"order": "UOX", "trip": tr["id"], "date": "2099-11-08", "train": "056Ж", "cls": "3П",
                                   "car": "10", "car_info": {"carType": "ПЛАЦ", "service": "3П"}, "seats": ["12"],
                                   "passengers": [frm], "total": 245140}
    e.client = XClient(list_ok)
    e.live = XLive(e.client)
    e.friends = {p: dict(person, friendId=p) for p in ("A", "B", "C", "D")}
    e.passenger_list = lambda: [{"id": p, "name": p} for p in ("A", "B", "C", "D")]
    ok, _ = e.transfer_hold("UOX", frm, to)
    still_held = "UOX" in store.state["holds"]
    store.state["holds"].pop("UOX", None)
    e.stop()
    return store.trip(tr["id"])["passengers"], still_held


assert trip_after_transfer(["A"], "A", "B") == (["B"], False)
assert trip_after_transfer(["A", "C"], "A", "B") == (["B", "C"], False)
assert trip_after_transfer(["C", "A"], "A", "B") == (["C", "B"], False), "the new passenger keeps the giver's priority"
assert trip_after_transfer(["A"], "A", "B", list_ok=False) == (["A"], True), "stopped before the release: no trip edit"
print("transfer trip edit: all checks passed")


# ---- a transfer re-books one try at a time: never two pending for the same people (the railway refuses the 2nd)
class RuleXRail(RuleRail):
    def trains(self, *a):
        return [train]

    def cancel(self, oid):
        return True


class RuleXLive(RuleLive):
    def wait_for(self, pred, timeout, since=0):
        return self.seen(pred, since)


ex = Engine(store, Notes())
ex.client = RuleXRail({"10": []})
ex.live = RuleXLive(ex.client)
ex.friends = {p: dict(person, friendId=p) for p in ("A", "B")}
ex.passenger_list = lambda: [{"id": p, "name": p} for p in ("A", "B")]
tx = store.upsert_trip({"from": {"code": "2900790", "name": "URGENCH"}, "to": {"code": "2900002", "name": "TASHKENT"},
                        "dates": ["2099-11-08"], "classes": ["3П"], "passengers": ["A"], "mode": "buy"})
store.state["holds"]["UOX"] = {"order": "UOX", "trip": tx["id"], "date": "2099-11-08", "train": "056Ж", "cls": "3П",
                               "car": "10", "car_info": {"carType": "ПЛАЦ", "service": "3П"}, "seats": ["12"],
                               "passengers": ["A"], "total": 245140}
ok, _ = ex.transfer_hold("UOX", "A", "B")
assert not ok and ex.client.refused == 0 and len(ex.client.sent) >= 4, (ex.client.sent, ex.client.refused)
ex.stop()
print("transfer one at a time: all checks passed")


# ---- changing the railway account while the poller logs in: the live order events are never built on no client
class SlowClient:
    def __init__(self, email, password):
        self.email = email

    def ensure_login(self):
        time.sleep(0.3)                       # the poller is mid-login when the new account arrives

    def friends(self):
        return []


class SeenLive:
    made, connected = [], True

    def __init__(self, client, on_event=None):
        SeenLive.made.append(client)

    def start(self):
        pass

    def stop(self):
        pass


real_client, real_live = eticket.Client, eticket.Live
eticket.Client, eticket.Live = SlowClient, SeenLive
try:
    store.set_railway_login("old@example.com", "x")
    ea = Engine(store, Notes())
    ea._recover = lambda: None
    poll = threading.Thread(target=ea._ensure_client)
    poll.start()
    time.sleep(0.1)
    store.set_railway_login("new@example.com", "y")
    ea.account_changed()
    poll.join()
    assert None not in SeenLive.made, "live order events were built on no client"
    assert ea.client is None and ea.live is None, "the new account starts from a clean client"
    ea.stop()
finally:
    eticket.Client, eticket.Live = real_client, real_live
print("account change race: all checks passed")


# ---- v0.6.6 browser transport and secret/state hardening
from uzrailbot.recorder import scrub_secrets  # noqa: E402
from uzrailbot.recorder import SecretFilter  # noqa: E402
from types import SimpleNamespace  # noqa: E402

assert scrub_secrets("https://api.telegram.org/bot123456789:ABCdefGHIjklMNOpqrSTUvwxYZ/getUpdates") == \
       "https://api.telegram.org/bot<TOKEN>/getUpdates"
assert scrub_secrets("bot123456789:ABCdefGHIjklMNOpqrSTUvwxYZ/getUpdates") == \
       "bot<TOKEN>/getUpdates"

blocked_client = eticket.Client()
blocked_client._csrf_ready = True
blocked_calls = []
blocked_client.s.request = lambda *a, **k: (
    blocked_calls.append(1) or SimpleNamespace(status_code=403, content=b"blocked",
                                               text="Please reload the page",
                                               json=lambda: {"message": "Please reload the page"}))
try:
    blocked_client.request("POST", eticket.SEARCH_PATH, {})
    raise AssertionError("train search HTTP 403 must raise SearchBlocked")
except eticket.SearchBlocked as e:
    assert e.status == 403
assert len(blocked_calls) == 1, "blocked searches must not refresh CSRF and retry"

blocked_notes = Notes()
blocked_engine = Engine(store, blocked_notes)
blocked_engine.client = SimpleNamespace(
    trains=lambda *a: (_ for _ in ()).throw(eticket.SearchBlocked("blocked", 403, ""))
)
blocked_engine.inflight.add(("a", "b", "2099-11-08"))
blocked_engine._check(("a", "b", "2099-11-08"), [])
assert blocked_engine.search_blocked_until > time.monotonic()
assert blocked_notes.seen.count("problem") == 1
blocked_engine.client.trains = lambda *a: []
blocked_engine._check(("a", "b", "2099-11-08"), [])
assert blocked_engine.search_blocked_until == 0.0
assert "info" in blocked_notes.seen
blocked_engine.stop()

import io
import logging
secret_stream = io.StringIO()
secret_handler = logging.StreamHandler(secret_stream)
secret_handler.addFilter(SecretFilter())
logging.getLogger("filter-test.child").addHandler(secret_handler)
logging.getLogger("filter-test.child").propagate = False
try:
    raise RuntimeError("request failed for bot123456789:ABCdefGHIjklMNOpqrSTUvwxYZ")
except RuntimeError:
    logging.getLogger("filter-test.child").exception("failure: %s", "bot123456789:ABCdefGHIjklMNOpqrSTUvwxYZ")
assert "bot<TOKEN>" in secret_stream.getvalue()
assert "ABCdefGHIjklMNOpqrSTUvwxYZ" not in secret_stream.getvalue()
secret_handler.close()

probe = Engine(store, Notes())
probe.search_blocked_until = time.monotonic() + 900
assert probe.search_blocked_until > time.monotonic()
probe.store.state["holds"]["TEST-HOLD"] = {"trip": "watch"}
probe.unpaid_block_until = time.monotonic() + 720
assert probe.store.state["holds"] and probe.unpaid_block_until > time.monotonic()
probe._drop_hold("TEST-HOLD", "expired")
assert not probe.store.state["holds"]
assert probe.unpaid_block_until == 0.0
probe.stop()
print("browser transport and state hardening: all checks passed")
