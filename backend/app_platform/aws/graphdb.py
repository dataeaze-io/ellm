from backend.core.graphdb import AbstractGraphDB
from backend.core.mixin_text_connection import MixinTestConnection
from neo4j import GraphDatabase

class DzNeptuneDB(AbstractGraphDB,MixinTestConnection):
    
    def __init__(self, config,url):

        platform_name  = config['PLATFORM']
        
        bolt_url=  "bolt://" + url + ":8182"
        username=config['GRAPH']['USERNAME']
        password=config[platform_name]['NEO4J_PASSWORD']
        
        self.driver = GraphDatabase.driver(bolt_url, auth=(username, password), encrypted=True)
        # self.driver.verify_connectivity()
        
        # super().__init__(url=url,username=username,password=password)
 
    def run_query(self,query):
        try:
            # print("GraphDB Query: ", query, flush=True)
            eager_rec = self.driver.execute_query(query)
            res = [dict(r) for r in eager_rec.records]  
            # print("GraphDB Response: ", res, flush=True)
            return res
        except Exception as e:
            print("GraphDB Error: ", e)
            
    def test_connection(self):

        try:
            with self.driver.session() as session:
                session.run("MATCH (n) RETURN COUNT(n) AS count")
            print("Connection to Neptune DB is successful.")
            return True
        except Exception as e:
            print('Execution region and Neptune DB instance running region must be same.')
            print("Connection failed:Please check your config file credentials", e)
            return False
            