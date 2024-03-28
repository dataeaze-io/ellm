import os
from urllib.request import urlopen

import requests
from bs4 import BeautifulSoup


class DzDataScraperMixin:

    def get_bs_object(self, url: str) -> BeautifulSoup:
        response = urlopen(url)
        soup = BeautifulSoup(response, "html.parser")
        return soup

    def parse_local_html(
        self,
        file_path: str
        ) -> BeautifulSoup:
        file = open(file_path, mode = 'r').read()
        bs = BeautifulSoup(file, "html.parser")
        return bs

    def download_pdf(self, url: str, pdf_save_location: str) -> bool:
        """Download and save the pdf to a pdf_location."""
        try:
            # Sending a GET request to download the content of the PDF
            response = requests.get(url, stream=True)

            # Check if the request was successful (status code 200)
            if response.status_code != 200:
                return False

            # Check if the content type is PDF
            content_type = response.headers.get("Content-Type", "")
            if "application/pdf" not in content_type:
                return False

            # Writing the content to a PDF file in the specified save location
            with open(pdf_save_location, "wb") as pdf_file:
                pdf_file.write(response.content)
                return True
        except requests.RequestException:
            return False
        except OSError:
            return False
