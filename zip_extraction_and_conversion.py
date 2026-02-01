import logging
import os
import zipfile
import tempfile
from docx import Document
from fpdf import FPDF
from PIL import Image
import subprocess

from BlobManager import AzureBlobConnector


class ZipExtractionAndConversion:
    """
    Handles extraction of ZIP files and conversion of contained files to PDF.
    Uses AzureBlobConnector for all blob interactions.

    Expected paths:
      Input:  projects/input_zip_files/{project_id}/{zip_filename}
      Output: projects/extracted_zips/{project_id}/{converted_filename.pdf}
    """

    def __init__(self, config_data=None):
        # Optional config data (if passed from function_app.py)
        self.config = config_data
        self.container_name = "projects"
        self.input_folder = "input_zip_files"
        self.output_folder = "extracted_zips"

        # Initialize Azure blob connector
        self.blob_connector = AzureBlobConnector()

    # ------------------------------------------------------
    # File Conversion Logic
    # ------------------------------------------------------
    
    def convert_docx_to_pdf(self, input_path, output_path):
            try:
                soffice_path = r"C:\Program Files\LibreOffice\program\soffice.exe"
                if not os.path.exists(soffice_path):
                    raise FileNotFoundError("LibreOffice executable not found at expected path.")

                output_dir = os.path.dirname(output_path)
                os.makedirs(output_dir, exist_ok=True)

                cmd = [
                    soffice_path,
                    "--headless",
                    "--convert-to", "pdf",
                    "--outdir", output_dir,
                    input_path
                ]

                logging.info(f"Running command: {' '.join(cmd)}")

                result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

                if result.returncode != 0:
                    logging.error(f"LibreOffice conversion failed: {result.stderr}")
                    return None

                converted_file = os.path.join(
                    output_dir,
                    os.path.splitext(os.path.basename(input_path))[0] + ".pdf"
                )

                if os.path.exists(converted_file):
                    logging.info(f"✅ Successfully converted using LibreOffice: {converted_file}")
                    return converted_file
                else:
                    logging.error(f"❌ Expected PDF not found: {converted_file}")
                    return None

            except Exception as e:
                logging.error(f"❌ Error during conversion: {e}")
                return None

    
    def convert_to_pdf(self, input_path, output_path):
        """
        Converts supported files (.txt, .docx, .png, .jpg) to PDF format using UTF-8 safe fpdf2.
        """
        ext = os.path.splitext(input_path)[1].lower()

        try:
            if ext == ".txt":
                with open(input_path, "r", encoding="utf-8", errors="ignore") as f:
                    text = f.read()
                pdf = FPDF()
                pdf.add_page()
                pdf.set_font("Helvetica", size=12)
                pdf.multi_cell(0, 10, text)
                pdf.output(output_path)

            # elif ext == ".docx":
            #     doc = Document(input_path)
            #     pdf = FPDF()
            #     pdf.add_page()
            #     pdf.set_font("Helvetica", size=12)
            #     for para in doc.paragraphs:
            #         text = para.text.encode("utf-8", errors="ignore").decode("utf-8")
            #         pdf.multi_cell(0, 8, text)
            #     pdf.output(output_path)
            
            elif ext == ".docx":
                return self.convert_docx_to_pdf(input_path, output_path)
            
            elif ext in [".png", ".jpg", ".jpeg"]:
                image = Image.open(input_path)
                image = image.convert("RGB")
                image.save(output_path, "PDF")

            else:
                logging.warning(f"Unsupported file type: {ext}, skipping conversion.")
                return None

            logging.info(f"✅ Converted {input_path} → {output_path}")
            return output_path

        except Exception as e:
            logging.error(f"❌ Error converting {input_path} to PDF: {e}")
            return None

    # ------------------------------------------------------
    # ZIP Extraction and Upload Logic
    # ------------------------------------------------------
    def extract_and_process_zip(self, zip_bytes: bytes, blob_name: str):
        """
        Extracts ZIP file, converts supported files to PDF,
        uploads results to output folder in same container.
        """

        # Determine project_id from the blob path convention
        # Example blob_name: input_zip_files/12345/mydata.zip
        # parts = blob_name.split("/")
        # if len(parts) < 3:
        #     raise ValueError(f"Unexpected blob path format: {blob_name}")
        # project_id = parts[1]  # input_zip_files/{project_id}/<zipfile>
        # project_id = "CCCP"

        with tempfile.TemporaryDirectory() as tmp_dir:
            zip_path = os.path.join(tmp_dir, os.path.basename(blob_name))
            with open(zip_path, "wb") as f:
                f.write(zip_bytes)

            # Extract ZIP
            with zipfile.ZipFile(zip_path, "r") as zip_ref:
                zip_ref.extractall(tmp_dir)
                extracted_files = zip_ref.namelist()
                logging.info(f"📂 Extracted files: {extracted_files}")

            # Process each extracted file
            for root, _, files in os.walk(tmp_dir):
                for file in files:
                    if file.endswith(".zip"):
                        continue  # Skip nested zips if any

                    input_file_path = os.path.join(root, file)
                    base_name = os.path.splitext(file)[0]
                    pdf_output_path = os.path.join(tmp_dir, f"{base_name}.pdf")

                    # Convert if supported
                    converted_path = self.convert_to_pdf(input_file_path, pdf_output_path)

                    # Decide upload file (converted or original)
                    upload_file_path = converted_path if converted_path else input_file_path
                    blob_name_out = f"document_parsing/{self.output_folder}/{os.path.basename(upload_file_path)}"

                    # Upload to Azure Blob
                    try:
                        with open(upload_file_path, "rb") as data:
                            file_bytes = data.read()
                        self.blob_connector.upload_file_to_blob(
                            container_name=self.container_name,
                            blob_name=blob_name_out,
                            file_data=file_bytes
                        )
                        logging.info(f"📤 Uploaded {blob_name_out}")
                    except Exception as e:
                        logging.error(f"❌ Failed to upload {upload_file_path}: {e}", exc_info=True)

            logging.info(f"✅ Completed processing ZIP for project ")
