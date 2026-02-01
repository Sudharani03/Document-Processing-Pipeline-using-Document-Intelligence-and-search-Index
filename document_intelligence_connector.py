import os
import io
import json
import logging
import yaml
from typing import List, Dict
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.core.credentials import AzureKeyCredential
from azure.storage.blob import BlobServiceClient

def load_config(config_path: str = "config.yaml") -> dict:
    """Loads YAML configuration."""
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)
    

class DocumentIntelligenceConnector:
    """
    Handles communication with Azure Document Intelligence endpoint
    using the prebuilt-layout model to extract text and tables from documents.
    """

    def __init__(self):
        
        
        config = load_config()
        doc_cfg = config["document_intelligence"]

        self.endpoint = doc_cfg["di_endpoint"]
        self.api_key = doc_cfg["di_key"]
        # self.api_version = doc_cfg.get("api_version", "2024-12-01-preview")

        self.client = DocumentIntelligenceClient(
            endpoint=self.endpoint,
            credential=AzureKeyCredential(self.api_key),
            # api_version=self.api_version
        )
        

    def extract_content(self, blob_name: str, file_stream: io.BytesIO) -> List[Dict]:
        """
        Extracts text and tables from a document using the prebuilt-layout model.
        Returns structured data (page-wise).
        """
        logging.info(f"🧠 Running Document Intelligence extraction for: {blob_name}")

        try:
            poller = self.client.begin_analyze_document(
                model_id="prebuilt-layout",
                analyze_request=file_stream,
                content_type="application/octet-stream"
            )
            result = poller.result()
        except Exception as e:
            logging.error(f"❌ Document Intelligence API call failed: {str(e)}")
            raise

        extracted_pages = []
        for page_idx, page in enumerate(result.pages, start=1):
            # Extract text
            text_lines = [line.content for line in page.lines] if page.lines else []
            page_text = "\n".join(text_lines)

            # Extract tables
            page_tables = []
            if result.tables:
                for table in result.tables:
                    if table.bounding_regions and table.bounding_regions[0].page_number == page_idx:
                        html_table = self._convert_table_to_html(table)
                        page_tables.append(html_table)

            extracted_pages.append({
                "page_number": page_idx,
                "text": page_text,
                "table_html": page_tables
            })

        logging.info(f"✅ Extraction complete for {blob_name}. Total pages: {len(extracted_pages)}")
        return extracted_pages

    def _convert_table_to_html(self, table) -> str:
        """Converts a table object into an HTML representation."""
        html = "<table border='1'>"
        max_col = max([cell.column_index for cell in table.cells]) + 1 if table.cells else 0
        max_row = max([cell.row_index for cell in table.cells]) + 1 if table.cells else 0

        for row_idx in range(max_row):
            html += "<tr>"
            for col_idx in range(max_col):
                cell = next(
                    (c for c in table.cells if c.row_index == row_idx and c.column_index == col_idx),
                    None
                )
                if cell:
                    html += f"<td>{cell.content}</td>"
                else:
                    html += "<td></td>"
            html += "</tr>"
        html += "</table>"
        return html


class DocumentIntelligenceProcessor:
    """
    Orchestrates the document processing pipeline:
    - Reads input blob (trigger)
    - Calls Document Intelligence for extraction
    - Builds pagemap.json
    - Uploads result JSON to output blob path
    """

    def __init__(self):
        # Use the Azure Functions Storage connection
        config = load_config()
        storage_cfg = config["azure_blob"]

        self.connection_string = storage_cfg["connection_string"]
        self.blob_service_client = BlobServiceClient.from_connection_string(self.connection_string)
        self.doc_int_connector = DocumentIntelligenceConnector()

    def process_blob(self, blob_name: str, blob_data: bytes):
        """
        Handles processing of a single file uploaded to blob:
        1. Extracts text and tables
        2. Builds pagemap.json
        3. Uploads JSON to <project_id>/extracted_json/
        """
        logging.info(f"📄 Processing blob: {blob_name}")

        # Parse project_id from blob path
        path_parts = blob_name.split("/")
        try:
            project_id_index = path_parts.index("output_zip_files") + 1
            project_id = path_parts[project_id_index]
        except (ValueError, IndexError):
            raise ValueError(f"Could not extract project_id from blob path: {blob_name}")

        # Run document extraction
        extracted_pages = self.doc_int_connector.extract_content(blob_name, io.BytesIO(blob_data))
        if not extracted_pages:
            logging.warning(f"No pages extracted for blob: {blob_name}")
            return

        # Build structured pagemap.json
        pagemap = []
        for page in extracted_pages:
            pagemap.append({
                "page_number": page["page_number"],
                "text": page["text"],
                "table_html": page["table_html"]
            })

        # Define output JSON path
        doc_name = os.path.splitext(os.path.basename(blob_name))[0]
        json_filename = f"{project_id}_{doc_name}_extracted_json.json"
        output_container = "projects/output_zip_files"
        output_blob_path = f"{project_id}/extracted_json/{json_filename}"

        # Upload pagemap.json to blob storage
        self.upload_json_to_blob(output_container, output_blob_path, pagemap)
        logging.info(f"✅ Uploaded pagemap.json to blob: {output_blob_path}")

    def upload_json_to_blob(self, container: str, blob_path: str, data):
        """Uploads the generated JSON to blob storage."""
        try:
            container_client = self.blob_service_client.get_container_client(container)
            container_client.upload_blob(
                name=blob_path,
                data=json.dumps(data, ensure_ascii=False, indent=4),
                overwrite=True
            )
            logging.info(f"📤 JSON successfully uploaded: {blob_path}")
        except Exception as e:
            logging.error(f"❌ Failed to upload JSON to blob: {e}")
            raise
