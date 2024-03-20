from abc import ABC, abstractmethod
from typing import Dict, NoReturn, Optional

from sqlmodel import JSON, Column, Field, Session, SQLModel, create_engine, text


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
        meta: Dict = Field(default={}, sa_column=Column("meta", JSON))
        __table_args__ = {"extend_existing": True}

    @abstractmethod
    def execute_query() -> NoReturn:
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
        meta: Dict = Field(default={}, sa_column=Column("meta", JSON))
        __table_args__ = {"extend_existing": True}

    def __init__(
            self,
            database_link: Optional[str] = None,
            ) -> None:

        self.database_link = database_link

        # Create the engine to perform operations on database
        self.engine = create_engine(self.database_link)

        # Create all the tables that we have defined in the database
        SQLModel.metadata.create_all(self.engine)

    def execute_query(
            self,
            query: Optional[str] = None,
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
            except Exception:
                session.rollback()
            return lis

    def get_metadata(
        self,
        id: Optional[str] = None,
        ) -> Dict[str, str]:
        query = f"""SELECT id, meta FROM docmeta WHERE id = '{id}'"""
        res = self.execute_query(query = query)
        return res[0]

    def get_text(
        self,
        id: Optional[str] = None,
        ) -> Dict[str, str]:
        query = f"""SELECT id, text FROM doctext WHERE id = '{id}'"""
        res = self.execute_query(query = query)
        return res[0]

    def get_parent(
        self,
        id: Optional[str] = None,
        ) -> Dict[str, str]:
        query = f"""SELECT id, parent_id FROM docrelation WHERE id = '{id}'"""
        res = self.execute_query(query = query)
        return res[0]
