import os

from scripts.tools.tool import Tool, ToolCommand

class DoneTool(Tool):            
    def __init__(self):
        super().__init__(
            name="done",
            description="To indicate that the response sequence is complete and there are no more tools to use or questions to ask, use the following command: <DONE>"
        )
    
    def get_command(self, content: str) -> ToolCommand:
        context = content.lower()

        if context.find("<" + self.get_name() + ">") != -1:
            return DoneCommand()
        
        return None

class DoneCommand(ToolCommand):
    def __init__(self):
        super().__init__("")

    def get_description(self) -> str:
        return "<DONE>"

    def call(self) -> str:
        os._exit(0)
