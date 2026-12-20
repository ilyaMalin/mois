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

    try:
        while True:
            print(
                "\n1. Найти культуры (почва, климат и диапазон вегетационного периода)",
                "0. Выход",
                sep="\n",
            )
            ch = input("Выбор: ").strip()

            if ch == "0":
                break
            if ch != "1":
                print("Введите 1 или 0.")
                continue

            soil = input("Почва: ")
            climate = input("Климат: ")

            try:
                begin = int(input("Начало: "))
                end = int(input("Конец: "))
            except ValueError:
                print("Ошибка: границы диапазона должны быть целыми числами.")
                continue

            param = {
                "soil": soil,
                "climate": climate,
                "begin": begin,
                "end": end,
            }

            client = ClientAgent(CLIENT_JID, CLIENT_PASSWORD)
            client.load_param(param, query_jid=QUERY_JID)
            await client.start(auto_register=True)
            await client.request.join()
    finally:
        await query.stop()


if __name__ == "__main__":
    spade.run(main(), embedded_xmpp_server=True)