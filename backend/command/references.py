
from command.command import DZCommand
from flask import jsonify
import pandas as pd
import json
import config.config as cfg
# from neo4j import GraphDatabase


class References(DZCommand):

    def run(self, **kwargs):
        # context = kwargs["context"]
        graph_db = kwargs["graph_db"]
        session = kwargs["session"]
        context = session.get('context_document', None)

        result_json = {
        "circular": [],
        "referredDocuments": [],
        "relationship" : "refers to"
        }
        if context is None:
            return jsonify({"asstresponse": "Error: No context provided."})
        #return_references = f"For the circular {context} <br>"
        #context = fitz.open(pdf_path)
        # prompt = PromptTemplate(template=reference_template, input_variables=["text"])
        # llm_chain = LLMChain(llm=llm, prompt=prompt)
        # res = llm_chain.run(text = context)
        # selected_document = session.get('selected_document', None)
        # return f"Circular {selected_document} \n {res}" 
        #circular_name = session.get('context_document', None)
        cypher_query = f"""
        MATCH (c:Circulars {{normalized_name: '{context}'}})
        MATCH (c)-[:has_title]->(c_title)
        MATCH (c)-[r:refers_to]->(n)
        OPTIONAL MATCH (n)-[:has_title]->(n_title)
        RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName,
        n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName,
        r.explanation as Explanation, 
        n_title.subject AS ReferredSubject,labels(n) AS NodeLabels; """
        # with neo4j_driver.session() as neo_session:
        #     result = neo_session.run(cypher_query)
        #     data = result.data()
        print(type(graph_db), flush = True)
        data = graph_db.run_query(cypher_query)
        if len(data)>=1:
            for record in data:
                print("Node Label", record['NodeLabels'])
                # specific_part = record['specific_part'] if record['specific_part'] else "Specific part not provided"
                Explanation = record['Explanation'] if record['Explanation'] else "Explanation not provided"
                referred_subject = record['ReferredSubject'] if record['ReferredSubject'] else "No alternative title"
                current_document = {
                    "name": record["CircularName"],
                    "date": record["CurrDate"],
                    "norm_name": record["NormName"],
                    "CurrSubject": record['CircularSubject']
                }
                if record['Date'] is None:
                    #return_references += f"Referred document: {record['Name']}, Year: {record['Year']}, Specific part: {specific_part}, Explanation : {Explanation} <br> "
                    referred_document = {
                    "document": record["Name"],
                    "date": record["Year"],
                    "norm_name": record["ChangeNormName"],
                    # "specificPart": specific_part,
                    "explanation": Explanation,
                    "ReferredSubject": referred_subject,
                    "Nodelabel": record['NodeLabels']
                }
                    result_json["referredDocuments"].append(referred_document)
                elif record['Year'] is None:
                    #return_references += f"Referred document: {record['Name']}, Date: {record['Date']}, Specific part: {specific_part}, Explanation : {Explanation} <br> "
                    referred_document = {
                    "document": record["Name"],
                    "date": record["Date"],
                    "norm_name": record["ChangeNormName"],
                    # "specificPart": specific_part,
                    "explanation": Explanation,
                    "ReferredSubject": referred_subject,
                    "Nodelabel": record['NodeLabels']
                }
                    result_json["referredDocuments"].append(referred_document)
            result_json['circular'].append(current_document)
            return jsonify({"asstresponse": json.dumps(result_json)})
        
        else:
            return jsonify({"asstresponse": "No relationships for this document"})
        

