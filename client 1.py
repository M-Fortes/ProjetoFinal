import socket

# Configuracao do cliente

host = "127.0.0.1"
porta = 12340

# Criar socket

clientSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

clientSocket.connect((host, porta))

print("Ligado ao servidor!\n")

# Introduzir nome

nome = input("Introduz o teu nome: ")

clientSocket.sendall((nome + "\n").encode("utf-8"))

# Receber mensagens iniciais e historico

while True:

    dados = b""
    byte = clientSocket.recv(1)

    while byte != b"\n" and byte != b"":
        dados += byte
        byte = clientSocket.recv(1)

    if byte == b"":
        break

    mensagem = dados.decode("utf-8")

    if mensagem == "FIM_HISTORICO":
        break

    print(mensagem)

# Comunicacao com o servidor

while True:

    dados = b""
    byte = clientSocket.recv(1)

    while byte != b"\n" and byte != b"":
        dados += byte
        byte = clientSocket.recv(1)

    if byte == b"":
        break

    mensagem = dados.decode("utf-8")

    # Verificar se chegou a vez do cliente

    if mensagem == "VEZ":

        texto = input("Tu: ")

        clientSocket.sendall((texto + "\n").encode("utf-8"))

        if texto.lower() == "exit":
            break

    else:

        print(mensagem)

clientSocket.close()

print("\nConexao fechada.")