import importlib
from tqdm import tqdm
import pandas as pd
import asyncio
import os

from sqlmodel import Session, select

from src.backend.non_functional_block.data_pipeline.core.datascraper_utils import handle_gracefully, generate_pdf_id_from_url,\
      download_pdf_from_url, download_pdf_from_html_text, generate_id_from_html_text

from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

class DataPullManager():
    def __init__(self,config:dict, textdb, doc_type, link):
        self.config = config
        self.textdb = textdb
        self.doc_type = doc_type
        self.link = link
        results = self.textdb.execute_query("SELECT id FROM docmeta where meta->>'doc_type' = 'document'")
        self.textdb_doc_ids = [i['id'] for i in results]
        
    @trace_datapipeline(phase="data_scrapping")
    def get_scraper(self)->object:
        try:
            full_import_path = f"src.backend.non_functional_block.data_pipeline.regulators.{self.config['REGULATOR'].lower()}.{self.config['REGULATOR'].lower()}_data_scraper"
            
            scraper_class_name = f"{self.config['REGULATOR'].capitalize()}DataScraper"
            scraper_class = getattr\
                (importlib.import_module(full_import_path), scraper_class_name)
            # print(scraper_class)
            return scraper_class(config=self.config, doc_type=self.doc_type, link=self.link)
        except Exception as e:
            logger.bind(phase="data_scrapping").error(f"Failed to get scraper for {self.config['REGULATOR']}: {e}")
            handle_gracefully(e)
            return False



    @trace_datapipeline(phase="data_scrapping")
    def generate_id_and_download_pdf(self,df_to_process,connector, metadata_column):
        try:
            logger.bind(phase="data_scrapping").info("In Data Pull Manager generate_id_and_download_pdf method")
            pdf_folder_path = connector.get_destination_pdf_folder_path()
            logger.bind(phase="data_scrapping").info(f"Dataframe to process {df_to_process}")
            logger.bind(phase="data_scrapping").info(f"Dataframe shape {df_to_process.shape}")
            # Initialize CSV path and check if it exists
            csv_path = connector.get_csv_file_path()
            if connector.path_exists(csv_path):
                df_existing = connector.read_csv()
                # id_list = df_existing['id'].tolist()
            else:
                # Initialize an empty DataFrame with column names
                columns = metadata_column.append('id')#['short_description', 'titles', 'circular_number', 'date','pdf_link','html_link',"id"]
                df_existing = pd.DataFrame(columns=columns)
            for i in tqdm(range(len(df_to_process)), desc="Updating new data in csv"): 
                doc_id = None
                df_row = df_to_process.iloc[i:i+1].reset_index(drop=True)
                df_row_dict = df_row.to_dict(orient='records')[0] 
                pdf_link = df_row_dict.get('pdf_link', None)
                logger.bind(phase="data_scrapping").info(f"DF Row to process {df_row_dict}")
                regulator = df_row_dict.get('regulator', 'Not Available')
                if pd.isna(pdf_link) or pdf_link is None or pdf_link.strip()=='':
                    invalid_doc = self.textdb.RegDocMeta(**dict(meta=df_row_dict, invalid_reason=str("PDF Link is Not Available."), regulator=regulator,is_invalid=True))
                    with Session(self.textdb.engine) as session:
                        self.__commit_session(session=session,data=invalid_doc) 
                elif pdf_link.endswith('.pdf') or pdf_link.endswith('.PDF') or pdf_link.endswith('download=true') or  '/documents/d/rbi/' in pdf_link or 'cdnbbsr.s3waas.gov.in' in pdf_link:
                    try:                        
                        doc_id_response = generate_pdf_id_from_url(pdf_link)
                        # Handle both single value and tuple return types
                        if isinstance(doc_id_response, tuple):
                            doc_id = doc_id_response[0]
                            if doc_id is None:
                                raise ValueError(doc_id_response[1] if len(doc_id_response) > 1 else "Failed to generate doc_id")
                        else:
                            doc_id = doc_id_response
                            if doc_id is None:
                                raise ValueError("Failed to generate doc_id from PDF URL")
                        
                        if doc_id in self.textdb_doc_ids:
                            logger.bind(phase="data_scrapping").info(f"Document with doc_id {doc_id} already exists in textdb, skipping download.")
                            df_row.loc[:, 'id'] = doc_id
                            continue
                        result = self.__get_doc_by_id(doc_id=doc_id)
                        if result:
                            logger.bind(phase="data_scrapping").info(f"Document with doc_id {doc_id} already exists in database, skipping download.")
                            df_row.loc[:, 'id'] = doc_id
                            continue
                        else:
                            logger.bind(phase="data_scrapping").info(f"PDF Link {pdf_link} and doc_id {doc_id}")
                            df_row.loc[:, 'id'] = doc_id

                            pdf_save_location = self.config[self.config["DESTINATION_TYPE"]]["DESTINATION_FOLDER_PATH"]+ "/"+self.config[self.config["DESTINATION_TYPE"]]["PDF_FOLDER_NAME"]+"/"+ f"{doc_id}.pdf"
                            result = download_pdf_from_url(pdf_link, pdf_save_location, connector)
                            logger.bind(phase="data_scrapping").info(f"PDF saved at {pdf_save_location} with result {result} and doc_id {doc_id}")
                            # Handle download result safely
                            if isinstance(result, tuple) and len(result) > 0 and not result[0]:
                                invalid_doc = self.textdb.RegDocMeta(**dict(id=doc_id ,meta=df_row_dict, invalid_reason=str(result[1]) if len(result) > 1 else "Download failed", regulator=regulator,is_invalid=True))
                                with Session(self.textdb.engine) as session:
                                    self.__commit_session(session=session,data=invalid_doc)
                            valid_doc = self.textdb.RegDocMeta(**dict(id=doc_id,meta=df_row_dict, regulator=regulator,is_invalid=False))
                            with Session(self.textdb.engine) as session:
                                self.__commit_session(session=session,data=valid_doc)
                    except Exception as e:
                        invalid_doc = self.textdb.RegDocMeta(**dict(meta=df_row_dict, invalid_reason=str(e), regulator=regulator,is_invalid=True))
                        with Session(self.textdb.engine) as session:
                            self.__commit_session(session=session,data=invalid_doc)
                        logger.bind(phase="data_scrapping").error(f"Error while downloading PDF {pdf_link}: {e}")
                        import traceback
                        traceback.print_exc()

                elif pdf_link.endswith('.html') or pdf_link.endswith('.HTML'):
                    try:
                        logger.bind(phase="data_scrapping").info(f"Processing HTML link {pdf_link} for doc_id {doc_id}")
                        doc_id_response = asyncio.run(generate_id_from_html_text(pdf_link, self.config))
                        logger.bind(phase="data_scrapping").info(f"Generated doc_id_response {doc_id_response} for HTML link {pdf_link}")
                        doc_id= doc_id_response[0]
                        if doc_id is None:
                            raise ValueError(doc_id_response[1])
                        if doc_id in self.textdb_doc_ids:
                            df_row.loc[:, 'id'] = doc_id
                            continue
                        if self.__get_doc_by_id(doc_id=doc_id):
                            df_row.loc[:, 'id'] = doc_id
                            continue
                        else:
                            valid_doc = self.textdb.RegDocMeta(**dict(id=doc_id,meta=df_row_dict, regulator=regulator,is_invalid=False))
                            with Session(self.textdb.engine) as session:
                                self.__commit_session(session=session,data=valid_doc)
                        df_row.loc[:, 'id'] = doc_id

                        pdf_save_location = os.path.join(pdf_folder_path, f"{doc_id}.pdf")
                        logger.bind(phase="data_scrapping").info(f"PDF save location {pdf_save_location} for HTML link {pdf_link}")
                        asyncio.run(download_pdf_from_html_text(pdf_link, pdf_save_location))
                    except Exception as e:
                        invalid_doc = self.textdb.RegDocMeta(**dict(meta=df_row_dict, invalid_reason=str(e), regulator=regulator,is_invalid=True))
                        with Session(self.textdb.engine) as session:
                            self.__commit_session(session=session,data=invalid_doc)
                        logger.bind(phase="data_scrapping").error(f"Error while downloading HTML {pdf_link}: {e}")
                        
                else:
                    invalid_doc = self.textdb.RegDocMeta(**dict(meta=df_row_dict, invalid_reason=str("Invalid PDF Link."), regulator=regulator,is_invalid=True))
                    with Session(self.textdb.engine) as session:
                        self.__commit_session(session=session,data=invalid_doc)
                    logger.bind(phase="data_scrapping").error(f"Invalid PDF Link {pdf_link}")
                    
                # Append new data to the existing DataFrame
                df_existing = pd.concat([df_existing, df_row], ignore_index=True)

                connector.save_csv(df_existing, mode='w', header=True)
        except Exception as e:
            logger.bind(phase="data_scrapping").error(f"Error in generate_id_and_download_pdf: {e}")
     
    @trace_datapipeline(phase="data_scrapping")       
    def __commit_session(self,session, data):
        try:
            session.add(data)
            session.commit()
        except Exception as e:
            session.rollback()
            logger.bind(phase="data_scrapping").error(f"Failed to commit session: {e}")
            
    def __get_doc_by_id(self, doc_id: str):
        """Get a RegDocMeta by its business ID"""
        with Session(self.textdb.engine) as session:
            statement = select(self.textdb.RegDocMeta).where(self.textdb.RegDocMeta.id == doc_id)
            result = session.exec(statement).all()
            logger.bind(phase="data_scrapping").info(f"Query result for doc_id {doc_id}: {result}")
            if result and result[0].is_intextdb == True:
                logger.bind(phase="data_scrapping").info(f"Status for doc_id {doc_id} : {result[0]}")                
                return result[0]
            else:
                return None

            
        
    @trace_datapipeline(phase="data_scrapping")
    def run(self,connector):
        logger.bind(phase="data_scrapping").info("In Data Pull Manager run method")
        scraper = self.get_scraper()
        df_new = scraper.get_new_df()
        self.generate_id_and_download_pdf(df_to_process=df_new,connector=connector, metadata_column = scraper.metadata_column)



