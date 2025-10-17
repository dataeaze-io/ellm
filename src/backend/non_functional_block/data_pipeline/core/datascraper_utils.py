from urllib.request import urlopen

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from dateutil import parser
import xxhash

import nest_asyncio
from pyppeteer import launch
from selenium.webdriver.chrome.service import Service
# import fitz
import pymupdf as fitz
import hashlib
import logging
from tenacity import retry, stop_after_attempt, wait_random_exponential
from src.backend.utils.tracer import trace_datapipeline
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

logging.basicConfig(level=logging.INFO)

@retry(stop=stop_after_attempt(12), wait=wait_random_exponential(multiplier=1, max=10))
def fetch_url(url):
    headers = {
        "User-Agent": "Mozilla/5.0"
    }
    logger.bind(phase="data_scrapping").info("Fetching URL: %s", url)
    try:
        response = requests.get(url, headers=headers, timeout=10)
    except Exception:
        raise Exception
    return response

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
        try:
            response = fetch_url(url)
        except Exception as e:
            logger.bind(phase="data_scrapping").info(f"Failed to fetch URL: {e}")
            return (False, "PDF URL fetch failed.")


        # Check if the content type is PDF
        content_type = response.headers.get("Content-Type", "")
        if "application/pdf" in content_type:
            # Save the PDF content using the connector
            logger.bind(phase="data_scrapping").info(f"content length {len(response.content)}.")
            if len(response.content) == 0:
                logger.bind(phase="data_scrapping").info("Empty PDF content received.")
                return (False, "Empty PDF content received.")
            if not response.content.startswith(b'%PDF-'):
                logger.bind(phase="data_scrapping").info("Content doesn't start with PDF magic bytes.")
                return (False, "Content doesn't start with PDF magic bytes.")
            try:
                pdf_document = fitz.open(stream=response.content, filetype="pdf")
                num_pages = pdf_document.page_count
                pdf_document.close()
                if num_pages == 0:
                    logger.bind(phase="data_scrapping").info("PDF has no pages.")
                    return (False, "PDF has no pages.")
            except Exception as e:
                logger.bind(phase="data_scrapping").info(f"Failed to open PDF document: {e}")
                pdf_document.close()
                return (False, str(e))
            connector.save_pdf(response.content, pdf_save_location)
            logger.bind(phase="data_scrapping").info(f"PDF downloaded successfully and saved to {pdf_save_location}.")
            return (True,)
        else:
            logger.bind(phase="data_scrapping").info("The URL does not contain a valid PDF.")
            return (False, "The URL does not contain a valid PDF.")
    except Exception as e:
        logger.bind(phase="data_scrapping").info(f"Failed to download the PDF: {e}")
        return (False, str(e))
    

@trace_datapipeline(phase="data_scrapping")
def convert_date_format(date_str):
    try:
        # Check if the date_str is just a year
        if len(date_str) == 4 and date_str.isdigit():
            return str(date_str)

        # Attempt to parse the date string
        date_obj = parser.parse(date_str, dayfirst=True)
        
        # Convert to DD-MM-YYYY format
        return str(date_obj.strftime('%d-%m-%Y'))
    except ValueError:
        # If it doesn't match any expected format, return as is
        return date_str

@trace_datapipeline(phase="data_scrapping")
async def download_pdf_from_html_text(url, output_path):
    try:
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
    except Exception as e:
        logger.bind(phase="data_scrapping").error(f"Error in download_pdf_from_html_text: {e}")
        return (None, str(e))

@trace_datapipeline(phase="data_scrapping")
def generate_id_from_name_date_html_link(date_str,circular_name,html_link):

    # Step 2: Combine inputs
#     date =  convert_date_format(date_str)
    combined_string = f"{date_str} - {circular_name} - {html_link}"

    # Step 3: Hash the combined string to get a unique number
    unique_num = hashlib.sha256(combined_string.encode()).hexdigest()
    return unique_num

@trace_datapipeline(phase="data_scrapping")
async def generate_id_from_html_text(url, config):
    browser = None
    try:    
        """If pdf link is not present, functions converts the text to pdf and downloads the pdf"""
        extra_args = config.get('BROWSER_LAUNCH_ARGS', ['--no-sandbox', '--disable-setuid-sandbox'])
        browser = await launch(headless=True, args=extra_args)
        page = await browser.newPage()
        timeout = config.get('BROWSER_NAVIGATION_TIMEOUT_MS', 30000)
        waituntil = config.get("BROWSER_WAIT_UNTIL_STATE", "networkidle2")
        await page.goto(url, {'waitUntil': waituntil, 'timeout': timeout})

        # Select the specific section by class name and extract its HTML
        section_html = await page.evaluate('''() => {
            const section = document.querySelector('.main_section');
            return section ? section.innerHTML : null;
        }''')
        
        if not section_html:
            raise ValueError("Could not find .main_section element on the page")
        
        hash_object = xxhash.xxh64()
        hash_object.update(section_html.encode('utf-8'))
        pdf_hash = hash_object.hexdigest()
        logger.bind(phase="data_scrapping").info(f"Generated PDF hash using xxhash64: {pdf_hash}")
        # Generate the SHA-256 hash of the section HTML content
        # hash_object = hashlib.sha256()
        # hash_object.update(section_html.encode('utf-8'))
        # pdf_hash = hash_object.hexdigest()
        # logger.bind(phase="data_scrapping").info(f"Generated PDF hash using html: {pdf_hash}")
        
        return (pdf_hash,)
        
    except Exception as e:
        logger.bind(phase="data_scrapping").info(f"Error in generate_id_from_html_text: {e}")
        return (None, str(e))
    finally:
        # Proper cleanup
        if browser:
            try:
                await browser.close()
            except Exception as cleanup_error:
                logger.bind(phase="data_scrapping").info(f"Error closing browser: {cleanup_error}")

@trace_datapipeline(phase="data_scrapping")
def generate_pdf_id_from_url(pdf_url: str) -> str:
    """
    Generate a SHA-256 hash for the content of a PDF from a URL.
    
    Args:
        pdf_url (str): The URL of the PDF.
    
    Returns:
        str: The SHA-256 hash of the PDF content if successful, None otherwise.
    """
    try:
        try:
            response = fetch_url(pdf_url)
        except Exception as e:
            logger.bind(phase="data_scrapping").error(f"Failed to fetch URL: {e}")
            return (None, "PDF URL fetch failed.")

        # Validate that the response contains a PDF
        if response.headers.get('Content-Type') == 'application/pdf':
            pdf_content = response.content
            if len(pdf_content) == 0:
                logger.bind(phase="data_scrapping").error("Empty PDF content received.")
                
            # Calculate xxHash64 of the PDF content
            hash_object = xxhash.xxh64()
            hash_object.update(pdf_content)
            pdf_hash = hash_object.hexdigest()
            logger.bind(phase="data_scrapping").info(f"Generated PDF hash using xxhash64: {pdf_hash}")

            # Calculate SHA-256 hash of the PDF content
            # hash_object = hashlib.sha256()
            # hash_object.update(pdf_content)
            # pdf_hash = hash_object.hexdigest()
            # logger.bind(phase="data_scrapping").info(f"Generated PDF hash: {pdf_hash}")
            return (pdf_hash,)
        else:
            logger.bind(phase="data_scrapping").error("The response does not contain a valid PDF OR Network Issue.")
            return (None, "The response does not contain a valid PDF OR Network Issue.")
    except Exception as e:
        logger.bind(phase="data_scrapping").error(f"Failed to generate PDF hash: {e}")
        return None


@trace_datapipeline(phase="data_scrapping")
def get_driver(
        config,
        headless:bool = True
        ) -> webdriver.chrome.webdriver.WebDriver:
    options = Options()
    
    options.add_argument("--headless")  # Ensure GUI is off
    # options.add_argument("--no-sandbox")
    options.set_capability('goog:loggingPrefs', {'performance': 'ALL'})
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
    
    # Automatically download and use the correct ChromeDriver version
    service = Service(ChromeDriverManager().install())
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