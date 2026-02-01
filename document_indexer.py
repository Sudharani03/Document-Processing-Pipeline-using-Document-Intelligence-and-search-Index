import json
from typing import List, Dict
from azure_search import AzureSearchHelper

class DocumentIndexer:
    """Handles indexing of parsed documents into Azure AI Search."""

    def __init__(self):
        self.azure_search_helper = AzureSearchHelper()

    def parse_di_output(self, di_output: List[Dict]) -> List[Dict]:
        """Parse Document Intelligence output for indexing."""
        parsed_documents = []
        for page in di_output:
            document = {
                "page_number": str(page["page_number"]),
                "content": page["text"].strip(),
                "tables": json.dumps(page["table_html"]) if page["table_html"] else "",
            }
            parsed_documents.append(document)
        return parsed_documents

    def index_documents(self, parsed_content: List[Dict]) -> bool:
        """Index parsed documents into Azure AI Search."""
        embedded_documents = self.azure_search_helper.get_embeddings(parsed_content)
        self.azure_search_helper.upload_documents_to_index(embedded_documents)
        return True

def parse_documents(di_output: List[Dict]) -> List[Dict]:
    """Wrapper function to parse and prepare documents for indexing."""
    indexer = DocumentIndexer()
    parsed_documents = indexer.parse_di_output(di_output)
    return parsed_documents
