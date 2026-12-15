
import socket
import re
import os
import json

# 1. Configuracao do servidor

host = "127.0.0.1"
porta = 12340
TOTAL_CLIENTES = 2

# 2. Ficheiros utilizados

ficheiro_historico = "historico.txt"
ficheiro_registos = "registos.txt"
ficheiro_estatisticas = "estatisticas.json"

# 3. Padroes de deteccao de dados pessoais

padroes = {
    "Email": r"\b[\w.-]+@[\w.-]+\.[a-zA-Z]{2,}\b",
    "Telefone": r"9[1236]\d{7}",
    "Endereco IP": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    "Data de nascimento": r"\b\d{2}/\d{2}/\d{4}\b",
    "Nome completo": r"\b[A-Z][a-z]+\s[A-Z][a-z]+\b"
}

# 4. Padroes de engenharia social

padroes_suspeitos = {
    "Palavra-passe": "palavra-passe",
    "Codigo": "codigo",
    "Urgencia": "urgente"
}

# 5. Estatisticas

estatisticas = {
    "Email": 0,
    "Telefone": 0,
    "Endereco IP": 0,
    "Data de nascimento": 0,
    "Nome completo": 0,
    "Mensagens bloqueadas": 0
}

if os.path.exists(ficheiro_estatisticas):
    with open(ficheiro_estatisticas, "r", encoding="utf-8") as ficheiro:
        estatisticas = json.load(ficheiro)

# 6. Criacao e configuracao do servidor

serverSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
serverSocket.bind((host, porta))
serverSocket.listen()

clientes = {}

print("Servidor iniciado!")
print(f"A aguardar {TOTAL_CLIENTES} clientes...\n")

# 7. Aceitar clientes e receber nomes

for numero in range(1, TOTAL_CLIENTES + 1):

    clientSocket, endereco = serverSocket.accept()

    dados = b""
    byte = clientSocket.recv(1)

    while byte != b"\n" and byte != b"":
        dados += byte
        byte = clientSocket.recv(1)

    nome = dados.decode("utf-8")
    clientes[nome] = clientSocket

    clientSocket.sendall(f"Estás ligado como {nome}.\n".encode("utf-8"))

    for outro_nome in clientes:
        if outro_nome != nome:
            clientes[outro_nome].sendall(f"{nome} entrou no chat.\n".encode("utf-8"))

    print(f"Cliente ligado: {nome}")

# 8. Envio do historico individual

for nome in clientes:

    historico = ""

    if os.path.exists(ficheiro_historico):

        with open(ficheiro_historico, "r", encoding="utf-8") as ficheiro:

            for linha in ficheiro:

                if linha.startswith(nome + ":"):
                    historico += linha

    if historico == "":
        historico = "Ainda nao existem mensagens."

    mensagem_inicial = (
        f"\nBem-vindo ao Chat!\n"
        f"Escreve 'exit' para sair.\n"
        f"Utiliza /lista para ver os clientes.\n"
        f"Utiliza /msg nome mensagem para enviar mensagem privada.\n"
        f"\n----- HISTORICO -----\n\n{historico}\n"
        f"FIM_HISTORICO\n"
    )

    clientes[nome].sendall(mensagem_inicial.encode("utf-8"))

# 9. Ciclo principal de comunicacao

while len(clientes) > 1:

    for nome in list(clientes):

        clientSocket = clientes[nome]
        clientSocket.sendall(b"VEZ\n")

        dados = b""
        byte = clientSocket.recv(1)

        while byte != b"\n" and byte != b"":
            dados += byte
            byte = clientSocket.recv(1)

        mensagem = dados.decode("utf-8").strip()

        # Verificar saida do cliente

        if byte == b"" or mensagem.lower() == "exit":

            clientSocket.close()
            del clientes[nome]
            print(f"Cliente {nome} saiu.")

            for outro in clientes.values():
                outro.sendall(f"{nome} saiu do chat.\n".encode("utf-8"))

        # Comando /lista

        elif mensagem == "/lista":
            clientSocket.sendall(f"Clientes ligados: {', '.join(clientes)}\n".encode("utf-8"))

        elif mensagem != "":

            destinatario = ""
            mensagem_valida = True

            # Comando /msg

            if mensagem.startswith("/msg "):

                partes = mensagem.split(" ", 2)

                if len(partes) < 3:
                    clientSocket.sendall(b"Utilizacao: /msg nome mensagem\n")
                    mensagem_valida = False

                else:
                    destinatario = partes[1]
                    mensagem = partes[2]

                    if destinatario not in clientes or destinatario == nome:
                        clientSocket.sendall(b"Destinatario invalido. Utiliza /lista.\n")
                        mensagem_valida = False

            # Deteccao de dados pessoais

            if mensagem_valida:

                dados_encontrados = []

                for tipo in padroes:
                    if re.search(padroes[tipo], mensagem):
                        dados_encontrados.append(tipo)

                # Bloqueio de mensagens com dados pessoais

                if dados_encontrados:

                    estatisticas["Mensagens bloqueadas"] += 1

                    for tipo in dados_encontrados:
                        estatisticas[tipo] += 1

                    resposta = f"Mensagem bloqueada! Dados detetados: {', '.join(dados_encontrados)}\n"
                    clientSocket.sendall(resposta.encode("utf-8"))

                    with open(ficheiro_registos, "a", encoding="utf-8") as ficheiro:
                        ficheiro.write(f"Mensagem bloqueada de {nome}: {', '.join(dados_encontrados)}\n")

                    print(f"Mensagem de {nome} bloqueada!")

                else:

                    # Deteccao de possivel engenharia social

                    suspeitas = []

                    for tipo in padroes_suspeitos:
                        if padroes_suspeitos[tipo] in mensagem.lower():
                            suspeitas.append(tipo)

                    if suspeitas:
                        with open(ficheiro_registos, "a", encoding="utf-8") as ficheiro:
                            ficheiro.write(f"Possivel engenharia social de {nome}: {', '.join(suspeitas)}\n")

                        print("Alerta de possivel engenharia social!")

                    # Envio de mensagens privadas ou publicas

                    if destinatario:
                        clientes[destinatario].sendall(
                            f"[Privada de {nome}] {mensagem}\n".encode("utf-8")
                        )

                    else:
                        with open(ficheiro_historico, "a", encoding="utf-8") as ficheiro:
                            ficheiro.write(f"{nome}: {mensagem}\n")

                        for outro_nome in clientes:
                            if outro_nome != nome:
                                clientes[outro_nome].sendall(
                                    f"{nome}: {mensagem}\n".encode("utf-8")
                                )

                        print(f"{nome}: {mensagem}")

                # Guardar estatisticas

                with open(ficheiro_estatisticas, "w", encoding="utf-8") as ficheiro:
                    json.dump(estatisticas, ficheiro, indent=4)

# 10. Encerramento do servidor

for cliente in clientes.values():
    cliente.close()

serverSocket.close()

print("Servidor encerrado.")