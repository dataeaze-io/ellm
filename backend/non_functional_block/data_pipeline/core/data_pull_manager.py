import importlib
from tqdm import tqdm

import logging
logging.basicConfig(level=logging.INFO)

from backend.non_functional_block.data_pipeline.core.datascraper_utils import handle_gracefully, generate_pdf_id_from_url,\
    generate_id_from_name_date_html_link, download_pdf_from_url, download_pdf_from_html_text


import toml 
import argparse
import pandas as pd

import asyncio


class DataPullManager():
    def __init__(self,config:dict):
        self.config = config
        
        
    def get_scraper(self)->object:
        try:
            full_import_path = f"backend.non_functional_block.data_pipeline.regulators.{self.config['REGULATOR'].lower()}.{self.config['REGULATOR'].lower()}_data_scraper"

            
            scraper_class_name = f"{self.config['REGULATOR'].capitalize()}DataScraper"
            scraper_class = getattr\
                (importlib.import_module(full_import_path), scraper_class_name)
            # print(scraper_class)
            return scraper_class(config=self.config)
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


    def get_df_to_process(self,df_old,df_new):
                
        columns = self.config['MERGE_COLUMNS']
        merged_df = df_new.merge(df_old, on=columns, how='left', indicator=True)
        df_to_process = merged_df[merged_df['_merge'] == 'left_only'].drop(columns=['_merge'])
        df_to_process = df_to_process.reset_index(drop=True)

        return df_to_process
    

    def generate_id_and_download_pdf(self,df_to_process,connector):
        
        pdf_folder_path  = connector.get_destination_pdf_folder_path()
        
        for i in tqdm(range(len(df_to_process)),desc="Updating new data"):
            csv_path = connector.get_csv_file_path()
            id_list = []
            header = not connector.path_exists(csv_path)
            if connector.path_exists(csv_path):
                df = pd.read_csv(csv_path)
                id_list = [i for i in df['id']]
            
            df_row = df_to_process[i:i+1]
            df_row = df_row.reset_index(drop=True)
            
            pdf_link = df_row['pdf_link'][0]
            
            if pdf_link.endswith('.pdf') or pdf_link.endswith('.PDF'):
                id = generate_pdf_id_from_url(pdf_link)
                if id in id_list:
                    id = generate_id_from_name_date_html_link(date_str=df_row['date'][0],circular_name=df_row['subject'][0],html_link=df_row['html_link'][0])
                df_row.loc[:, 'id'] = ''
                df_row.loc[0, 'id'] = id
                pdf_save_location = pdf_folder_path + "/" + id + ".pdf"
                download_pdf_from_url(pdf_link, pdf_save_location)
                
            if pdf_link.endswith('.html') or pdf_link.endswith('.HTML'):
                id = generate_id_from_name_date_html_link(date_str=df_row['date'][0],circular_name=df_row['subject'][0],html_link=df_row['html_link'][0])
                df_row.loc[:, 'id'] = ''
                df_row.loc[0, 'id'] = id
                pdf_save_location = pdf_folder_path + "/" + id + ".pdf"
                asyncio.get_event_loop().run_until_complete(download_pdf_from_html_text(pdf_link,pdf_save_location))
                
            connector.save_csv(df_row,mode='a',header=header)
        

    def run(self, connector):
        pass
    
        scraper = self.get_scraper()
        df_new = scraper.get_new_df()

        # connector = self.get_connector()
        if connector.path_exists(connector.get_csv_file_path()):  
            df_old = connector.read_csv()
            df_to_process = self.get_df_to_process(df_old,df_new)
        else:
            df_to_process = df_new

        self.generate_id_and_download_pdf(df_to_process,connector)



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

     