import json
import logging
import os
import asyncio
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


logging.basicConfig(level=logging.INFO, filename="data/agents.log", format="%(asctime)s %(levelname)s %(message)s")


async def run_client(resource, param, thread_id, timeout=10, query_jid=QUERY_JID):
    client = ClientAgent(f"{CLIENT_JID}/{resource}", CLIENT_PASSWORD)
    client.load_param(param, query_jid=query_jid, thread_id=thread_id, timeout=timeout)
    await client.start(auto_register=True)
    await client.request.join()
    return client.request.exit_code, client.request.result_body


async def main():
    logging.info("ТЕСТ 1 (timeout)")
    code_1, body_1 = await run_client(
        resource="test1",
        param={"soil": "Чернозем", "climate": "Умеренно_Континентальный", "begin": 50, "end": 160},
        thread_id="test-1-timeout",
        timeout=2,
        query_jid="nobody@localhost",
    )
    assert code_1 == "timeout", f"Тест 1 exit_code = {code_1}"

    query = QueryAgent(QUERY_JID, QUERY_PASSWORD)
    await query.start(auto_register=True)

    try:
        logging.info("ТЕСТ 2 (непустой, thread=test-2) и ТЕСТ 3 (пустой, thread=test-3)")

        (code_2, body_2), (code_3, body_3) = await asyncio.gather(
            run_client(
                resource="test2",
                param={"soil": "Чернозем", "climate": "Умеренно_Континентальный", "begin": 50, "end": 170},
                thread_id="test-2-non-empty",
                timeout=10,
            ),
            run_client(
                resource="test3",
                param={"soil": "Чернозем", "climate": "Умеренно_Континентальный", "begin": 10, "end": 40},
                thread_id="test-3-empty",
                timeout=10,
            ),
        )

        assert code_2 == "inform" and len(json.loads(body_2)) == 3, f"Тест 2 (exit_code = {code_2}) {body_2}"
        assert code_3 == "inform" and json.loads(body_3) == [], f"Тест 3 (exit_code = {code_3}) {body_3}"

        logging.info("ТЕСТ 4 (отсутствие end=)")
        code_4, body_4 = await run_client(
            resource="test4",
            param={"soil": "Чернозем", "climate": "Умеренно_Континентальный", "begin": 50},
            thread_id="test-4-missing-arg",
            timeout=10,
        )
        assert code_4 == "refuse", f"Тест 4 (exit_code = {code_4}) {body_4}"

        logging.info("ТЕСТ 5 (begin > end)")
        code_5, body_5 = await run_client(
            resource="test5",
            param={"soil": "Чернозем", "climate": "Умеренно_Континентальный", "begin": 170, "end": 50},
            thread_id="test-5-bad-range",
            timeout=10,
        )
        assert code_5 == "refuse", f"Тест 5 (exit_code = {code_5}) {body_5}"

        logging.info("ТЕСТ 6 (повторный запрос)")
        code_6, body_6 = await run_client(
            resource="test6",
            param={"soil": "Чернозем", "climate": "Умеренно_Континентальный", "begin": 50, "end": 170},
            thread_id="test-6-repeat",
            timeout=10,
        )
        assert code_6 == "inform" and body_6 == body_2, f"Тест 6 (exit_code = {code_6}) {body_6}"

    finally:
        await query.stop()


if __name__ == "__main__":
    spade.run(main(), embedded_xmpp_server=True)