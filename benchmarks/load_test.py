#!/usr/bin/env python3
"""Website load test: concurrent keep-alive clients, raw sockets.
Measures req/s, latency p50/p95, server CPU% and RSS during load.
Servers: Cargox old/new binaries, Go, Node, Python (same 2-page site;
Cargox site is the full generated premium site, others are bare)."""
import os, socket, statistics, subprocess, sys, threading, time

ML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "multilang")

def proc_stats(pid):
    with open(f"/proc/{pid}/stat") as f:
        parts = f.read().split()
    utime, stime = int(parts[13]), int(parts[14])
    with open(f"/proc/{pid}/status") as f:
        rss = [l for l in f if l.startswith("VmRSS")][0]
    return utime + stime, int(rss.split()[1]) // 1024  # ticks, MB

def client(n_req, results, idx):
    lat = []
    try:
        s = socket.create_connection(("127.0.0.1", 8080), timeout=10)
        buf = b""
        for _ in range(n_req):
            # servers without keep-alive close after each response:
            # reconnect so old/Python are measured fairly
            try:
                s.setblocking(False)
                peek = s.recv(1, socket.MSG_PEEK)
                if peek == b"":
                    raise IOError("closed")
            except BlockingIOError:
                pass
            except Exception:
                s = socket.create_connection(("127.0.0.1", 8080), timeout=10)
                buf = b""
            finally:
                s.setblocking(True)
            t = time.perf_counter()
            s.sendall(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
            while b"\r\n\r\n" not in buf:
                d = s.recv(65536)
                if not d: raise IOError("closed")
                buf += d
            head, buf = buf.split(b"\r\n\r\n", 1)
            length = 0
            for line in head.split(b"\r\n"):
                if line.lower().startswith(b"content-length:"):
                    length = int(line.split(b":")[1])
            while len(buf) < length:
                d = s.recv(65536)
                if not d: raise IOError("closed")
                buf += d
            buf = buf[length:]
            lat.append((time.perf_counter() - t) * 1000)
        s.close()
        results[idx] = lat
    except Exception as e:
        results[idx] = lat
        print("  client error:", e)

def load(cmd, clients, per_client, label):
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, cwd="/tmp")
    time.sleep(0.8)
    try:
        cpu0, _ = proc_stats(p.pid)
        results = [None] * clients
        threads = [threading.Thread(target=client,
                                     args=(per_client, results, i))
                   for i in range(clients)]
        t = time.perf_counter()
        for th in threads: th.start()
        for th in threads: th.join()
        dt = time.perf_counter() - t
        cpu1, rss = proc_stats(p.pid)
        lat = sorted(x for r in results if r for x in r)
        total = len(lat)
        cpu_pct = (cpu1 - cpu0) / os.sysconf("SC_CLK_TCK") / dt * 100
        print(f"{label}: {total} req, {total/dt:.0f} req/s, "
              f"p50 {lat[len(lat)//2]:.2f}ms p95 {lat[int(len(lat)*0.95)]:.2f}ms, "
              f"server CPU {cpu_pct:.0f}% of 1 core, RSS {rss} MB")
        return total / dt
    finally:
        p.terminate()
        try: p.wait(timeout=3)
        except Exception: p.kill()
        time.sleep(0.3)

if __name__ == "__main__":
    servers = [
        ("cargox-old", ["/tmp/ml_website_cargox"]),
        ("cargox-new", ["/tmp/ml_website_cargox2"]),
        ("go", ["/tmp/ml_website_go"]),
        ("node", ["node", os.path.join(ML, "website.js")]),
        ("python", ["python3", os.path.join(ML, "website.py")]),
    ]
    only = sys.argv[1] if len(sys.argv) > 1 else None
    for label, cmd in servers:
        if only and only not in label: continue
        print(f"== {label} ==")
        load(cmd, 1, 500, " light 1 client   ")
        load(cmd, 50, 200, " heavy 50 clients ")
