import json
import socket
import threading
import time

def _pack(obj):
    b = json.dumps(obj).encode()
    return len(b).to_bytes(4, "big") + b

def _read_exact(s, n):
    buf = b""
    while len(buf) < n:
        c = s.recv(n - len(buf))
        if not c:
            raise ConnectionError
        buf += c
    return buf

def _read_msg(s):
    n = int.from_bytes(_read_exact(s, 4), "big")
    return json.loads(_read_exact(s, n))

class Host:
    def __init__(self, port, seed, level, name="Хост"):
        self.seed, self.level = seed, level
        self.lock = threading.Lock()
        self.players = {0: {"name": name, "x": 0.0, "y": 0.0, "angle": 0.0,
                            "running": False, "dead": False, "has_hanger": False}}
        self.conns = {}
        self.hits = set()
        self.next_slot = 1
        self.state = {}
        self.running = True
        self.srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.srv.bind(("", port))
        self.srv.listen(4)
        threading.Thread(target=self._accept, daemon=True).start()
        threading.Thread(target=self._tx, daemon=True).start()

    def _accept(self):
        while self.running:
            try:
                c, _ = self.srv.accept()
            except OSError:
                return
            try:
                hello = _read_msg(c)
                if hello.get("t") != "hello" or hello.get("ver") != 1:
                    c.close()
                    continue
                with self.lock:
                    slot = self.next_slot
                    self.next_slot += 1
                    self.players[slot] = {"name": hello.get("name", "игрок"),
                        "x": 0.0, "y": 0.0, "angle": 0.0,
                        "running": False, "dead": False, "has_hanger": False}
                c.settimeout(1.0)
                c.sendall(_pack({"t": "welcome", "seed": self.seed,
                                 "level": self.level, "slot": slot}))
                self.conns[slot] = c
                threading.Thread(target=self._rx, args=(slot, c), daemon=True).start()
            except Exception:
                try:
                    c.close()
                except Exception:
                    pass

    def _rx(self, slot, c):
        try:
            while self.running:
                m = _read_msg(c)
                if m.get("t") == "input":
                    d = m.get("d", {})
                    with self.lock:
                        p = self.players.get(slot)
                        if p:
                            p.update(d)
                    if d.get("hit"):
                        with self.lock:
                            self.hits.add(slot)
                elif m.get("t") == "bye":
                    break
        except Exception:
            pass
        finally:
            self._drop(slot)

    def _drop(self, slot):
        with self.lock:
            self.players.pop(slot, None)
            self.hits.discard(slot)
        c = self.conns.pop(slot, None)
        if c:
            try:
                c.close()
            except Exception:
                pass

    def _tx(self):
        period = 0.05
        while self.running:
            t0 = time.time()
            with self.lock:
                msg = {"t": "state", "seed": self.seed, "level": self.level,
                       "players": {k: dict(v) for k, v in self.players.items()}}
                msg.update(self.state)
            for slot, c in list(self.conns.items()):
                try:
                    c.sendall(_pack(msg))
                except Exception:
                    self._drop(slot)
            time.sleep(max(0.0, period - (time.time() - t0)))

    def set_state(self, d):
        with self.lock:
            self.state = d

    def pop_hits(self):
        with self.lock:
            h = list(self.hits)
            self.hits.clear()
            return h

    def get_players(self):
        with self.lock:
            return {k: dict(v) for k, v in self.players.items()}

    def close(self):
        self.running = False
        for c in self.conns.values():
            try:
                c.close()
            except Exception:
                pass
        try:
            self.srv.close()
        except Exception:
            pass

class Client:
    def __init__(self, ip, port, name="игрок"):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(8.0)
        self.sock.connect((ip, port))
        self.sock.sendall(_pack({"t": "hello", "name": name, "ver": 1}))
        w = _read_msg(self.sock)
        self.seed, self.level, self.slot = w["seed"], w["level"], w["slot"]
        self.lock = threading.Lock()
        self.state = None
        self.running = True
        self.sock.settimeout(None)
        threading.Thread(target=self._rx, daemon=True).start()

    def _rx(self):
        try:
            while self.running:
                m = _read_msg(self.sock)
                if m.get("t") == "state":
                    with self.lock:
                        self.state = m
        except Exception:
            pass

    def send_input(self, d):
        try:
            self.sock.sendall(_pack({"t": "input", "d": d}))
        except Exception:
            pass

    def get_state(self):
        with self.lock:
            return self.state