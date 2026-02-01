import azure.functions as func
import logging
import os
import tempfile
import json
from azure.storage.blob import BlobServiceClient
import yaml
from zip_extraction_and_conversion import ZipExtractionAndConversion
# from document_intelligence_connector import DocumentIntelligenceProcessor, DocumentIntelligenceConnector
from document_intelligence import DocumentIntelligenceProcessor
from document_indexer import DocumentIndexer, parse_documents

def load_config():
    with open("config.yaml", "r") as file:
        config = yaml.load(file, Loader=yaml.SafeLoader)
    return config

config_data = load_config()



app = func.FunctionApp()

# Initialize global clients
BLOB_CONN_STR = config_data["azure_blob"]["connection_string"]
blob_service_client = BlobServiceClient.from_connection_string(BLOB_CONN_STR)
processor = DocumentIntelligenceProcessor()


@app.blob_trigger(arg_name="myblob", path="projects/document_parsing/input_zip_files/{name}",
                               connection="blbtestingstudiodev_STORAGE") 
def zip_extraction_and_conversion(myblob: func.InputStream):
    blob_name = myblob.name
    blob_size = myblob.length
    logging.info(f"📦 Blob Trigger Fired — Name: {blob_name}, Size: {blob_size} bytes")

    try:
        # ✅ Initialize handler
        handler = ZipExtractionAndConversion()

        # ✅ Read blob bytes
        zip_bytes = myblob.read()
        filename = os.path.basename(blob_name)

        # ✅ Process and extract ZIP contents
        handler.extract_and_process_zip(zip_bytes, filename)
        logging.info(f"✅ Successfully extracted and converted: {filename}")

    except Exception as e:
        logging.error(f"❌ Error processing blob {blob_name}: {str(e)}", exc_info=True)
        raise



@app.blob_trigger(arg_name="myblob", path="projects/document_parsing/extracted_zips/{name}",
                               connection="blbtestingstudiodev_STORAGE") 
def Document_intelligence_blob_trigger(myblob: func.InputStream):
    blob_name = myblob.name
    blob_size = myblob.length
    logging.info(f"📘 [DI Trigger] PDF Detected: {blob_name}, Size: {blob_size} bytes")

    try:
        # Trigger PDF extraction and upload results to di_outputs/
        processor.process_blob(blob_name, myblob.read())
        logging.info(f"✅ Document Intelligence extraction completed for: {blob_name}")
    except Exception as e:
        logging.error(f"❌ Error processing blob {blob_name}: {e}", exc_info=True)
        raise




@app.blob_trigger(arg_name="myblob", path="projects/document_parsing/di_outputs/{name}",
                               connection="blbtestingstudiodev_STORAGE") 
def document_indexing_blob_trigger(myblob: func.InputStream):
    logging.info(f"Python blob trigger function processed blob"
                f"Name: {myblob.name}"
                f"Blob Size: {myblob.length} bytes")
    blob_name = myblob.name
    blob_data = myblob.read().decode('utf-8')
    di_output = json.loads(blob_data)
    logging.info(f"Processing DI output: {blob_name}")

    try:
        parsed_documents = parse_documents(di_output)
        logging.info(f"Number of pages parsed: {len(parsed_documents)}")

        indexer = DocumentIndexer()
        success = indexer.index_documents(parsed_documents)
        if success:
            logging.info("Documents indexed successfully.")
        else:
            logging.info("Failed to index documents.")
    except Exception as e:
        logging.info(f"Error: {str(e)}")
        raise
