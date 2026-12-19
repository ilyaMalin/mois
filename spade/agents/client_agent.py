from spade.agent import Agent
from spade.behaviour import OneShotBehaviour
from spade.message import Message
from spade.template import Template
import json
import logging

logging.basicConfig(level=logging.INFO, filename="data/agents.log", format="%(asctime)s %(levelname)s %(message)s")


class ClientAgent(Agent):

    class RequestBehaviour(OneShotBehaviour):

        async def run(self):
            logging.info(f"Агент {self.agent.jid} подготавливает сообщение")
            request = Message(to="query@localhost")
            request.thread = "crop"
            request.set_metadata("performative", "request")
            request.set_metadata("ontology", "rastenievodstvo")
            request.set_metadata("protocol", "semantic-query")
            
            request.body = json.dumps(self.agent.param)
            logging.info(f"Агент {self.agent.jid} отправил запрос с параметрами {self.agent.param}")
            await self.send(request)

            answer = await self.receive(timeout=10)
            logging.info(f"Агент {self.agent.jid} получил ответ, соответсвующий параметрам {request.body}")
            if answer is None:
                self.exit_code = "timeout"
                logging.error(f"Агент {self.agent.jid}: exit_code = {self.exit_code}")
            else:
                self.exit_code = answer.get_metadata("performative")
                if self.exit_code == "refuse":
                    logging.error(f"Агент {self.agent.jid}: (exit_code = {self.exit_code}) {answer.body}")
                else:
                    logging.info(f"Агент {self.agent.jid}: (exit_code = {self.exit_code}) {answer.body}")

                print(answer.body)

        async def on_end(self):
            await self.agent.stop()


    def load_param(self, param):
        self.param = param
        logging.info(f"Агент {self.jid} 'принял' параметры {param}")


    async def setup(self):
        response = Template()
        response.thread = "crop"
        self.request = self.RequestBehaviour()
        self.add_behaviour(self.request, response)