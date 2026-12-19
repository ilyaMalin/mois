import os
import spade
from dotenv import load_dotenv
from agents.query_agent import QueryAgent
from agents.client_agent import ClientAgent

load_dotenv()

QUERY_JID = os.getenv("QUERY_JID")
QUERY_PASSWORD = os.getenv("QUERY_PASSWORD")
CLIENT_JID = os.getenv("CLIENT_JID")
CLIENT_PASSWORD = os.getenv("CLIENT_PASSWORD")

if not all([QUERY_JID, QUERY_PASSWORD, CLIENT_JID, CLIENT_PASSWORD]):
    raise RuntimeError("Не заданы JID или пароли агентов")

async def main():
    query = QueryAgent(QUERY_JID, QUERY_PASSWORD)
    await query.start(auto_register=True)

    while True:
        client = ClientAgent(CLIENT_JID, CLIENT_PASSWORD)

        print("\n1. Культуры и их направления по Почве и Климату",
            "2. Культуры по вегетационному периоду",
            "0. Выход", sep="\n",)

        ch = input("Выбор: ")

        try:
            ch_int = int(ch)
            if ch_int == 1:
                soil = input("Почва: ")
                climate = input("Климат: ")
                param = {"type": 1, "soil": soil, "climate": climate}
            elif ch_int == 2:
                begin = int(input("Начало: "))
                end = int(input("Конец: "))
                param = {"type": 2, "begin": begin, "end": end}
            elif ch_int == 0:
                break

        except ValueError:
            print("Нужно ввести целое число")
            return

        client.load_param(param)
        await client.start(auto_register=True)
        await client.request.join()
    await query.stop()

if __name__ == "__main__":
    spade.run(main(), embedded_xmpp_server=True)