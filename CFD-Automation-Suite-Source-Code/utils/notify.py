"""
Phone notifications through ntfy.

ntfy is a free push service: the app sends an HTTPS POST to
<server>/<topic>, and every phone subscribed to that topic in the ntfy app
gets a notification. No account or key is needed. Anyone who knows the topic
name can read the messages, so use a long random one.

Simulation code calls one function at each milestone:

    from utils import notify
    notify.event("ramp1", f"{s.name}: ramp 1 complete")

Sending happens on a background thread and never raises, so a dead network
can slow nothing down and cannot fail a simulation.

The GUI calls configure() at startup and whenever Settings are saved. This
module has no Qt dependency so the simulation threads can use it freely.
"""
import json
import logging
import threading
import urllib.request

log = logging.getLogger(__name__)

# Event key -> (label shown in Settings, ntfy tags, priority 1 to 5).
# Tags become emoji in the ntfy app.
EVENTS = {
    "queue_started":  ("Queue started",          "arrow_forward",     3),
    "surface_mesh":   ("Surface mesh complete",  "triangular_ruler",  2),
    "volume_mesh":    ("Volume mesh complete",   "package",           2),
    "solve_started":  ("Solving started",        "hourglass",         3),
    "ramp1":          ("Ramp 1 complete",        "one",               2),
    "ramp2":          ("Ramp 2 complete",        "two",               2),
    "ramp3":          ("Ramp 3 complete",        "three",             2),
    "job_finished":   ("Job finished, results",  "checkered_flag",    4),
    "job_failed":     ("Job failed",             "rotating_light",    5),
}

DEFAULT_SERVER = "https://ntfy.sh"

_config = {
    "enabled": False,
    "server":  DEFAULT_SERVER,
    "topic":   "",
    "events":  set(EVENTS),
}
_lock = threading.Lock()


def configure(enabled: bool, topic: str, server: str = DEFAULT_SERVER,
              events=None) -> None:
    """Set where notifications go and which events send one."""
    with _lock:
        _config["enabled"] = bool(enabled)
        _config["topic"] = (topic or "").strip().strip("/")
        _config["server"] = (server or DEFAULT_SERVER).strip().rstrip("/")
        _config["events"] = set(EVENTS if events is None else events)


def event(key: str, message: str) -> None:
    """Send the notification for one milestone, if that event is switched on."""
    with _lock:
        if not _config["enabled"] or key not in _config["events"]:
            return
    label, tags, priority = EVENTS.get(key, (key, "", 3))
    send(label, message, tags=tags, priority=priority)


def send(title: str, message: str, tags: str = "", priority: int = 3,
         wait: bool = False):
    """
    POST one notification. Runs in the background unless wait=True, which
    the Settings "Send test" button uses so it can report the result.
    Returns (ok, detail) when waiting, otherwise None.
    """
    with _lock:
        server, topic = _config["server"], _config["topic"]
    if not topic:
        return (False, "No topic set") if wait else None

    def _post():
        # JSON publishing keeps the title and message as UTF-8, which the
        # header form does not.
        body = json.dumps({
            "topic":    topic,
            "title":    f"Ram Racing CFD: {title}",
            "message":  message,
            "tags":     [t for t in tags.split(",") if t],
            "priority": int(priority),
        }).encode("utf-8")
        request = urllib.request.Request(
            server, data=body, method="POST",
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return True, f"HTTP {response.status}"
        except Exception as exc:
            log.warning(f"Notification not sent ({title}): {exc}")
            return False, str(exc)

    if wait:
        return _post()
    threading.Thread(target=_post, daemon=True, name="ntfy").start()
    return None


def results_summary(results: dict) -> str:
    """One line of headline numbers for the Finished notification."""
    if not results:
        return ""
    parts = []
    for key, fmt in (("SCz", "SCz {:.3f}"), ("SCx", "SCx {:.3f}"),
                     ("ld_ratio", "L/D {:.2f}"),
                     ("cop_pct", "balance {:.1f}% fwd"),
                     ("fz", "Fz {:.0f} N")):
        value = results.get(key)
        if isinstance(value, (int, float)):
            parts.append(fmt.format(value))
    return ", ".join(parts)