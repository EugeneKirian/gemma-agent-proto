from scripts.tools.tool import Tool, ToolCommand

class SaveFileTool(Tool):           
    def __init__(self):
        super().__init__(
            name="save_file",
            description="To save content to a file, use the following format: <SAVE_FILE file_name=\"filename\">file content</SAVE_FILE>"
        )
    
    def get_command(self, content: str) -> ToolCommand:
        context = content.lower()

        start = context.find("<" + self.get_name())
        end = context.find("</" + self.get_name() + ">")

        if start != -1 and end != -1 and start < end:
            fns = context.find("file_name=\"", start, end)

            if fns != -1:
                name_start = fns + len("file_name=\"")
                name_end = context.find("\"", name_start, end)

                if name_end != -1:
                    name = content[name_start:name_end]

                    true_start = context.find(">", start + 1, end)
                    ctx = content[true_start + 1:end]

                    return SaveFileCommand(name, ctx)

        return None

class SaveFileCommand(ToolCommand):
    def __init__(self, file_name: str, content: str):
        super().__init__(content)
        self.file_name = file_name

    def get_description(self) -> str:
        return "<SAVE_FILE file_name=\"" + self.file_name + "\">" + self.content + "</SAVE_FILE>"

    def call(self) -> str:
        with open(self.file_name, "w") as file:
            file.write(self.content)
        
        return "File saved successfully to " + self.file_name
