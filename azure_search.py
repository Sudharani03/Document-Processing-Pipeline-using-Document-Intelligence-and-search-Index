import os
import yaml
import json
from typing import List, Dict
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    AzureOpenAIVectorizer,
    AzureOpenAIVectorizerParameters,
    HnswAlgorithmConfiguration,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    VectorSearch,
    VectorSearchProfile,
)
from azure.search.documents.models import VectorizableTextQuery
from openai import AzureOpenAI

def load_config(config_path: str = "config.yaml"):
    """Loads YAML configuration."""
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

config = load_config()

class AzureSearchHelper:
    def __init__(self):
        """Initialize Azure Search and OpenAI clients."""
        self.AZURE_OPENAI_ENDPOINT = config["azure_openai"]["AZURE_OPENAI_CHAT_ENDPOINT"]
        self.AZURE_OPENAI_KEY = config["azure_openai"]["AZURE_OPENAI_CHAT_KEY"]
        self.AZURE_OPENAI_VERSION = config["azure_openai"]["AZURE_OPENAI_VERSION"]
        self.AZURE_OPENAI_EMBEDDING_DEPLOYMENT = config["azure_openai"]["AZURE_OPENAI_EMBEDDING_DEPLOYMENT"]
        self.AZURE_OPENAI_EMBEDDING_MODEL = config["azure_openai"]["AZURE_OPENAI_EMBEDDING_MODEL"]
        self.AZURE_OPENAI_EMBEDDING_DIMENSIONS = config["azure_openai"]["AZURE_OPENAI_EMBEDDING_DIMENSIONS"]

        self.AZURE_SEARCH_SERVICE_ENDPOINT = config["azure_search"]["AZURE_SEARCH_SERVICE_ENDPOINT"]
        self.AZURE_SEARCH_INDEX_NAME = config["azure_search"]["AZURE_SEARCH_INDEX_NAME"]
        self.AZURE_SEARCH_API_KEY = config["azure_search"]["AZURE_SEARCH_API_KEY"]

        self.azure_openai_client = self._initialize_openai_client()
        self.azure_index_client = self._initialize_index_client()
        self.azure_search_client = self._initialize_search_client()
        self._create_index()

    def _initialize_openai_client(self):
        """Initialize Azure OpenAI client."""
        return AzureOpenAI(
            api_version=self.AZURE_OPENAI_VERSION,
            azure_endpoint=self.AZURE_OPENAI_ENDPOINT,
            api_key=self.AZURE_OPENAI_KEY,
        )

    def _initialize_index_client(self):
        """Initialize Azure Search Index client."""
        return SearchIndexClient(
            endpoint=self.AZURE_SEARCH_SERVICE_ENDPOINT,
            credential=AzureKeyCredential(self.AZURE_SEARCH_API_KEY),
        )

    def _initialize_search_client(self):
        """Initialize Azure Search client."""
        return SearchClient(
            endpoint=self.AZURE_SEARCH_SERVICE_ENDPOINT,
            index_name=self.AZURE_SEARCH_INDEX_NAME,
            credential=AzureKeyCredential(self.AZURE_SEARCH_API_KEY),
        )

    def _get_fields(self):
        """Define fields for the search index."""
        return [
            SearchField(name="id", type=SearchFieldDataType.String, key=True),
            SearchField(name="page_number", type=SearchFieldDataType.String, searchable=True, filterable=True, sortable=True),
            SearchField(name="content", type=SearchFieldDataType.String, searchable=True),
            SearchField(name="tables", type=SearchFieldDataType.String),
            SearchField(
                name="content_vector",
                type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                searchable=True,
                vector_search_dimensions=self.AZURE_OPENAI_EMBEDDING_DIMENSIONS,
                vector_search_profile_name="myHnswProfile",
            ),
        ]

    def _get_vector_search(self):
        """Define vector search configuration."""
        return VectorSearch(
            algorithms=[HnswAlgorithmConfiguration(name="myHnsw")],
            profiles=[VectorSearchProfile(name="myHnswProfile", algorithm_configuration_name="myHnsw",vectorizer_name="myVectorizer",)],
            vectorizers=[
                AzureOpenAIVectorizer(
                    vectorizer_name="myVectorizer",
                    parameters=AzureOpenAIVectorizerParameters(
                        resource_url=self.AZURE_OPENAI_ENDPOINT,
                        deployment_name=self.AZURE_OPENAI_EMBEDDING_DEPLOYMENT,
                        api_key=self.AZURE_OPENAI_KEY,
                        model_name=self.AZURE_OPENAI_EMBEDDING_MODEL,
                    ),
                )
            ],
        )

    def _create_index(self):
        """Create or update the search index."""
        fields = self._get_fields()
        vector_search = self._get_vector_search()
        index = SearchIndex(
            name=self.AZURE_SEARCH_INDEX_NAME,
            fields=fields,
            vector_search=vector_search,
        )
        self.azure_index_client.create_or_update_index(index)
        print(f"Index '{self.AZURE_SEARCH_INDEX_NAME}' created or updated.")

    def get_embeddings(self, documents: List[Dict]):
        """Generate embeddings for documents."""
        contents = [doc["content"] for doc in documents]
        response = self.azure_openai_client.embeddings.create(
            input=contents,
            model=self.AZURE_OPENAI_EMBEDDING_MODEL,
        )
        embeddings = [item.embedding for item in response.data]

        embedded_documents = []
        for i, doc in enumerate(documents):
            embedded_doc = {
                **doc,
                "id": f"{doc['page_number']}_{i}",
                "content_vector": embeddings[i],
            }
            embedded_documents.append(embedded_doc)
        return embedded_documents

    def upload_documents_to_index(self, documents: List[Dict]):
        """Upload documents to the search index."""
        self.azure_search_client.upload_documents(documents=documents)
        print(f"Uploaded {len(documents)} documents to the index.")

    def hybrid_search(self, query: str, top_k: int = 10) -> List[Dict]:
        """Perform a hybrid search using text and vector queries."""
        vector_query = VectorizableTextQuery(
            text=query,
            k_nearest_neighbors=top_k,
            fields="content_vector",
        )
        results = self.azure_search_client.search(
            search_text=query,
            vector_queries=[vector_query],
            top=top_k,
            select=["id", "page_number", "content", "tables"],
        )
        search_results = []
        for result in results:
            search_results.append({
                "id": result["id"],
                "page_number": result["page_number"],
                "content": result["content"],
                "tables": result["tables"],
                "score": result["@search.score"],
            })
        return search_results
