class ToolCommand:
    def __init__(self, content: str):
        self.content = content
    
    def get_description(self) -> str:
        return self.content

    def call(self) -> str:
        raise NotImplementedError("call method not implemented for this tool command.")

class Tool:        
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    def get_name(self) -> str:
        return self.name
    
    def get_usage(self) -> str:
        return self.description
    
    def get_command(self, content: str) -> ToolCommand:
        raise NotImplementedError("get_command method not implemented for this tool.")