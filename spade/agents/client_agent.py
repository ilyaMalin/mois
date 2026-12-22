import json
import logging
from spade.agent import Agent
from spade.behaviour import OneShotBehaviour
from spade.message import Message
from spade.template import Template

logging.basicConfig(level=logging.INFO, filename="data/agents.log", format="%(asctime)s %(levelname)s %(message)s")


class ClientAgent(Agent):
    class RequestBehaviour(OneShotBehaviour):
        async def run(self):
            logging.info(f"Агент {self.agent.jid} [thread={self.agent.thread_id}] подготавливает сообщение")
            request = Message(to=self.agent.query_jid)
            request.thread = self.agent.thread_id
            request.set_metadata("performative", "request")
            request.set_metadata("ontology", "rastenievodstvo")
            request.set_metadata("protocol", "semantic-query")
            request.set_metadata("content-type", "application/json")
            request.body = json.dumps(self.agent.param, ensure_ascii=False)

            logging.info(f"Агент {self.agent.jid} [thread={self.agent.thread_id}] отправил запрос с параметрами {self.agent.param}")
            await self.send(request)

            answer = await self.receive(timeout=self.agent.timeout)
            logging.info(f"Агент {self.agent.jid} [thread={self.agent.thread_id}] получил ответ, соответствующий параметрам {request.body}")
            if answer is None:
                self.exit_code = "timeout"
                self.result_body = None
                logging.error(f"Агент {self.agent.jid} [thread={self.agent.thread_id}]: exit_code = {self.exit_code}")
            else:
                self.exit_code = answer.get_metadata("performative")
                self.result_body = answer.body
                if self.exit_code in ("refuse", "failure"):
                    logging.error(f"Агент {self.agent.jid} [thread={self.agent.thread_id}]: (exit_code = {self.exit_code}) {answer.body}")
                else:
                    logging.info(f"Агент {self.agent.jid} [thread={self.agent.thread_id}]: (exit_code = {self.exit_code}) {answer.body}")

                print(f"[{self.agent.thread_id}] {answer.body}")

        async def on_end(self):
            await self.agent.stop()

    def load_param(self, param, query_jid, thread_id="crop", timeout=10):
        self.param = param
        self.query_jid = query_jid
        self.thread_id = thread_id
        self.timeout = timeout
        logging.info(f"Агент {self.jid} [thread={self.thread_id}] принял параметры {param}")

    async def setup(self):
        response = Template()
        response.sender = self.query_jid
        response.thread = self.thread_id
        response.set_metadata("ontology", "rastenievodstvo")
        response.set_metadata("protocol", "semantic-query")
        self.request = self.RequestBehaviour()
        self.add_behaviour(self.request, response)