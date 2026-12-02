import socket

SERVICES = ["bridge", "camera"]

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("127.0.0.1", 5600))
server.listen()
print("Server waiting...")

while True:
    conn, addr = server.accept()
    data = conn.recv(1024).decode().strip()
    print("Got:", data)

    if data == "status":
        reply = "ok: ROV is running"
    elif data == "power_off":
        print("SIMULATED: power off")
        reply = "ok: powering off (simulated)"
    elif data == "reboot":
        print("SIMULATED: reboot")
        reply = "ok: rebooting (simulated)"
    elif data.startswith("restart_service "):
        name = data.split(" ", 1)[1]
        if name in SERVICES:
            print("SIMULATED: restart", name)
            reply = "ok: restarted " + name + " (simulated)"
        else:
            reply = "error: service not allowed"
    else:
        reply = "error: unknown command"

    conn.sendall(reply.encode())
    conn.close()