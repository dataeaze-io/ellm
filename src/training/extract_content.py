from dynaconf import Dynaconf
from src.backend.core.database import CompliDataBase
import os
from sqlmodel import Session, select, SQLModel

class ContentExtractor:
    def __init__(self,
                 conf_file: str = "src/training/settings.toml",
                 secrets_file: str = "src/training/.secrets.toml"):
       
        """
        Initializes the ContentExtractor with a configuration file.
        
        Args:
            config_file (str): Path to the configuration file.
        """
        print("Configuration file:", conf_file, flush=True)
        print("Secrets file:", secrets_file, flush=True)
        self.conf_file =  os.path.realpath(conf_file)
        self.secrets_file = os.path.realpath(secrets_file)

        if not os.path.exists(self.conf_file):
            raise FileNotFoundError(f"Configuration file not found: {self.conf_file}")
        if not os.path.exists(self.secrets_file):
            raise FileNotFoundError(f"Secrets file not found: {self.secrets_file}")

        self.settings = Dynaconf(merge_enabled=True, 
                                 settings_files=[self.conf_file, self.secrets_file])
        
        print(dict(self.settings), flush=True)
        self.db = CompliDataBase(config=self.settings)

    def extract_content(self, content_id: str) -> dict:
        """
        Extracts content from the state database using the provided content ID.
        
        Args:
            content_id (str): The ID of the content to be extracted.
        
        Returns:
            dict: The extracted content.
        """

        res = self.db.execute_query(f"SELECT len(content) FROM doctext WHERE id = '{content_id}'")
        
        print(res, flush=True)
        pass # Placeholder for actual implementation
    
    
    def list_content_ids(self, limit: int = 10) -> list:
        """
        Lists content IDs from the database with an optional limit.
        Args:
            limit (int): The maximum number of content IDs to retrieve.
        """


        res = self.db.execute_query(f"SELECT id FROM doctext LIMIT {limit}")
        if not res:
            print("No content IDs found.", flush=True)
            return []
            print(f"Found {len(res)} content IDs:", flush=True)
        for row in res:
            print(row, flush=True)

        return res
    

    def fetch_content(self) -> None:
        """
        Fetches content from the database by content ID.
        
        Args:
            content_id (str): The ID of the content to fetch.
        
        Returns:
            dict: The fetched content.
        """
        with Session(self.db.engine) as session:
            table = self.db.DocText
            statement = select(table).limit(10)
            res = session.exec(statement).first()
            print(res.id, flush=True)
            print(len(res.text), flush=True)
            print(res.text, flush=True)
        

if __name__ == "__main__":
    # Example usage
    extractor = ContentExtractor()
    content_id = "example_content_id"
    content = extractor.extract_content(content_id)
    print(content)
