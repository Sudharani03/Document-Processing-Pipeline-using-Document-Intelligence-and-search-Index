from azure.storage.blob import BlobServiceClient
import logging
import os
 
 
blob_connection_string = ""
 
 
class AzureBlobConnector:
    """
    A connector class for interacting with Azure Blob Storage.
 
    This class provides methods to perform various operations on Azure Blob Storage,
    such as listing containers, creating containers, uploading files, downloading blobs,
    listing blobs, and deleting blobs.
 
    :param None
 
    Methods
    -------
    :method __init__:
        Initialize the AzureBlobConnector and establish a connection to Azure Blob Storage.
 
    :method list_containers:
        List all containers in the Azure Blob Storage account.
 
    :method create_container:
        Create a new container in the Azure Blob Storage account.
        :param `container_name`: The name of the container to create.
 
    :method upload_file_to_blob:
        Upload a file to a specified container in Azure Blob Storage.
        :param `container_name`: The name of the container to upload the file to.
        :param `blob_name`: The name of the blob to create or overwrite.
        :param `file_path`: The path of the file to upload.
 
    :method download_blob:
        Download a specified blob from a container to a local file path.
        :param `container_name`: The name of the container that contains the blob.
        :param `blob_name`: The name of the blob to download.
        :param `download_path`: The local file path to save the downloaded blob.
 
    :method list_blobs:
        List all blobs in a specified container.
        :param `container_name`: The name of the container to list blobs from.
 
    :method delete_blob:
        Delete a specified blob from a container.
        :param `container_name`: The name of the container that contains the blob.
        :param `blob_name`: The name of the blob to delete.
    """
 
    def __init__(self):
        """
        Initialize the AzureBlobConnector and establish a connection to Azure Blob Storage.
 
        This method sets up the connection to Azure Blob Storage using the provided connection string.
        It creates an instance of BlobServiceClient to interact with the storage account.
 
        """
        logging.debug(f"************************************************************")
        logging.debug(f"***************Azure Blob initialization********************")
        logging.debug(f"************************************************************")
        try:
            self.blob_service_client = BlobServiceClient.from_connection_string(
                blob_connection_string
            )
            logging.debug("Connected to Azure Blob Storage")
        except Exception as e:
            logging.error(f"Failed to connect to Azure Blob Storage: {e}")
 
    def list_containers(self):
        """
        List all containers in the Azure Blob Storage account.
 
        This method retrieves and returns the names of all containers in the Azure Blob Storage account.
 
        :returns: A list of container names.
        :rtype: list
        """
        logging.debug("Listing containers")
        try:
            containers = self.blob_service_client.list_containers()
            logging.debug(f"Listed containers: {containers}")
            container_names = [container["name"] for container in containers]
            logging.debug(f"Container names: {container_names}")
            return container_names
        except Exception as e:
            logging.error(f"Error listing containers: {e}")
 
    def create_container(self, container_name: str):
            """
            Create a new container in the Azure Blob Storage account if it does not already exist.
 
            This method checks if a container with the specified name exists in the Azure Blob Storage account.
            If not, it creates a new container.
 
            `container_name`: The name of the container to create.
            :returns: The client representing the container.
            :rtype: ContainerClient
            """
            container_client = self.blob_service_client.get_container_client(container_name)
            if not container_client.exists():
                try:
                    container_client.create_container()
                    logging.debug(f"Container '{container_name}' created successfully.")
                except Exception as e:
                    logging.error(f"Error creating container '{container_name}': {e}")
                    raise
            else:
                logging.debug(f"Container '{container_name}' already exists.")
            return container_client
 
 
    def upload_file_to_blob(self, container_name: str, blob_name: str, file_data: bytes):
        """
        Upload a file to a specified container in Azure Blob Storage.
 
        This method uploads the file located at the given file path to a blob in the specified container.
 
        `container_name`: The name of the container to upload the file to.
        `blob_name`: The name of the blob to create.
        `file_path`: The path of the file to upload.
        """
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=container_name, blob=blob_name
            )
            blob_client.upload_blob(file_data, overwrite=True)
            # with open(file_path, "rb") as data:
            #     blob_client.upload_blob(data)
            logging.info(f"Blob '{blob_name}' uploaded to container '{container_name}'.")
            print(f"Blob '{blob_name}' uploaded to container '{container_name}'.")
            return True
        except FileNotFoundError:
            logging.error(f"File '{file_data}' not found.")
            return False
        except Exception as e:
            logging.error(f"Error uploading blob '{blob_name}': {e}")
            return False
 
    def download_blob(self, container_name: str, blob_name: str):
        """
        Download a specified blob from a container to a local file path.
 
        This method downloads the specified blob from the given container and saves it to the specified local path.
 
        `container_name`: The name of the container that contains the blob.
        `blob_name`: The name of the blob to download.
        `download_path`: The local file path to save the downloaded blob.
        """
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=container_name, blob=blob_name
            )
            # with open(download_path, "wb") as download_file:
            #     download_file.write(blob_client.download_blob().readall())
            blob_data = blob_client.download_blob().readall()
            print(
                f"Blob '{blob_name}' downloaded from container '{container_name}'."
            )
            return blob_data
        except Exception as e:
            logging.error(f"Error downloading blob '{blob_name}': {e}")
     
           
    def list_blobs(self, container_name: str):
        """
        List all blobs in a specified container.
 
        This method retrieves and returns the names of all blobs within the specified container.
 
        `container_name`: The name of the container to list blobs from.
        :returns: A list of blob names.
        :rtype: list
        """
        try:
            container_client = self.blob_service_client.get_container_client(
                container_name
            )
            blobs = container_client.list_blobs()
            blob_list = [blob.name for blob in blobs]
            logging.debug(f"Blobs in container '{container_name}': {blob_list}")
            return blob_list
        except Exception as e:
            logging.error(f"Error listing blobs in container '{container_name}': {e}")
   
 
    def delete_blob(self, container_name: str, blob_name: str):
        """
        Delete a specified blob from a container.
 
        This method deletes the specified blob from the given container in Azure Blob Storage.
 
        `container_name`: The name of the container that contains the blob.
        `blob_name`: The name of the blob to delete.
        """
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=container_name, blob=blob_name
            )
            blob_client.delete_blob()
            logging.debug(f"Blob '{blob_name}' deleted from container '{container_name}'.")
        except Exception as e:
            logging.error(f"Error deleting blob '{blob_name}': {e}")
   
   
   
    def check_file_exists_in_blob(self, container_name, blob_path):
        try:
            container_client = self.blob_service_client.get_container_client(container_name)
            blob_client = container_client.get_blob_client(blob_path)
            return blob_client.exists()
        except Exception as e:
            logging.error(f"Error checking if blob exists: {e}")
            return False
       
   
    def download_file_from_blob(self, container_name: str, blob_name: str, download_file_path: str):
        try:
            blob_client = self.blob_service_client.get_blob_client(container=container_name, blob=blob_name)
           
            with open(download_file_path, "wb") as download_file:
                download_file.write(blob_client.download_blob().readall())
           
            print(f"Downloaded {blob_name} to {download_file_path}")
            return True
        except Exception as e:
            print(f"Error downloading file from blob: {str(e)}")
            return False
       
    def upload_file_to_blob_with_metadata(self, container_name: str, blob_name: str, file_path: str, metadata: dict = None):
        """
        Upload a file to a specified container in Azure Blob Storage.
 
        This method uploads the file located at the given file path to a blob in the specified container.
 
        `container_name`: The name of the container to upload the file to.
        `blob_name`: The name of the blob to create.
        `file_path`: The path of the file to upload.
        `metadata`: A dictionary of metadata to set for the blob.
        """
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=container_name, blob=blob_name
            )
            with open(file_path, "rb") as data:
                blob_client.upload_blob(data, metadata=metadata)
            logging.debug(f"Blob '{blob_name}' uploaded to container '{container_name}'.")
            return True
        except FileNotFoundError:
            logging.error(f"File '{file_path}' not found.")
            return False
        except Exception as e:
            logging.error(f"Error uploading blob '{blob_name}': {e}")
            return False