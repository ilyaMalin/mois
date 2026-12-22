import spade
from spade.agent import Agent
from spade.behaviour import CyclicBehaviour
from spade.message import Message
from spade.template import Template
import json
from rdflib import Graph, Namespace, Literal
import logging


logging.basicConfig(level=logging.INFO, filename="data/agents.log", format="%(asctime)s %(levelname)s %(message)s")


NR = Namespace("http://www.semanticweb.org/rastenievodstvo.owl#")

query1 = """
PREFIX : <http://www.semanticweb.org/rastenievodstvo.owl#>
SELECT ?individual ?branch
WHERE {
    ?individual rdf:type/rdfs:subClassOf* :Сельскохозяйственная_культура.
    ?individual :требует_почву ?soil.
    ?individual :требует_климат ?climate.
    ?individual :относится_к_направлению ?branch.
}
"""

query2 = """
PREFIX : <http://www.semanticweb.org/rastenievodstvo.owl#>
SELECT ?individual ?period
WHERE {
    ?individual rdf:type/rdfs:subClassOf* :Сельскохозяйственная_культура.
    ?individual :вегетационный_период_дней ?period.
    FILTER(?period >= ?begin && ?period <= ?end).
}
"""


class QueryAgent(Agent):

    class SearchBehaviour(CyclicBehaviour):

        async def run(self):
            logging.info(f"Агент {self.agent.jid} проверяет сообщения")
            msg = await self.receive(timeout=1)
            if msg is None:
                logging.info(f"Агент {self.agent.jid} не нашёл сообщение")
                return

            logging.info(f"Агент {self.agent.jid} получил сообщение [thread={msg.thread}] и готовит ответ")
            answer_msg = msg.make_reply()
            answer_msg.thread = msg.thread

            try:
                logging.info(f"Агент {self.agent.jid} обрабатывает запрос [thread={msg.thread}]...")
                request = json.loads(msg.body)

                soil = str(request["soil"])
                climate = str(request["climate"])
                if soil == "" or climate == "":
                    raise ValueError("Пустое выражение")

                begin = int(request["begin"])
                end = int(request["end"])
                if begin < 0 or begin > end:
                    raise ValueError("Некорректный диапазон")

                rows_1 = self.agent.graph.query(
                    query1, initBindings={"soil": NR[soil], "climate": NR[climate]}
                )
                crops_by_env = {str(r.individual): str(r.branch) for r in rows_1}

                rows_2 = self.agent.graph.query(
                    query2, initBindings={"begin": Literal(begin), "end": Literal(end)}
                )
                crops_by_period = {str(r.individual): int(r.period) for r in rows_2}

                result = [
                    {
                        "crop": crop,
                        "branch": crops_by_env[crop],
                        "vegetation period": crops_by_period[crop],
                    }
                    for crop in sorted(set(crops_by_env) & set(crops_by_period))
                ]

                answer_msg.set_metadata("performative", "inform")
                answer_msg.set_metadata("ontology", "rastenievodstvo")
                answer_msg.set_metadata("protocol", "semantic-query")
                answer_msg.set_metadata("content-type", "application/json")
                answer_msg.body = json.dumps(result, ensure_ascii=False)
                logging.info(f"Агент {self.agent.jid} отправляет ответ [thread={msg.thread}] на запрос с параметрами {msg.body}")

            except (ValueError, KeyError, json.JSONDecodeError) as error:
                answer_msg.set_metadata("performative", "refuse")
                answer_msg.set_metadata("ontology", "rastenievodstvo")
                answer_msg.set_metadata("protocol", "semantic-query")
                answer_msg.body = json.dumps({"error": str(error)}, ensure_ascii=False)
                logging.error(f"Агент {self.agent.jid} [thread={msg.thread}] (performative = {answer_msg.get_metadata('performative')}): {error}")

            except Exception:
                answer_msg.set_metadata("performative", "failure")
                answer_msg.set_metadata("ontology", "rastenievodstvo")
                answer_msg.set_metadata("protocol", "semantic-query")
                answer_msg.body = '{"error":"internal-error"}'
                logging.exception(f"Агент {self.agent.jid} [thread={msg.thread}] (performative = {answer_msg.get_metadata('performative')}) ошибка обработки")

            await self.send(answer_msg)

    async def setup(self):
        self.graph = Graph()
        self.graph.parse("data/plans.ttl", format="turtle")
        template = Template()
        template.set_metadata("performative", "request")
        template.set_metadata("ontology", "rastenievodstvo")
        template.set_metadata("protocol", "semantic-query")
        self.add_behaviour(self.SearchBehaviour(), template)