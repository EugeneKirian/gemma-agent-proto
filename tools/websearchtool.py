import requests
import json
from dataclasses import dataclass

from scripts.tools.tool import Tool, ToolCommand

class WebSearchTool(Tool):        
    def __init__(self):
        super().__init__(
            name="web_search",
            description="To perform web search, use the following format: <WEB_SEARCH>search query</WEB_SEARCH>"
        )

    def get_command(self, content: str) -> ToolCommand:
        context = content.lower()

        start = context.find("<" + self.get_name() + ">")
        end = context.find("</" + self.get_name() + ">")

        if start != -1 and end != -1 and start < end:
            query = content[start + len(self.get_name()) + 2:end]

            if query.strip() != "":
                return WebSearchCommand(query)
        
        return None

@dataclass
class SearchResult:
    Title: str
    URL: str

class WebSearchCommand(ToolCommand):
    def __init__(self, query: str):
        super().__init__(content=query)
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36 Edg/146.0.0.0"

    def get_description(self) -> str:
        return "<WEB_SEARCH>" + self.content + "</WEB_SEARCH>"
    
    def extract_results_array(self, body: str) -> str:
        # Find the start of the web search block
        webStart = body.find('web:{type:"search"')
        if webStart == -1:
            return ""
        
        # Within that block, find results:[
        resultsKey = "results:["
        resultsStart = body[webStart:].find(resultsKey)
        if resultsStart == -1:
            return ""
        
        # Position of the opening [ of the array
        arrayStart = webStart + resultsStart + len(resultsKey) - 1

        # Scan forward tracking brackets to find the complete array
        depth = 0
        for i in range(arrayStart, len(body)):
            if body[i] == '[':
                depth += 1
            elif body[i] == ']':
                depth -= 1
                if depth == 0:
                    return body[arrayStart : i+1]
                
        return ""

    # parse_results parses the non-standard JS object array into Content objects.
    # The array elements use unquoted keys (JS object literals), so we use a
    # best-effort field extraction approach.
    def parse_results(self, array: str) -> list[SearchResult]:
        # Try standard JSON first (Brave may emit valid JSON in some responses)
        try:
            items = json.loads(array)
            return [SearchResult(Title=item.get("title", ""), URL=item.get("url", "")) for item in items]
        except json.JSONDecodeError:
            pass

        # Fall back: extract title and url fields by scanning each object
        results: list[SearchResult] = []

        # Split on top-level object boundaries
        depth = 0
        start = -1
        for i, ch in enumerate(array):
            if ch == '{':
                if depth == 0:
                    start = i
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0 and start != -1:
                    obj = array[start : i+1]
                    url = self.extract_field(obj, "url")
                    title = self.extract_field(obj, "title")
                    if url:
                        results.append(SearchResult(Title=title, URL=url))
                    start = -1
        
        return results

    def extract_field(self, obj: str, key: str) -> str:
        # Extract field finds the value of a given key in a JS/JSON object string.
        # Handles both quoted string values (e.g. key:"value").
        patterns = [f'"{key}":"', f"{key}:\""]
        for pattern in patterns:
            idx = obj.find(pattern)
            if idx != -1:
                value_start = idx + len(pattern)
                # Find closing quote, respecting escaped quotes
                for i in range(value_start, len(obj)):
                    if obj[i] == '"' and (i == 0 or obj[i-1] != '\\'):
                        return obj[value_start:i]
        return ""

    def call(self) -> str:
        url = "https://search.brave.com/search?q=" + requests.utils.quote(self.content) + "&source=web"
        
        custom_headers = {
            'User-Agent': self.user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Encoding': 'gzip, deflate',
            'Accept-Language': 'en-US,en;q=0.9',
            'sec-ch-ua': '"Chromium";v="146", "Not-A.Brand";v="24", "Microsoft Edge";v="146"'
        }   

        response = requests.get(url, headers=custom_headers)

        if response.status_code == 200:
            results = self.parse_results(self.extract_results_array(response.text))
            return "[" + ",\n".join(["{\"Title\": \""  + r.Title + "\", \"URL\": \"" + r.URL + "\"}" for r in results]) + " ]"
        
        return "Web search failed with status code: " + str(response.status_code)
