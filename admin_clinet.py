import socket
import sys

ADMIN_HOST = "127.0.0.1"
ADMIN_PORT = 5600


def send_admin(command):
    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.settimeout(3)
        client.connect((ADMIN_HOST, ADMIN_PORT))
        client.sendall(command.encode())
        reply = client.recv(1024).decode()
        client.close()
        return reply
    except (ConnectionRefusedError, socket.timeout, OSError):
        return "error: admin server not reachable"


if __name__ == "__main__":
    print("Server said:", send_admin(" ".join(sys.argv[1:])))