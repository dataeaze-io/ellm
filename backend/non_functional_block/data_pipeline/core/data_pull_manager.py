import importlib
from tqdm import tqdm
import pandas as pd
import asyncio
import os

import logging

from backend.non_functional_block.data_pipeline.core.datascraper_utils import handle_gracefully, generate_pdf_id_from_url,\
      download_pdf_from_url, download_pdf_from_html_text, generate_id_from_html_text


logging.basicConfig(level=logging.INFO)

logging.basicConfig(level=logging.INFO)



class DataPullManager():
    def __init__(self,config:dict, textdb, doc_type, link):
        self.config = config
        self.textdb = textdb
        self.doc_type = doc_type
        self.link = link
        results = self.textdb.execute_query("SELECT id FROM docmeta where meta->>'doc_type' = 'document'")
        self.textdb_doc_ids = [i['id'] for i in results]
        
        
    def get_scraper(self)->object:
        try:
            full_import_path = f"backend.non_functional_block.data_pipeline.regulators.{self.config['REGULATOR'].lower()}.{self.config['REGULATOR'].lower()}_data_scraper"

            
            scraper_class_name = f"{self.config['REGULATOR'].capitalize()}DataScraper"
            scraper_class = getattr\
                (importlib.import_module(full_import_path), scraper_class_name)
            # print(scraper_class)
            return scraper_class(config=self.config, doc_type=self.doc_type, link=self.link)
        except Exception as e:
            logging.exception("Exception in get_scraper:")
            handle_gracefully(e)
            return False

    
    # def get_connector(self)->object:
        
    #     try:
    #         full_import_path = \
    #             f"backend.non_functional_block.data_pipeline.connector.{self.config['DESTINATION_TYPE'].lower()}_connector"
            
    #         connector_class_name = f"{self.config['DESTINATION_TYPE'].capitalize()}Connector"
    #         connector_class = getattr\
    #             (importlib.import_module(full_import_path), connector_class_name)
    #         return connector_class(config=self.config)
    #     except Exception as e:
    #         logging.exception("Exception in get_connector:")
    #         handle_gracefully(e)
    #         return False


    # def get_df_to_process(self,df_old,df_new):       
    #     columns = self.config['MERGE_COLUMNS']
    #     df_temp = df_old[columns ]
    #     df_new_unique = df_new.drop_duplicates(subset=columns)
    #     merged_df = df_new_unique.merge(df_temp, on=columns, how='left', indicator=True)
    #     df_to_process = merged_df[merged_df['_merge'] == 'left_only'].drop(columns=['_merge'])
    #     df_to_process = df_to_process.reset_index(drop=True)
    #     return df_to_process
    

    # def generate_id_and_download_pdf(self,df_to_process,connector):
            
    #         pdf_folder_path  = connector.get_destination_pdf_folder_path()
            
    #         for i in tqdm(range(len(df_to_process)),desc="Updating new data"):
    #             csv_path = connector.get_csv_file_path()
    #             header = not connector.path_exists(csv_path)
    #             # if connector.path_exists(csv_path):
    #             #     df = connector.read_csv()
             
    #             df_row = df_to_process[i:i+1]
    #             df_row = df_row.reset_index(drop=True)
                
    #             pdf_link = df_row['pdf_link'][0]
                
    #             if pdf_link.endswith('.pdf') or pdf_link.endswith('.PDF'):
    #                 doc_id = generate_pdf_id_from_url(pdf_link)
    #                 if doc_id in self.textdb_doc_ids:
    #                     continue
                    
    #                 # if id in id_list:
    #                 #     id = generate_id_from_name_date_html_link(date_str=df_row['date'][0],circular_name=df_row['subject'][0],html_link=df_row['html_link'][0])
    #                 df_row.loc[:, 'id'] = ''
    #                 df_row.loc[0, 'id'] = doc_id
    #                 pdf_save_location = pdf_folder_path + "/" + doc_id + ".pdf"
    #                 download_pdf_from_url(pdf_link, pdf_save_location, connector)
                    
    #             if pdf_link.endswith('.html') or pdf_link.endswith('.HTML'):
    #                 doc_id = asyncio.get_event_loop().run_until_complete(generate_id_from_html_text(pdf_link))
    #                 if doc_id in self.textdb_doc_ids:
    #                     continue
                    
    #                 # id = generate_id_from_name_date_html_link(date_str=df_row['date'][0],circular_name=df_row['subject'][0],html_link=df_row['html_link'][0])
    #                 df_row.loc[:, 'id'] = ''
    #                 df_row.loc[0, 'id'] = doc_id
    #                 pdf_save_location = pdf_folder_path + "/" + id + ".pdf"
    #                 asyncio.get_event_loop().run_until_complete(download_pdf_from_html_text(pdf_link,pdf_save_location))#add connector
                    
    #             connector.save_csv(df_row,mode='a',header=header)



    def generate_id_and_download_pdf(self,df_to_process,connector):
        try:
            pdf_folder_path = connector.get_destination_pdf_folder_path()
            print("df_to_process!!", df_to_process, flush=True)

            # Initialize CSV path and check if it exists
            csv_path = connector.get_csv_file_path()
            if connector.path_exists(csv_path):
                df_existing = connector.read_csv()
                # id_list = df_existing['id'].tolist()
            else:
                # Initialize an empty DataFrame with column names
                columns = ["subject","html_link","date","pdf_link","regulator","regulator_document_type","id"]
                df_existing = pd.DataFrame(columns=columns)

            for i in tqdm(range(len(df_to_process)), desc="Updating new data"):
                print("$$$", i, flush=True)
                df_row = df_to_process.iloc[i:i+1].reset_index(drop=True)
                pdf_link = df_row['pdf_link'][0]

                if pdf_link.endswith('.pdf') or pdf_link.endswith('.PDF'):
                    doc_id = generate_pdf_id_from_url(pdf_link)
                    if  doc_id is None or doc_id in self.textdb_doc_ids:
                        # id = generate_id_from_name_date_html_link(date_str=df_row['date'][0], circular_name=df_row['subject'][0], html_link=df_row['html_link'][0])
                        continue
                    df_row.loc[:, 'id'] = doc_id

                    pdf_save_location = self.config[self.config["DESTINATION_TYPE"]]["DESTINATION_FOLDER_PATH"]+ "/"+self.config[self.config["DESTINATION_TYPE"]]["PDF_FOLDER_NAME"]+"/"+ f"{doc_id}.pdf"
                    print("$$$$5", pdf_link, pdf_save_location, flush=True)
                    download_pdf_from_url(pdf_link, pdf_save_location, connector)

                if pdf_link.endswith('.html') or pdf_link.endswith('.HTML'):
                    doc_id = generate_id_from_html_text(pdf_link)
                    if doc_id in self.textdb_doc_ids:
                        continue
                    df_row.loc[:, 'id'] = doc_id

                    pdf_save_location = os.path.join(pdf_folder_path, f"{doc_id}.pdf")
                    asyncio.get_event_loop().run_until_complete(download_pdf_from_html_text(pdf_link, pdf_save_location))

                # Append new data to the existing DataFrame
                df_existing = pd.concat([df_existing, df_row], ignore_index=True)

                # Save the updated DataFrame to the CSV file
                # Ensure the CSV file is written with headers only if it’s being created for the first time
                connector.save_csv(df_existing, mode='w', header=True)
        except Exception:
            print("Error while generate_id_and_download_pdf ")
            
        # pdf_folder_path  = connector.get_destination_pdf_folder_path()
        # print("df_to_process!!", df_to_process , flush=True)
        
        # for i in tqdm(range(len(df_to_process)),desc="Updating new data"):
        #     print("$$$", i , flush=True)
        #     csv_path = connector.get_csv_file_path()
        #     print("$$$1", csv_path, flush=True)
        #     id_list = []
        #     header = not connector.path_exists(csv_path)
        #     print("$$$2", header, flush=True)
        #     if connector.path_exists(csv_path):
        #         print("$$$2.1", flush=True)
        #         df = connector.read_csv()
        #         print("$$$3", df, flush=True)
        #         id_list = [i for i in df['id']]
            
        #     df_row = df_to_process[i:i+1]
        #     print("$$$4", df_row, flush=True)
        #     df_row = df_row.reset_index(drop=True)
            
        #     pdf_link = df_row['pdf_link'][0]
            
        #     if pdf_link.endswith('.pdf') or pdf_link.endswith('.PDF'):
        #         id = generate_pdf_id_from_url(pdf_link)
        #         if id in id_list:
        #             id = generate_id_from_name_date_html_link(date_str=df_row['date'][0],circular_name=df_row['subject'][0],html_link=df_row['html_link'][0])
        #         df_row.loc[:, 'id'] = ''
        #         df_row.loc[0, 'id'] = id
        #         pdf_save_location = pdf_folder_path + "/" + id + ".pdf"
        #         download_pdf_from_url(pdf_link, pdf_save_location)
                
        #     if pdf_link.endswith('.html') or pdf_link.endswith('.HTML'):
        #         id = generate_id_from_name_date_html_link(date_str=df_row['date'][0],circular_name=df_row['subject'][0],html_link=df_row['html_link'][0])
        #         df_row.loc[:, 'id'] = ''
        #         df_row.loc[0, 'id'] = id
        #         pdf_save_location = pdf_folder_path + "/" + id + ".pdf"
        #         asyncio.get_event_loop().run_until_complete(download_pdf_from_html_text(pdf_link,pdf_save_location))
                
        #     connector.save_csv(df_row,mode='a',header=header)
        

    def run(self, connector):

        scraper = self.get_scraper()
        df_new = scraper.get_new_df()

        self.generate_id_and_download_pdf(df_to_process=df_new,connector=connector)



# def main():
#     parser = argparse.ArgumentParser(description='DataPullManager class - scrapping data and saving in csv file')
#     parser.add_argument('config_file_path', type=str, help='Config file path for DataPullManager class')
#     parser.add_argument('--optional_arg', type=int, default=0, help='Optional argument')
#     args = parser.parse_args()

#     print("Config_file Path:", args.config_file_path)
#     config_file = toml.load(args.config_file_path)
#     data_pull_manager = DataPullManager(config=config_file)
#     data_pull_manager.run()
 

# if __name__ == "__main__":
#     main()

