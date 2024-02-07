from neo4j import GraphDatabase
from backend import config as cfg

neo4j_driver = GraphDatabase.driver(cfg.NEO4J_URI, auth=(cfg.NEO4J_USERNAME, cfg.NEO4J_PASSWORD))
print(neo4j_driver.session())
print(cfg.SERVICE.upper())