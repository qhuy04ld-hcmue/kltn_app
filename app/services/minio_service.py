from minio import Minio
from app.config import *
from io import BytesIO

client = Minio(
    MINIO_ENDPOINT,
    access_key=MINIO_ACCESS_KEY,
    secret_key=MINIO_SECRET_KEY,
    secure=MINIO_SECURE
)

def ensure_bucket(bucket):

    try:

        if not client.bucket_exists(bucket):

            client.make_bucket(bucket)

            print("📦 Bucket created:", bucket)

    except Exception as e:

        print("⚠️ Bucket check error:", e)
# ==============================
# Detect bucket
# ==============================

def detect_bucket(filename: str):

    ext = filename.split(".")[-1].lower()

    if ext in ["pdf", "docx", "pptx", "xlsx"]:
        return "document"

    elif ext in ["mp4", "avi", "mov"]:
        return "video"

    elif ext in ["jpg", "jpeg", "png"]:
        return "image"

    return "document"


# ==============================
# Upload using file bytes
# ==============================
def upload_file_bytes(
    file_bytes,
    filename,
    class_code,
    subject_code,
    topic_order,
    lesson_order
):

    bucket = detect_bucket(filename)

    # ==========================
    # ENSURE BUCKET EXISTS
    # ==========================

    ensure_bucket(bucket)

    topic_code = f"T{str(topic_order).zfill(2)}"
    lesson_code = f"L{str(lesson_order).zfill(2)}"

    object_path = f"{class_code}/{subject_code}/{topic_code}/{lesson_code}/"
    object_name = object_path + filename

    stream = BytesIO(file_bytes)

    client.put_object(
        bucket_name=bucket,
        object_name=object_name,
        data=stream,
        length=len(file_bytes)
    )

    url = f"http://{MINIO_ENDPOINT}/{bucket}/{object_name}"

    return {
        "bucket": bucket,
        "file_id": filename,
        "object_name": object_name,
        "url": url
    }
'''
def upload_file_bytes(
    file_bytes,
    filename,
    class_code,
    subject_code,
    topic_order,
    lesson_order
):

    bucket = detect_bucket(filename)

    topic_code = f"T{str(topic_order).zfill(2)}"
    lesson_code = f"L{str(lesson_order).zfill(2)}"

    object_path = f"{class_code}/{subject_code}/{topic_code}/{lesson_code}/"

    object_name = object_path + filename

    stream = BytesIO(file_bytes)

    client.put_object(
        bucket_name=bucket,
        object_name=object_name,
        data=stream,
        length=len(file_bytes)
    )

    url = f"http://{MINIO_ENDPOINT}/{bucket}/{object_name}"

    return {

        "bucket": bucket,
        "file_id": filename,
        "object_name": object_name,
        "url": url

    }
'''

# ==============================
# Upload file from path
# ==============================

def upload_file_from_path(
    file_path,
    file_name,
    class_code,
    subject_code,
    topic_order,
    lesson_order
):

    bucket = detect_bucket(file_name)

    #kiem tra bucket
    ensure_bucket(bucket)

    
    topic_code = f"T{str(topic_order).zfill(2)}"
    lesson_code = f"L{str(lesson_order).zfill(2)}"

    object_path = f"{class_code}/{subject_code}/{topic_code}/{lesson_code}/"
    object_name = object_path + file_name

    with open(file_path, "rb") as f:

        data = f.read()

        stream = BytesIO(data)

        client.put_object(
            bucket_name=bucket,
            object_name=object_name,
            data=stream,
            length=len(data)
        )

    url = f"http://{MINIO_ENDPOINT}/{bucket}/{object_name}"

    return {

        "bucket": bucket,
        "url": url

    }
#xoa file cu truoc khi update
def delete_lesson_files(
    class_code,
    subject_code,
    topic_order,
    lesson_order
):

    topic_code = f"T{str(topic_order).zfill(2)}"
    lesson_code = f"L{str(lesson_order).zfill(2)}"

    prefix = f"{class_code}/{subject_code}/{topic_code}/{lesson_code}/"

    for bucket in ["document", "video", "image"]:

        try:

            objects = client.list_objects(
                bucket,
                prefix=prefix,
                recursive=True
            )

            for obj in objects:

                client.remove_object(bucket, obj.object_name)

                print("🗑 Deleted:", bucket, obj.object_name)

        except Exception as e:

            print("⚠️ Delete error:", e)