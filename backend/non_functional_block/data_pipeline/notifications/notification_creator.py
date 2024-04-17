from datetime import datetime

# from pyhtml2pdf import converter
class NewNotifcationAnalysis:
    def __init__(self, latest_circs, graph_db, text_db):
        self.new_entries = latest_circs
        print(len(self.new_entries))
        # self.project_id = "bankereaze"
        # self.location = "us-central1"

        # vertexai.init(project=self.project_id, location=self.location)
        # self.model = GenerativeModel("gemini-1.0-pro-001")
        # self.generation_config = GenerationConfig(
        #     temperature=0,
        #     max_output_tokens=8192,
        # )
        # self.summary_prompt = PromptTemplate(
        #     input_variables=["pdf_text"],
        #     template="""
        #     Generate a short summary of the notification in one paragraph.
        #     Here is the notification:
        #     {pdf_text}""",
        # )
        self.text_db = text_db
        self.graph_db = graph_db
        self.curr_query = """ 
        MATCH (c:CIRCULAR {normalized_name: $context, date: $context_date})
        MATCH (c)-[:has_title]->(c_title)
        RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject
        """
        self.reference_query = """
                                MATCH (c:CIRCULAR {normalized_name: $context, date: $context_date})
                                MATCH (c)-[:has_title]->(c_title)
                                MATCH (c)-[r:refers_to]->(n)
                                OPTIONAL MATCH (n)-[:has_title]->(n_title)
                                RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName,
                                n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName,
                                r.explanation as Explanation,
                                n_title.subject AS ReferredSubject, labels(n) AS NodeLabels; """

        self.changes_query = """
                                MATCH (c:CIRCULAR {normalized_name: $context, date: $context_date})
                                MATCH (c)-[:has_title]->(c_title)
                                MATCH (c)-[d:makes_changes_to]->(n)
                                OPTIONAL MATCH (n)-[:has_title]->(n_title)
                                RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject, c.normalized_name as NormName,
                                n.name AS Name, n.date AS Date, n.year AS Year, n.normalized_name as ChangeNormName,
                                d.explanation as Explanation,
                                n_title.subject AS ReferredSubject, labels(n) AS NodeLabels; """

    def convert_date_format(self, date_str, date_format="%d-%m-%Y"):
        print(date_str)
        date_obj = datetime.strptime(date_str, date_format)
        month = date_obj.month
        formatted_month = f"{month:02d}"  # Add leading zero with string formatting
        new_date_str = f"{date_obj.day}-{formatted_month}-{date_obj.year}"
        return new_date_str

    def analyze_circulars(self):
        all_html_content = "<h1 class='centered'>Notification for new Circulars</h1>"
        # print(self.new_entries)
        for row in self.new_entries:
            row_meta = row['meta']
            # print(row_meta,"ROW META")
            current_json = {
                "circular": []
            }
            reference_json = {
                "circular": [],
                "referredDocuments": [],
                "relationship": "refers to",
            }
            changes_json = {
                "circular": [],
                "ChangedDocuments": [],
                "relationship": "makes changes to",
            }
            try:
                circular_number = row_meta["table_circular_number"].replace(" ", "").strip()
                circular_number_to_display = row_meta["table_circular_number"]
                # print(row_meta["table_circular_number"])
                date = row_meta["date"].replace(".", "-").strip()
                subject = row_meta['subject']
                # print(date, circular_number, type(date))
                # date_diff = self.convert_date_format(date)
                # print(f"{date_diff=}")
                # filename = row["id"] + ".pdf"
                # file_path = os.path.join(self.data_path, filename)
                summary = row_meta['summary']

                # filtered_df = self.rbi_metadata_csv.loc[
                #     (self.rbi_metadata_csv["Circular number"] == circular_number)
                #     & (self.rbi_metadata_csv["Date"] == date_diff)
                # ]
                # try:
                #     action = filtered_df["ActionRequired"].values[0]
                # except Exception:
                #     action = "No actions prescribed"

                # Open the PDF file
                # print(file_path)
                # pdf_file = fitz.open(file_path)
                # text = ""
                # for page in pdf_file:
                #     text += page.get_text()

                # final_summary_prompt = self.summary_prompt.format(pdf_text=text)
                # output = self.model.generate_content(final_summary_prompt, generation_config=self.generation_config)
                # summary = output.text

                cypher_params = {"context": circular_number, "context_date": date}

                # with self.driver.session() as session:
                # curr_res = session.run(self.curr_query, cypher_params)
                curr_data = self.graph_db.run_query(self.curr_query, cypher_params)

                if len(curr_data) < 1:
                    date = self.convert_date_format(date)
                    cypher_params = {"context": circular_number, "context_date": date}
                    # with self.driver.session() as session:
                    #     curr_res = session.run(self.curr_query, cypher_params)
                    curr_data = self.graph_db.run_query(self.curr_query, cypher_params)

                if len(curr_data) >= 1:
                    for record in curr_data:
                        current_document = {
                                "Current_circular": record["CircularName"],
                                "date": record["CurrDate"],
                                "CurrSubject": record["CircularSubject"],
                            }
                        current_json['circular'].append(current_document)
                    
                    # with self.driver.session() as session:
                    #     reference_result = session.run(self.reference_query, cypher_params)
                    reference_data = self.graph_db.run_query(self.reference_query, cypher_params)

                    if len(reference_data) < 1:
                        date = self.convert_date_format(date)
                        cypher_params = {"context": circular_number, "context_date": date}
                        # with self.driver.session() as session:
                        #     reference_result = session.run(self.reference_query, cypher_params)
                        reference_data = self.graph_db.run_query(self.reference_query, cypher_params)

                    if len(reference_data) >= 1:
                        for record in reference_data:
                            Explanation = (
                                record["Explanation"]
                                if record["Explanation"]
                                else "Explanation not provided"
                            )
                            referred_subject = (
                                record["ReferredSubject"]
                                if record["ReferredSubject"]
                                else "No alternative title"
                            )
                            current_document = {
                                "Current_circular": record["CircularName"],
                                "date": record["CurrDate"],
                                "CurrSubject": record["CircularSubject"],
                            }
                            if record["Date"] is None:
                                referred_document = {
                                    "refered_document": record["Name"],
                                    "date": record["Year"],
                                    "explanation": Explanation,
                                    "Ref_Doc_Subject": referred_subject,
                                }
                                reference_json["referredDocuments"].append(referred_document)
                            elif record["Year"] is None:
                                referred_document = {
                                    "refered_document": record["Name"],
                                    "date": record["Date"],
                                    "explanation": Explanation,
                                    "Ref_Doc_Subject": referred_subject,
                                }
                                reference_json["referredDocuments"].append(referred_document)
                        reference_json["circular"].append(current_document)


                    cypher_params = {"context": circular_number, "context_date": date}

                    # with self.driver.session() as session:
                    #     changes_result = session.run(self.changes_query, cypher_params)
                    changes_data = self.graph_db.run_query(self.changes_query, cypher_params)

                    if len(changes_data) < 1:
                        date = self.convert_date_format(date)
                        cypher_params = {"context": circular_number, "context_date": date}
                        # with self.driver.session() as session:
                        #     changes_result = session.run(self.changes_query, cypher_params)
                        changes_data = self.graph_db.run_query(self.changes_query, cypher_params)
                    
                    if len(changes_data) >= 1:
                        for record in changes_data:
                            Explanation = (
                                record["Explanation"]
                                if record["Explanation"]
                                else "Explanation not provided"
                            )
                            referred_subject = (
                                record["ReferredSubject"]
                                if record["ReferredSubject"]
                                else "No alternative title"
                            )
                            current_document = {
                                "Current_circular": record["CircularName"],
                                "date": record["CurrDate"],
                                "CurrSubject": record["CircularSubject"],
                            }
                            if record["Date"] is None:
                                change_documents = {
                                    "changed_document": record["Name"],
                                    "date": record["Year"],
                                    "Changed_Doc_Subject": referred_subject,
                                }
                                changes_json["ChangedDocuments"].append(change_documents)
                            elif record["Year"] is None:
                                change_documents = {
                                    "changed_document": record["Name"],
                                    "date": record["Date"],
                                    "Changed_Doc_Subject": referred_subject,
                                }
                                changes_json["ChangedDocuments"].append(change_documents)
                        changes_json["circular"].append(current_document)
            except Exception:
                pass
                # print(reference_json)
                # print(changes_json)
                # print(action)
            print(summary)
            html_content = self.html_notification(
                circular_number_to_display, circular_number, date, subject, reference_json, changes_json, summary
            )
            all_html_content += (
                html_content + "<hr>"
            )  # Add a horizontal rule to separate entries
            html_template = f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <title>JSON Data</title>
                    <style>
                        body {{
                            font-family: Arial, sans-serif;
                            margin: 20px;
                        }}
                        h1, h2 {{
                            color: #333;
                        }}
                        p {{
                            margin: 10px 0;
                        }}
                        .centered {{
                        text-align: center;
                        }}
                    </style>
                </head>
                <body>
                    {all_html_content}
                </body>
                </html>
                """

            # print(html_template)
        # with open("json_data.html", "w", encoding="utf-8") as file:
        #     file.write(html_template)
        return html_template

    def html_notification(self, circular_number_to_display, circular_number, date, subject, reference_json, changes_json, summary):
        html = ""
        # print(current_json,"current_json")
        # Circular details
        # html += "<h2>Circular Details</h2>"
        # for circular in current_json["circular"]:
        #     html += f"<p><strong>Current Circular:</strong> {circular['Current_circular']}</p>"
        #     html += f"<p><strong>Date:</strong> {circular['date']}</p>"
        #     html += f"<p><strong>Subject:</strong> {circular['CurrSubject']}</p>"
        html += "<h2>Circular Details</h2>"
        url = f"https://complieaze.ai/chat?circular_number={circular_number}&date={date}"
        html += f"<p><strong>Current Circular: </strong> <a href='{url}' target='_blank'>{circular_number_to_display}</a></p>"
        html += f"<p><strong>Date: </strong> {date}</p>"
        html += f"<p><strong>Subject: </strong> {subject}</p>"

        html += "<h2>Summary</h2>"

        html += f"<p>{summary} </p> </br> <p>(AI generated summary)</p>" 


        # html += "<h2>Action required</h2>"

        # html += f"<p>{action}</p>"

        # # Referred Documents
        # html += "<h2>Referred Documents</h2>"
        # if len(reference_json["referredDocuments"]) >= 1:
        #     for document in reference_json["referredDocuments"]:
        #         html += f"<p><strong>Referred Document:</strong> {document['refered_document']}</p>"
        #         html += f"<p><strong>Date:</strong> {document['date']}</p>"
        #         html += f"<p><strong>Explanation:</strong> {document['explanation']}</p>"
        #         html += f"<p><strong>Subject:</strong> {document['Ref_Doc_Subject']}</p>"
        # else:
        #     html += "<p>No Refered Documents</p>"

        # html += "<h2>Changed Documents</h2>"
        # if len(changes_json["ChangedDocuments"]) >= 1:
            
        #     for document in changes_json["ChangedDocuments"]:
        #         html += f"<p><strong>Changed Document:</strong> {document['changed_document']}</p>"
        #         html += f"<p><strong>Date:</strong> {document['date']}</p>"
        #         html += f"<p><strong>Subject:</strong> {document['Changed_Doc_Subject']}</p>"
        # else:
        #     html += "<p>No Changed documents</p>"

        return html
class DeadlineNotificationAnalysis:
    def __init__(self, latest_circs, graph_db, text_db, status):
        self.new_entries = latest_circs
        print(len(self.new_entries))

        self.text_db = text_db
        self.graph_db = graph_db
        self.status_list = status
        self.curr_query = """ 
        MATCH (c:CIRCULAR {normalized_name: $context, date: $context_date})
        MATCH (c)-[:has_title]->(c_title)
        RETURN c.name AS CircularName, c.date AS CurrDate, c_title.subject AS CircularSubject
        """
        
    def convert_date_format(self, date_str, date_format="%d-%m-%Y"):
        print(date_str)
        date_obj = datetime.strptime(date_str, date_format)
        month = date_obj.month
        formatted_month = f"{month:02d}"  # Add leading zero with string formatting
        new_date_str = f"{date_obj.day}-{formatted_month}-{date_obj.year}"
        return new_date_str

    def analyze_circulars(self):
        all_html_content = "<h1 class='centered'>Deadlines for Circulars</h1>"
        # print(self.new_entries)
        for row, status in zip(self.new_entries, self.status_list):
            row_meta = row['meta']
            print(row_meta,"ROW META")
            current_json = {
                "circular": []
            }

            reference_json = {
                "circular": [],
                "referredDocuments": [],
                "relationship": "refers to",
            }
            changes_json = {
                "circular": [],
                "ChangedDocuments": [],
                "relationship": "makes changes to",
            }

            circular_number = row_meta["table_circular_number"].replace(" ", "").strip()
            circular_number_to_display = row_meta["table_circular_number"]
            # print(row_meta["table_circular_number"])
            date = row_meta["date"].replace(".", "-").strip()
            subject = row_meta['subject']
            deadline = row_meta['NewDeadline']
            # print(date, circular_number, type(date))
            # date_diff = self.convert_date_format(date)
            # print(f"{date_diff=}")
            # filename = row["id"] + ".pdf"
            # file_path = os.path.join(self.data_path, filename)
            summary = row_meta.get('summary','')
            print(summary)
            if not summary:
                try:
                    summary = row_meta['Summary']
                except Exception:
                    summary = ''
                
                
            cypher_params = {"context": circular_number, "context_date": date}

            # with self.driver.session() as session:
            # curr_res = session.run(self.curr_query, cypher_params)
            curr_data = self.graph_db.run_query(self.curr_query, cypher_params)

            if len(curr_data) < 1:
                date = self.convert_date_format(date)
                cypher_params = {"context": circular_number, "context_date": date}
                # with self.driver.session() as session:
                #     curr_res = session.run(self.curr_query, cypher_params)
                curr_data = self.graph_db.run_query(self.curr_query, cypher_params)

            if len(curr_data) >= 1:
                for record in curr_data:
                    current_document = {
                            "Current_circular": record["CircularName"],
                            "date": record["CurrDate"],
                            "CurrSubject": record["CircularSubject"],
                        }
                    current_json['circular'].append(current_document)
            print(summary)
            html_content = self.deadline_html_notification(
                circular_number_to_display, circular_number, date, subject, reference_json, changes_json, summary, status, deadline
            )
            all_html_content += (
                html_content + "<hr>"
            )  # Add a horizontal rule to separate entries
            html_template = f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <title>JSON Data</title>
                    <style>
                        body {{
                            font-family: Arial, sans-serif;
                            margin: 20px;
                        }}
                        h1, h2 {{
                            color: #333;
                        }}
                        p {{
                            margin: 10px 0;
                        }}
                        .centered {{
                        text-align: center;
                        }}
                    </style>
                </head>
                <body>
                    {all_html_content}
                </body>
                </html>
                """

            # print(html_template)
        # with open("json_data.html", "w", encoding="utf-8") as file:
        #     file.write(html_template)
        return html_template
    def deadline_html_notification(self, circular_number_to_display, circular_number, 
                                   date, subject, reference_json, changes_json, summary, status, deadline):
        html = ""
        # print(current_json,"current_json")
        # Circular details
        # html += "<h2>Circular Details</h2>"
        # for circular in current_json["circular"]:
        #     html += f"<p><strong>Current Circular:</strong> {circular['Current_circular']}</p>"
        #     html += f"<p><strong>Date:</strong> {circular['date']}</p>"
        #     html += f"<p><strong>Subject:</strong> {circular['CurrSubject']}</p>"
        html += "<h2>Circular Details</h2>"
        url = f"https://complieaze.ai/chat?circular_number={circular_number}&date={date}"
        html += f"<p><strong>Current Circular: </strong> <a href='{url}' target='_blank'>{circular_number_to_display}</a></p>"
        html += f"<p><strong>Date: </strong> {date}</p>"
        html += f"<p><strong>Subject: </strong> {subject}</p>"
        html += f"<p><strong>Deadline: </strong>{deadline}</p>"
        html += f"<p><strong>Urgency: </strong>{status}</p>"
        if summary:
            print("Summary", summary)
            html += "<h2>Summary</h2>"

            html += f"<p>{summary} </p> </br> <p>(AI generated summary)</p>" 

        return html