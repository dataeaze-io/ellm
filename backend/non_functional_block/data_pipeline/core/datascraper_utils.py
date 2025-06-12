from urllib.request import urlopen

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

from dateutil import parser

import nest_asyncio
from pyppeteer import launch
from selenium.webdriver.chrome.service import Service

import hashlib
import logging
from tenacity import retry, stop_after_attempt, wait_random_exponential
logging.basicConfig(level=logging.INFO)
from backend.utils.tracer import trace_datapipeline
from backend.non_functional_block.data_pipeline.utils.logging_config import logger

@retry(stop=stop_after_attempt(12), wait=wait_random_exponential(multiplier=1, max=10))
def fetch_url(url):
    headers = {
        "User-Agent": "Mozilla/5.0"
    }
    print("Trying to fetch the URL...")
    try:
        response = requests.get(url, headers=headers, timeout=10)
    except Exception:
        raise Exception
    return response
# def download_pdf_from_url(url: str, pdf_save_location: str, connector) -> bool:
#     """Download and save the pdf to a pdf_location."""
#     try:
#         print("$$$$10",url, pdf_save_location, flush=True)
#         # Sending a GET request to download the content of the PDF
#         response = requests.get(url, stream=True)

#         # Check if the request was successful (status code 200)
#         if response.status_code != 200:
#             return False

#         # Check if the content type is PDF
#         content_type = response.headers.get("Content-Type", "")
#         if "application/pdf" not in content_type:
#             return False

#         # Writing the content to a PDF file in the specified save location
#         # with open(pdf_save_location, "wb") as pdf_file:
#         #     pdf_file.write(response.content)
#         connector.save_pdf(response.content, pdf_save_location)
#         return True
#     except requests.RequestException:
#         return False
#     except OSError:
#         return False

@trace_datapipeline(phase="data_scrapping")
def download_pdf_from_url(url: str, pdf_save_location: str, connector) -> bool:
    """
    Download a PDF from a URL and save it using a connector.
    
    Args:
        url (str): The URL of the PDF to download.
        pdf_save_location (str): The location to save the PDF.
        connector: The connector object to handle file saving.
    
    Returns:
        bool: True if the PDF is downloaded and saved successfully, False otherwise.
    """
    try:
        # Fetch the URL content using fetch_url with retry logic
        response = fetch_url(url)

        # Check if the content type is PDF
        content_type = response.headers.get("Content-Type", "")
        if "application/pdf" in content_type:
            # Save the PDF content using the connector
            connector.save_pdf(response.content, pdf_save_location)
            logger.bind(phase="data_scrapping").info(f"PDF downloaded successfully and saved to {pdf_save_location}.")
            print(f"PDF downloaded successfully and saved to {pdf_save_location}.")
            return True
        else:
            logger.bind(phase="data_scrapping").info("The URL does not contain a valid PDF.")
            print("The URL does not contain a valid PDF.")
            return False
    except Exception as e:
        logger.bind(phase="data_scrapping").info(f"Failed to download the PDF: {e}")
        print(f"Failed to download the PDF: {e}")
        return False
    
def convert_date_format(date_str):
    try:
        # Check if the date_str is just a year
        if len(date_str) == 4 and date_str.isdigit():
            return str(date_str)

        # Attempt to parse the date string
        date_obj = parser.parse(date_str,dayfirst=True)
        
        # Convert to DD-MM-YYYY format
        return str(date_obj.strftime('%d-%m-%Y'))
    except ValueError:
        # If it doesn't match any expected format, raise an error
        raise ValueError("Date format not recognized")


async def download_pdf_from_html_text(url, output_path):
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
def generate_id_from_name_date_html_link(date_str,circular_name,html_link):

    # Step 2: Combine inputs
#     date =  convert_date_format(date_str)
    combined_string = f"{date_str} - {circular_name} - {html_link}"

    # Step 3: Hash the combined string to get a unique number
    unique_num = hashlib.sha256(combined_string.encode()).hexdigest()
    return unique_num

@trace_datapipeline(phase="data_scrapping")
async def generate_id_from_html_text(url):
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
    
    # # Generate the SHA-256 hash of the section HTML content
    hash_object = hashlib.sha256()
    hash_object.update(section_html.encode('utf-8'))
    pdf_hash = hash_object.hexdigest()
    
    # pdf_save = output_path + "/" + pdf_hash + ".pdf"

    # Load the extracted HTML into the page
    await page.setContent(section_html)
    await browser.close()
    return pdf_hash

def generate_pdf_id_from_url(pdf_url: str) -> str:
    """
    Generate a SHA-256 hash for the content of a PDF from a URL.
    
    Args:
        pdf_url (str): The URL of the PDF.
    
    Returns:
        str: The SHA-256 hash of the PDF content if successful, None otherwise.
    """
    try:
        # Fetch the URL content using fetch_url with retry logic
        response = fetch_url(pdf_url)

        # Validate that the response contains a PDF
        if response.headers.get('Content-Type') == 'application/pdf':
            pdf_content = response.content

            # Calculate SHA-256 hash of the PDF content
            hash_object = hashlib.sha256()
            hash_object.update(pdf_content)
            pdf_hash = hash_object.hexdigest()
            print(f"Generated PDF hash: {pdf_hash}")
            return pdf_hash
        else:
            print("The response does not contain a valid PDF.")
            return None
    except Exception as e:
        logger.bind(phase="data_scrapping").info(f"Failed to generate PDF hash: {e}")
        print(f"Failed to generate PDF hash: {e}")
        return None

# def generate_pdf_id_from_url(pdf_url):
#     # Download PDF content
#     response = requests.get(pdf_url)
#     # Check if the response contains PDF content
#     if response.headers.get('Content-Type') == 'application/pdf':
#         pdf_content = response.content
        
#         # Calculate SHA-256 hash
#         hash_object = hashlib.sha256()
#         hash_object.update(pdf_content)
#         pdf_hash = hash_object.hexdigest()
        
#         return pdf_hash
    
#     # If the content is not PDF, return None
#     return None

# def generate_pdf_id_from_url(pdf_url):
#     # Download PDF content

#     response = requests.get(pdf_url)
#     pdf_content = response.content

#     # Calculate SHA-256 hash
#     hash_object = hashlib.sha256()
#     hash_object.update(pdf_content)
#     pdf_hash = hash_object.hexdigest()

#     return pdf_hash 


@trace_datapipeline(phase="data_scrapping")
def get_driver(
        config,
        headless:bool = True
        ) -> webdriver.chrome.webdriver.WebDriver:
    options = Options(

    )
    chrome_driver_path = config['CHROME_DRIVER_PATH']
    options.add_argument("--headless")  # Ensure GUI is off
    # options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
    # driver = webdriver.Safari(path, options = options)
    service = Service(executable_path=chrome_driver_path)
    driver = webdriver.Chrome(service=service, options=options)
    return driver


def handle_gracefully(e: Exception) -> None:
    """Handle exceptions gracefully by logging them."""
    logging.exception("Exception in: %s",e)
    
def get_bs_object(url: str) -> BeautifulSoup:
        response = urlopen(url)
        soup = BeautifulSoup(response, "html.parser")
        return soup

def parse_local_html(
    file_path: str
    ) -> BeautifulSoup:
    file = open(file_path, mode = 'r').read()
    bs = BeautifulSoup(file, "html.parser")
    return bs