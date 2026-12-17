from rdflib import Graph

graph = Graph()
graph.parse("data/plans.ttl", format="turtle")

query = """
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX : <http://www.semanticweb.org/rastenievodstvo.owl#>

SELECT ?ind ?br
WHERE {
    ?ind rdf:type/rdfs:subClassOf* :Сельскохозяйственная_культура .
    ?ind :требует_почву :Чернозем .
    ?ind :требует_климат :Умеренно_Континентальный .
    ?ind :относится_к_направлению ?br .
}
"""

rows = [
    {
        "ind": str(row.ind).split("#")[-1].replace("_", " "),
        "br": str(row.br).split("#")[-1].replace("_", " ")
    }
    for row in graph.query(query)
]

print(*rows, sep='\n')
