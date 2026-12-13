from enum import Enum

class LLMProviderEnum(Enum):
    OPENAI = "OPENAI"
    COHERE = "COHERE"

class OpenAIEnums(Enum):
    SYSTEM = "system"
    ASSISTANT = "assistant"
    USER = "user"

class CoHereEnums(Enum):
    SYSTEM = "system"
    ASSISTANT = "assistant"
    USER = "user"

    DOCUMENT = "search_document"
    QUERY = "search_query"

class DocumentTypeEnum(Enum):
    DOCUMENT = "document"
    QUERY = "query"


