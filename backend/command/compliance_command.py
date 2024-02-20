
from command.command import DZCommand
import pandas as pd
from flask import jsonify

class DZComplianceCommand(DZCommand):

    def run(self, **kwargs):
        # csv_file = pd.read_csv("/home/user/LLM/complieaze/bankereaze/backend/venv/metadata_with_status_gpt4_new_test_ok.csv")
        metadata_df = kwargs["metadata_df"]
        circular_list = []
        date_list = []
        title_list = []
        status_list = []
        deadline_list = []
        recipient_list = []
        sender_list = []
        metadata_df['Date'] = pd.to_datetime(metadata_df['Date'], format='%d-%m-%Y', errors='coerce')#.dt.strftime('%d %b %Y') #.date
        # Sort the DataFrame by the 'date' column
        metadata_df = metadata_df.sort_values('Date',ascending=False).reset_index(drop=True)
        latest_rows = metadata_df
        latest_rows['Date'] = latest_rows['Date'].apply(lambda x: x.strftime("%d-%m-%Y"))
        for i in range(len(latest_rows)):
            circular_list.append(latest_rows['Circular number'][i])
            title_list.append(latest_rows['Subject'][i])
            date_list.append(latest_rows['Date'][i])
            deadline_list.append(latest_rows['NewDeadline'][i])
            status_list.append(latest_rows['Status'][i])
            recipient_list.append(latest_rows['recipients'][i])
            sender_list.append(latest_rows['sender'][i])

        response = self.response_jsonify((circular_list, date_list, title_list, deadline_list, status_list, recipient_list, sender_list))
        return response
    
    def response_jsonify(self, assistant_response):
        a = jsonify(
                    {
                        "circular_list" : assistant_response[0],
                        "date_list" : assistant_response[1],
                        "title_list" : assistant_response[2], 
                        "deadline_list" : assistant_response[3],
                        "status_list" : assistant_response[4],
                        "recipient_list": assistant_response[5],
                        "sender_list" : assistant_response[6]
                    }
                )
        return a