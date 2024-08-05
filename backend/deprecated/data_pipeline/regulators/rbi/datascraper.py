from urllib.request import urlopen

from bs4 import BeautifulSoup

from backend.non_functional_block.data_pipeline.core.datascraper_mixin import (
    DzDataScraperMixin,
)


class RbiDataScraper(DzDataScraperMixin):

    def __init__(self):
        pass

    def fetch_latest_circulars(self, file_path: str = None):

        latest_circulars = []
        url = "https://www.rbi.org.in/Scripts/BS_CircularIndexDisplay.aspx"
        if file_path:
            soup = self.parse_local_html(file_path=file_path)
        else:
            soup = self.get_bs_object(url)
        # table = soup.find("table")
        table = soup.select("table[class = 'tablebg']")[0]
        table_raw = []
        rows = table.find_all("tr")
        print(f"{len(rows)=}")
        for row in table.find_all("tr")[1:]:
            row_data = []
            row_raw = []
            for cell in row.find_all(["td"]):
                row_data.append(cell.text.strip())
                row_raw.append(cell)
            if row_data:
                table_raw.append(row_raw)

        for row in table_raw:
            dic = {}
            dic["html_link"] = (
                "https://www.rbi.org.in/Scripts/" + row[0].find("a").attrs["href"]
            )
            id_ind = dic["html_link"].find("Id")
            dic["id"] = dic["html_link"][id_ind + 3 :]
            circular_source = urlopen(dic["html_link"])
            bs = BeautifulSoup(circular_source, "html.parser")
            dic["pdf_link"] = bs.find("td").find("a").attrs["href"]
            for br in row[0].find_all("br"):
                br.replace_with("\n")
            dic["circular_number"] = row[0].text
            dic["date"] = row[1].text
            dic["department"] = row[2].text
            dic["subject"] = row[3].text
            dic["meant_for"] = row[4].text
            latest_circulars.append(dic)
        return latest_circulars
