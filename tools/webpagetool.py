from bs4 import BeautifulSoup
import requests
from urllib.parse import urlparse

from scripts.tools.tool import Tool, ToolCommand

class WebPageTool(Tool):        
    def __init__(self):
        super().__init__(
            name="web_page",
            description="To retrieve the content of a web page, use the following format: <WEB_PAGE>URL</WEB_PAGE>"
        )

    def is_valid_structure(self, url) -> bool:
        try:
            result = urlparse(url)
            # Check if both scheme (e.g., http, https) and netloc (domain) are present
            return all([result.scheme, result.netloc])
        except AttributeError:
            return False
        except ValueError:
            # Handles cases with unmatched square brackets in netloc, etc.
            return False
    
    def get_command(self, content: str) -> ToolCommand:
        context = content.lower()

        start = context.find("<" + self.get_name() + ">")
        end = context.find("</" + self.get_name() + ">")

        if start != -1 and end != -1 and start < end:
            uri = content[start + len(self.get_name()) + 2:end]

            if uri.strip() != "" and self.is_valid_structure(uri):
                return WebPageCommand(uri)
        
        return None

class WebPageCommand(ToolCommand):
    def __init__(self, url: str):
        super().__init__(content=url)
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"

    def get_description(self) -> str:
        return "<WEB_PAGE>" + self.content + "</WEB_PAGE>"

    def call(self) -> str:       
        custom_headers = {
            'User-Agent': self.user_agent,
            'Accept': 'text/html'
        }
             
        response = requests.get(self.content, headers=custom_headers)

        if response.status_code != 200:
            return "Failed to retrieve the web page. Status code: " + str(response.status_code)
        
        soup = BeautifulSoup(response.text, "html.parser")

        # Extract all text
        result = soup.get_text(separator=" ", strip=True).replace("\r", " ").replace("\n", " ")

        while "  " in result:
            result = result.replace("  ", " ")
        
        return result
