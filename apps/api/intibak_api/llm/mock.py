class MockLLMProvider:
    name = "mock"

    def __init__(self) -> None:
        self.last_prompt: str | None = None

    def complete(self, prompt: str) -> str:
        self.last_prompt = prompt
        return "MOCK_COMPLETION"
