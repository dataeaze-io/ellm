from urllib.request import urlopen

import requests
import cchardet
from bs4 import BeautifulSoup

from selenium import webdriver
from selenium.webdriver.chrome.options import Options

from dateutil import parser

import nest_asyncio
from pyppeteer import launch

import hashlib
from src.backend.utils.tracer import trace_datapipeline

class DzDataScraperMixin:

    @trace_datapipeline(phase="data_scrapping")
    def get_bs_object(self, url: str) -> BeautifulSoup:
        response = urlopen(url)
        raw_html = response.read()  # Read as bytes

        encoding = cchardet.detect(raw_html)['encoding'] or 'utf-8'
        decoded_html = raw_html.decode(encoding, errors='ignore')

        soup = BeautifulSoup(decoded_html, "html.parser")
        return soup

    @trace_datapipeline(phase="data_scrapping")
    def parse_local_html(
        self,
        file_path: str
        ) -> BeautifulSoup:
        with open(file_path, 'rb') as f:
            raw_html = f.read()
        encoding = cchardet.detect(raw_html)['encoding'] or 'utf-8'
        decoded_html = raw_html.decode(encoding, errors='ignore')

        bs = BeautifulSoup(decoded_html, "html.parser")
        return bs

    @trace_datapipeline(phase="data_scrapping")
    def download_pdf_from_url(self, url: str, pdf_save_location: str) -> bool:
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
    
    @trace_datapipeline(phase="data_scrapping")
    def convert_date_format(self, date_str):
        try:
            # Check if the date_str is just a year
            if len(date_str) == 4 and date_str.isdigit():
                return str(date_str)

            # Attempt to parse the date string
            date_obj = parser.parse(date_str)
            
            # Convert to DD-MM-YYYY format
            return str(date_obj.strftime('%d-%m-%Y'))
        except ValueError:
            # If it doesn't match any expected format, raise an error
            raise ValueError("Date format not recognized")

    @trace_datapipeline(phase="data_scrapping")
    async def download_pdf_from_html_text(self, url, output_path):
        nest_asyncio.apply()
        
        """If pdf link is not present, functions converts the text to pdf and downloads the pdf"""
        browser = await launch()
        page = await browser.newPage()
        await page.goto(url, {'waitUntil': 'networkidle2'})

        # Select the specific section by class name and extract its HTML
        section_html = await page.evaluate('''() => {
            const section = document.querySelector('.main_section');
            return section.innerHTML;
        }''')

        # Load the extracted HTML into the page
        await page.setContent(section_html)

        # Generate PDF from the modified page content
        await page.pdf({'path': output_path, 'format': 'A4'})
        await browser.close()
    
    @trace_datapipeline(phase="data_scrapping")
    def generate_id_from_name_date(self, date_str,circular_name):

        # Step 2: Combine inputs
    #     date =  convert_date_format(date_str)
        combined_string = f"{date_str} - {circular_name}"

        # Step 3: Hash the combined string to get a unique number
        unique_num = hashlib.sha256(combined_string.encode()).hexdigest()
        return unique_num
    
    @trace_datapipeline(phase="data_scrapping")
    def generate_pdf_id_from_url(self, pdf_url):
        # Download PDF content

        response = requests.get(pdf_url)
        pdf_content = response.content

        # Calculate SHA-256 hash
        hash_object = hashlib.sha256()
        hash_object.update(pdf_content)
        pdf_hash = hash_object.hexdigest()

        return pdf_hash 


    @trace_datapipeline(phase="data_scrapping")
    def get_driver(self,
            headless:bool = True
            ) -> webdriver.chrome.webdriver.WebDriver:
        options = Options(

        )
        options.add_argument("--headless")  # Ensure GUI is off
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        # driver = webdriver.Safari(path, options = options)
        driver = webdriver.Chrome(options = options)
        return driver