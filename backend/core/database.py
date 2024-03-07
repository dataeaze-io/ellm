import shutil
import os
import uuid
from typing import List, Dict, Tuple, Union, Optional
from pathlib import Path
import requests
from abc import ABC, abstractmethod

import psycopg2
from psycopg2 import OperationalError
from sqlmodel import SQLModel, Field, Column, create_engine, Session, JSON, text 
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.document_loaders import PyPDFLoader
from langchain_core.documents import Document

class DzTextDB(ABC):
    class DocText(SQLModel, table = True):
        id: str = Field(default = None, primary_key= True)
        text: str
        __table_args__ = {"extend_existing": True}

    class DocRelation(SQLModel, table = True):
        id:str = Field(default = None, primary_key = True)
        parent_id:str 
        __table_args__ = {"extend_existing": True}

    class DocMeta(SQLModel, table = True):
        id: str = Field(default= None, primary_key= True)
        meta: Dict = Field(default={}, sa_column=Column('meta', JSON))
        __table_args__ = {"extend_existing": True}

    @abstractmethod
    def execute_query():
        raise NotImplementedError



class CompliDataBase:
    # SQL Model classes
    class DocText(SQLModel, table = True):
        id: str = Field(default = None, primary_key= True)
        text: str
        __table_args__ = {"extend_existing": True}

    class DocRelation(SQLModel, table = True):
        id:str = Field(default = None, primary_key = True)
        parent_id:str 
        __table_args__ = {"extend_existing": True}

    class DocMeta(SQLModel, table = True):
        id: str = Field(default= None, primary_key= True)
        meta: Dict = Field(default={}, sa_column=Column('meta', JSON))
        __table_args__ = {"extend_existing": True}

    def __init__(
            self, 
            database_link: str = 'postgresql://atharvainamdar:atharvainamdar@localhost:5432/rbi',
            ):
         
        self.database_link = database_link

        # Create the engine to perform operations on database
        self.engine = create_engine(self.database_link)

        # Create all the tables that we have defined in the database
        SQLModel.metadata.create_all(self.engine)

    def execute_query(
            self,
            query: str = None
            ):
       with Session(self.engine) as session:
            result = session.exec(text(query))
            responses = result.fetchall()
            lis = []
            for i in responses:
                dic = dict(zip(result.keys(), i))
                lis.append(dic)
            try:
                session.commit()
            except Exception as e:
                print(e)
                session.rollback()
            return lis
       
    def get_metadata(
        self,
        id: str = None
        ) -> Dict[str, str]:
        query = f"""SELECT id, meta FROM docmeta WHERE id = '{id}'"""
        res = self.execute_query(query = query)
        return res[0]

    def get_text(
        self,
        id: str = None
        ) -> Dict[str, str]:
        query = f"""SELECT id, text FROM doctext WHERE id = '{id}'"""
        res = self.execute_query(query = query)
        return res[0]
    
    def get_parent(
        self,
        id: str = None
        ) -> Dict[str, str]:
        query = f"""SELECT id, parent_id FROM docrelation WHERE id = '{id}'"""
        res = self.execute_query(query = query)
        return res[0]
