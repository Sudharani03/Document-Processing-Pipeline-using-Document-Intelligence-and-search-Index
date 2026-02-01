# Azure Document Extraction & Indexing Pipeline

This repository contains an end-to-end, event-driven **document extraction, processing, embedding, and indexing pipeline** built using **Azure serverless services**.  
The pipeline enables **hybrid search (keyword + vector search)** over heterogeneous document formats using **Azure Document Intelligence**, **Azure Functions**, **Azure Blob Storage**, and **Azure AI Search**.

---

## High-Level Overview

**Input**
- A ZIP file containing documents of different formats:
  - `.pdf`
  - `.docx`
  - `.pptx`
  - `.txt`
  - etc.

**Output**
- Page-wise extracted text
- Vector embeddings
- Hybrid-search–enabled Azure AI Search index

---

## Architecture & Processing Flow

The pipeline is fully **event-driven** using Azure Blob Storage triggers.

### Step 1: ZIP Upload
- A ZIP file is uploaded to an Azure Blob container via a backend API.
- This upload triggers **Function App 1**.

### Step 2: ZIP Extraction & Document Conversion
- **Function App 1** executes `zip_extraction_and_conversion.py`
- Responsibilities:
  - Extracts all files from the ZIP
  - Converts all supported document formats into **PDF**
  - (Required because Azure Document Intelligence currently supports PDF extraction)
  - Uploads converted PDFs to Azure Blob Storage

### Step 3: Document Intelligence Extraction
- Upload of PDFs triggers **Function App 2**
- Responsibilities:
  - Calls **Azure Document Intelligence – Prebuilt Layout Model**
  - Extracts text and layout information
  - Stores **page-wise extracted content** in Blob Storage

### Step 4: Indexing & Embedding
- Upload of extracted text triggers **Function App 3**
- Responsibilities:
  - Creates an Azure AI Search index (if not already present)
  - Generates embeddings for extracted content
  - Uploads:
    - Vector embeddings
    - Document metadata (file name, page number, etc.)
  - Enables **hybrid search (keyword + vector)**

---

## Azure Services Used

- **Azure Document Intelligence** – Document text extraction
- **Azure Blob Storage** – ZIPs, converted PDFs, extracted text storage
- **Azure Functions** – Event-driven processing pipeline
- **Azure AI Search** – Indexing and hybrid search
- **Azure OpenAI / Embedding Model** – Vector embedding generation

---

## Configuration

All service endpoints and credentials are managed through `config.yaml`.

Update this file with:
- Azure Blob Storage connection string
- Document Intelligence endpoint and key
- Azure AI Search endpoint and key
- Embedding model details

Refer to `config.yaml` for the required configuration fields.

---

## How to Execute the Pipeline

### 1. Azure Subscription
Ensure you have an Azure subscription with the following services provisioned:
- Azure Document Intelligence
- Azure Blob Storage
- Azure Functions
- Azure AI Search

---

### 2. Update Configuration
- Fill in all required values in `config.yaml`

---

### 3. Deploy Function Apps
1. Install the **Azure Resources** extension in VS Code
2. Sign in and select your Azure subscription
3. Deploy the Function App code using the **Deploy to Function App** option in VS Code

---

### 4. Trigger the Pipeline
- Upload a ZIP file containing documents to the configured Blob container
- This automatically triggers the entire pipeline

---

### 5. Monitor Execution
- Monitor logs for each Function App via:
  - Azure Portal
  - VS Code output logs
- Track execution across:
  - ZIP extraction
  - Document conversion
  - Document Intelligence extraction
  - Indexing and embedding

---

### 6. Verify Output
- Navigate to **Azure AI Search**
- Inspect the created search index:
  - Document metadata
  - Page-wise extracted text
  - Vector embeddings
- The index is now ready for **hybrid search queries**

---

## Key Features

- Event-driven serverless architecture
- Supports multiple document formats
- Automatic PDF normalization
- Page-level text extraction
- Hybrid keyword + vector search
- Fully scalable using Azure managed services

---

## Notes & Best Practices

- Configure Function App timeouts appropriately for large ZIP files
- Monitor Azure Document Intelligence quotas and limits
- Add retry logic for external service calls if required
- Index naming can be customized per document batch

---