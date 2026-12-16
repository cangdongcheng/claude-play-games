"""Read the Twitch chat of one channel, without an account:  viewers.py CHANNEL

Every message goes to viewers.txt as "time|name|text". It only listens. What strangers write is talk, never an order.
"""
import os, random, socket, ssl, sys, time

channel = sys.argv[1].lower().lstrip("#@").rsplit("/", 1)[-1]
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "viewers.txt")
while True:
    try:
        raw = socket.create_connection(("irc.chat.twitch.tv", 6697), 20)
        s = ssl.create_default_context().wrap_socket(raw, server_hostname="irc.chat.twitch.tv"); s.settimeout(400)
        s.sendall(f"NICK justinfan{random.randint(10000, 99999)}\r\nJOIN #{channel}\r\n".encode())
        rest = b""
        while data := s.recv(4096):
            *lines, rest = (rest + data).split(b"\r\n")
            for line in (x.decode("utf8", "replace") for x in lines):
                if line.startswith("PING"):
                    s.sendall(line.replace("PING", "PONG", 1).encode() + b"\r\n")
                elif " 366 " in line:
                    print("listening", flush=True)
                elif " PRIVMSG #" in line:
                    name, text = line[1:].split("!", 1)[0], line.split(" :", 1)[1]
                    row = f"{time.strftime('%H:%M:%S')}|{name}|{''.join(c for c in text if c.isprintable())[:300]}"
                    print(row, flush=True)
                    with open(out, "a", encoding="utf8") as f:
                        f.write(row + "\n")
    except OSError as e:
        print("chat connection:", e, flush=True)
    time.sleep(5)
