from scripts.tools.tool import Tool, ToolCommand

class QuestionTool(Tool):        
    def __init__(self):
        super().__init__(
            name="question",
            description="To ask a question, use the following format: <QUESTION>question to the user</QUESTION>"
        )

    def get_command(self, content: str) -> ToolCommand:
        context = content.lower()

        start = context.find("<" + self.get_name() + ">")
        end = context.find("</" + self.get_name() + ">")

        if start != -1 and end != -1 and start < end:
            question = content[start + len(self.get_name()) + 2:end]
            return QuestionCommand(question)
        
        return None

class QuestionCommand(ToolCommand):
    def __init__(self, question: str):
        super().__init__(question)

    def get_description(self) -> str:
        return "<QUESTION>" + self.content + "</QUESTION>"

    def call(self) -> str:
        print("QUESTION: " + self.content)
        return input("ANSWER: ")
