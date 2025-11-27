import os
import uuid
from minio import Minio
from minio.error import S3Error
from minio.commonconfig import Tags
import io

MINIO_CONFIG = {
    "url": os.getenv('MINIO_URL'),
    "access_key": os.getenv('MINIO_USER'),
    "secret_key": os.getenv('MINIO_PASSWORD'), 
    "secure": False
}

def upload_file_to_minio(file, bucket_name, folder_path)->str:
    try:
        client = Minio(
            MINIO_CONFIG["url"],
            access_key=MINIO_CONFIG["access_key"],
            secret_key=MINIO_CONFIG["secret_key"],
            secure=MINIO_CONFIG.get("secure", False)
        )
        
        # Проверяем подключение
        client.list_buckets()
        print("✅ Подключение к MinIO успешно")
        
    except Exception as e:
        print(f"❌ Ошибка подключения к MinIO: {e}")
        return None
    
    try:
        if not client.bucket_exists(bucket_name):
            client.make_bucket(bucket_name)
        
        original_filename = file.filename
        
        # Формируем путь в MinIO
        if folder_path:
            object_name = f"{folder_path.strip('/')}/{original_filename}"
        else:
            object_name = original_filename
        
        file_uid = str(uuid.uuid4())
        
        # Получаем данные файла из памяти
        file_data = file.read()
        file_size = len(file_data)
        file_stream = io.BytesIO(file_data)
        
        # Загружаем файл в MinIO
        client.put_object(
            bucket_name, 
            object_name, 
            file_stream,
            length=file_size,
            content_type=file.content_type
        )
        
        # Создаем и устанавливаем теги
        tags = Tags()
        tags["file_uid"] = file_uid
        tags["original_filename"] = original_filename
        tags["file_size"] = str(file_size)
        tags["content_type"] = file.content_type or "application/octet-stream"
        
        client.set_object_tags(bucket_name, object_name, tags)
        
        return file_uid
        
    except S3Error as e:
        print(f"❌ Ошибка MinIO: {e}")
        return None
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return None
