import os
import uuid
from minio import Minio
from minio.error import S3Error
from minio.commonconfig import Tags
import io
from ..utils.extensions import logger


MINIO_CONFIG = {
    "url": os.getenv('MINIO_URL'),
    "access_key": os.getenv('MINIO_USER'),
    "secret_key": os.getenv('MINIO_PASSWORD'), 
    "secure": False
}


def upload_file(file, bucket_name, folder_path, time)->str:
    try:
        client = Minio(
            MINIO_CONFIG["url"],
            access_key=MINIO_CONFIG["access_key"],
            secret_key=MINIO_CONFIG["secret_key"],
            secure=MINIO_CONFIG.get("secure", False)
        )
        
        # Проверяем подключение
        client.list_buckets()
        logger.info("✅ Подключение к MinIO успешно")
        
    except Exception as e:
        logger.exception(f"❌ Ошибка подключения к MinIO: {e}")
        return None
    
    try:
        safe_bucket_name = make_it_safe(bucket_name)
        
        if not client.bucket_exists(safe_bucket_name):
            client.make_bucket(safe_bucket_name)
        
        original_filename = file.filename
        
        if folder_path:
            safe_folder_path = make_it_safe( folder_path.strip('/') )
            object_name = f"{safe_folder_path}/{original_filename}"
        else:
            object_name = original_filename
        
        file_uid = str(uuid.uuid4())
        
        # Получаем данные файла из памяти
        file_data = file.read()
        file_size = len(file_data)
        file_stream = io.BytesIO(file_data)
        
        # Загружаем файл в MinIO
        client.put_object(
            safe_bucket_name, 
            object_name, 
            file_stream,
            length=file_size,
            content_type=file.content_type
        )
        
        # Создаем и устанавливаем теги
        tags = Tags()
        tags["file_uid"] = file_uid
        tags["creation_time"] = str(time)
        
        client.set_object_tags(safe_bucket_name, object_name, tags)
        
        logger.info(f"✅ Файл успешно загружен в MinIO: {safe_bucket_name}/{object_name}")
        logger.info(f"🔑 UID файла: {file_uid}")
        
        return file_uid
        
    except S3Error as e:
        logger.exception(f"❌ Ошибка MinIO: {e}")
        return None
    except Exception as e:
        logger.exception(f"❌ Ошибка: {e}")
        return None


def download_file_by_uid(target_uid, original_bucket_name="changelog"):
    try:
        client = Minio(
            MINIO_CONFIG["url"],
            access_key=MINIO_CONFIG["access_key"],
            secret_key=MINIO_CONFIG["secret_key"],
            secure=MINIO_CONFIG.get("secure", False)
        )

        safe_bucket_name = make_it_safe(original_bucket_name)

        # Ищем файл по тегу в указанном бакете
        try:
            objects = client.list_objects(safe_bucket_name, recursive=True)
            for obj in objects:
                try:
                    tags = client.get_object_tags(safe_bucket_name, obj.object_name)
                    if tags and tags.get("file_uid") == target_uid:
                        logger.info(f"✅ Найден файл: {safe_bucket_name}/{obj.object_name}")
                        
                        # Получаем файл как поток данных
                        response = client.get_object(safe_bucket_name, obj.object_name)
                        file_data = response.read()
                        file_size = len(file_data)
                        
                        # Получаем оригинальное имя файла из тегов
                        original_filename = tags.get("original_filename", f"file_{target_uid}")
                        content_type = tags.get("content_type", "application/octet-stream")
                        
                        logger.info(f"✅ Файл подготовлен для скачивания: {original_filename}")
                        logger.info(f"🔑 UID: {target_uid}, Размер: {file_size} байт")
                        
                        return file_data, original_filename, content_type
                except Exception as tag_error:
                    logger.exception(f"⚠️ Ошибка при чтении тегов объекта {obj.object_name}: {tag_error}")
                    continue
        except Exception as e:
            logger.exception(f"❌ Ошибка при поиске файла: {e}")
        
        logger.error(f"❌ Файл с UID '{target_uid}' не найден в бакете {safe_bucket_name}")
        return None, None, None
            
    except S3Error as e:
        logger.exception(f"❌ Ошибка MinIO: {e}")
        return None, None, None
    except Exception as e:
        logger.exception(f"❌ Ошибка: {e}")
        return None, None, None


def delete_file_by_uid(target_uid, original_bucket_name="changelog"):
    """Удаляет файл из MinIO по UID"""
    try:
        client = Minio(
            MINIO_CONFIG["url"],
            access_key=MINIO_CONFIG["access_key"],
            secret_key=MINIO_CONFIG["secret_key"],
            secure=MINIO_CONFIG.get("secure", False)
        )

        safe_bucket_name = make_it_safe(original_bucket_name)

        # Ищем файл по тегу
        objects = client.list_objects(safe_bucket_name, recursive=True)
        for obj in objects:
            try:
                tags = client.get_object_tags(safe_bucket_name, obj.object_name)
                if tags and tags.get("file_uid") == target_uid:
                    # Удаляем файл
                    client.remove_object(safe_bucket_name, obj.object_name)
                    logger.info(f"✅ Файл удален из MinIO: {safe_bucket_name}/{obj.object_name}")
                    return True
            except Exception as tag_error:
                logger.exception(f"⚠️ Ошибка при чтении тегов объекта {obj.object_name}: {tag_error}")
                continue
        
        logger.error(f"❌ Файл с UID '{target_uid}' не найден для удаления")
        return False
            
    except S3Error as e:
        logger.exception(f"❌ Ошибка MinIO при удалении: {e}")
        return False
    except Exception as e:
        logger.exception(f"❌ Ошибка при удалении: {e}")
        return False

def make_it_safe(original_name):
    safe_name = original_name.replace('/', '-')
    return safe_name