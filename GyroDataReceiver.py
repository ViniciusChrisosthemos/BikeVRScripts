import socket

def main():
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("192.168.137.1", 5000))

    while True:
        data, addr = sock.recvfrom(1024)
        print("Recebido:", data.decode(), "de", addr)

if __name__ == '__main__':
    main()