from fastapi import UploadFile, HTTPException

from app.services import (
    minio_service,
    postgres_service,
    mongo_service,
    neo4j_service
)

from app.services.ocr_service import extract_text_from_pdf
from app.services.groq_service import extract_keywords
from app.services.embedding_service import embed_keywords


# ==========================
# CLEAN OCR TEXT
# ==========================

def clean_text(text):

    if not text:
        return ""

    text = text.replace("\n", " ")
    text = text.replace("\t", " ")

    text = " ".join(text.split())

    return text


# ==========================
# LIMIT TEXT
# ==========================

def reduce_text(text, max_chars=5000):

    if not text:
        return ""

    return text[:max_chars]


# ==========================
# FILTER KEYWORDS
# ==========================
def filter_keywords(keywords):

    if not keywords:
        return []

    keywords = [
        k.lower().strip()
        for k in keywords
        if isinstance(k, str)
    ]

    keywords = list(dict.fromkeys(keywords))

    keywords = [
        k for k in keywords
        if len(k) > 2
    ]

    return keywords[:10]
'''
def filter_keywords(keywords):

    if not keywords:
        return []

    # remove duplicate
    keywords = list(dict.fromkeys(keywords))

    # clean
    keywords = [
        k.strip()
        for k in keywords
        if isinstance(k, str) and len(k.strip()) > 2
    ]

    return keywords[:10]

'''

# ==========================
# MAIN UPLOAD PROCESS
# ==========================

async def process_upload(
    file: UploadFile,
    class_number: int,
    subject_code: str,
    topic_order: int,
    lesson_order: int,
    lesson_name: str = None,
    description: str = None
):

    print("\n========== UPLOAD START ==========")

    # ==========================
    # READ FILE
    # ==========================

    file_bytes = await file.read()

    if not file_bytes:
        raise HTTPException(400, "File is empty")

    print("📂 Upload file:", file.filename)

    # ==========================
    # VALIDATE FILE
    # ==========================

    filename = file.filename.lower()

    if not filename.endswith((".pdf", ".png", ".jpg", ".jpeg")):
        raise HTTPException(400, "Only PDF or image files allowed")

    if len(file_bytes) > 20 * 1024 * 1024:
        raise HTTPException(400, "File too large (max 20MB)")

    # ==========================
    # GENERATE IDS
    # ==========================

    class_code = f"C{class_number}"
    subject_code = subject_code.upper()

    subject_id = f"{class_code}-{subject_code}"
    topic_id = f"{subject_id}-T{str(topic_order).zfill(2)}"
    lesson_id = f"{topic_id}-L{str(lesson_order).zfill(2)}"

    print("📘 Lesson ID:", lesson_id)

    # ==========================
    # POSTGRES STRUCTURE
    # ==========================

    if not postgres_service.lesson_exists(lesson_id):

        postgres_service.upsert_class(
            class_code,
            f"Lớp {class_number}"
        )

        postgres_service.upsert_subject(
            class_code,
            subject_code,
            subject_code
        )

        postgres_service.upsert_topic(
            subject_id,
            topic_order,
            f"Chủ đề {topic_order}"
        )

        lesson_title = lesson_name if lesson_name else f"Bài {lesson_order}"

        postgres_service.upsert_lesson(
            topic_id,
            lesson_order,
            lesson_title,
            description or ""
        )

        neo4j_service.sync_graph(
            class_code,
            subject_code,
            topic_order,
            lesson_order
        )

        print("✅ Postgres + Neo4j structure synced")

    # ==========================
    # MONGO STRUCTURE
    # ==========================

    mongo_service.sync_class(class_code, f"Lớp {class_number}")

    mongo_service.sync_subject(
        subject_id,
        class_code,
        subject_code
    )

    mongo_service.sync_topic(
        topic_id,
        subject_id,
        topic_order
    )

    mongo_service.sync_lesson_structure(
        lesson_id,
        topic_id,
        lesson_order,
        lesson_name,
        description
    )
    print("🍃 Mongo structure synced")

    # ==========================
    # UPLOAD MINIO
    # ==========================
    # BEFORE upload
    minio_service.delete_lesson_files(
        class_code,
        subject_code,
        topic_order,
        lesson_order
    )

    file_info = minio_service.upload_file_bytes(
        file_bytes,
        file.filename,
        class_code,
        subject_code,
        topic_order,
        lesson_order
    )

    print("☁️ File uploaded to MinIO")

    # ==========================
    # OCR
    # ==========================

    text = extract_text_from_pdf(file_bytes)
    #cai nay clean o ocr roi nen khong can clean nua, neu co the can thi moi clean
    #text = clean_text(text)

    print("📝 OCR text length:", len(text))

    if not text:
        raise HTTPException(400, "OCR failed: no text extracted")

    # ==========================
    # REDUCE TEXT
    # ==========================

    short_text = reduce_text(text)

    print("📉 Reduced text length:", len(short_text))

    # ==========================
    # KEYWORD EXTRACTION
    # ==========================

    keywords = extract_keywords(short_text)

    keywords = filter_keywords(keywords)

    print("🔑 Extracted keywords:", keywords)

    # ==========================
    # SAVE POSTGRES KEYWORDS
    # ==========================

    postgres_service.insert_keywords(
        lesson_id,
        keywords
    )

    print("✅ Postgres keywords saved")

    # ==========================
    # SAVE MONGO KEYWORDS
    # ==========================

    mongo_service.sync_keywords(
        lesson_id,
        keywords
    )

    # ==========================
    # EMBEDDING
    # ==========================

    if keywords:

        embeddings = embed_keywords(keywords)

        if len(embeddings) != len(keywords):
            raise Exception("Embedding mismatch")

        print("🧠 Embedding created:", len(embeddings))

        # ==========================
        # SAVE NEO4J
        # ==========================

        neo4j_service.sync_keywords(
            lesson_id,
            keywords,
            embeddings
        )

        print("🧠 Neo4j vector synced")

    else:

        print("⚠️ Skip embedding because keywords empty")

    # ==========================
    # SAVE MONGO METADATA
    # ==========================

    mongo_service.add_file_to_lesson(
    lesson_id,
    {
        "file_name": file.filename,
        "file_url": file_info["url"],
        "bucket": file_info["bucket"],
        "keywords": keywords,
        "lesson_name": lesson_name,
        "description": description

    }
)

    print("🍃 Mongo metadata saved")

    print("========== UPLOAD SUCCESS ==========\n")

    return {
        "status": "success",
        "lesson_id": lesson_id,
        "file_url": file_info["url"],
        "keywords": keywords,
        "text_preview": text[:800]
    }

'''
from fastapi import UploadFile, HTTPException

from app.services import (
    minio_service,
    postgres_service,
    mongo_service,
    neo4j_service
)

from app.services.ocr_service import extract_text_from_pdf
from app.services.groq_service import extract_keywords
from app.services.embedding_service import embed_keywords


# ==========================
# CLEAN OCR TEXT
# ==========================

def clean_text(text):

    text = text.replace("\n", " ")
    text = text.replace("\t", " ")
    text = " ".join(text.split())

    return text


# ==========================
# LIMIT TEXT
# ==========================

def summarize_text(text, max_chars=3000):

    if not text:
        return ""

    return text[:max_chars]


# ==========================
# MAIN UPLOAD PROCESS
# ==========================

async def process_upload(
    file: UploadFile,
    class_number: int,
    subject_code: str,
    topic_order: int,
    lesson_order: int
):

    print("\n========== UPLOAD START ==========")

    # ==========================
    # READ FILE
    # ==========================

    file_bytes = await file.read()

    if not file_bytes:
        raise HTTPException(400, "File is empty")

    print("📂 Upload file:", file.filename)

    # ==========================
    # VALIDATE FILE
    # ==========================

    filename = file.filename.lower()

    if not filename.endswith((".pdf", ".png", ".jpg", ".jpeg")):
        raise HTTPException(400, "Only PDF or image files allowed")

    if len(file_bytes) > 20 * 1024 * 1024:
        raise HTTPException(400, "File too large (max 20MB)")

    # ==========================
    # GENERATE IDS
    # ==========================

    class_code = f"C{class_number}"
    subject_code = subject_code.upper()

    subject_id = f"{class_code}-{subject_code}"
    topic_id = f"{subject_id}-T{str(topic_order).zfill(2)}"
    lesson_id = f"{topic_id}-L{str(lesson_order).zfill(2)}"

    print("📘 Lesson ID:", lesson_id)

    # ==========================
    # POSTGRES STRUCTURE
    # ==========================

    if not postgres_service.lesson_exists(lesson_id):

        postgres_service.upsert_class(
            class_code,
            f"Lớp {class_number}"
        )

        postgres_service.upsert_subject(
            class_code,
            subject_code,
            subject_code
        )

        postgres_service.upsert_topic(
            subject_id,
            topic_order,
            f"Chủ đề {topic_order}"
        )

        postgres_service.upsert_lesson(
            topic_id,
            lesson_order,
            f"Bài {lesson_order}",
            ""
        )

        neo4j_service.sync_graph(
            class_code,
            subject_code,
            topic_order,
            lesson_order
        )

        print("✅ Postgres + Neo4j structure synced")

    # ==========================
    # MONGO STRUCTURE
    # ==========================

    mongo_service.sync_class(class_code, f"Lớp {class_number}")

    mongo_service.sync_subject(
        subject_id,
        class_code,
        subject_code
    )

    mongo_service.sync_topic(
        topic_id,
        subject_id,
        topic_order
    )

    mongo_service.sync_lesson_structure(
        lesson_id,
        topic_id,
        lesson_order
    )

    print("🍃 Mongo structure synced")

    # ==========================
    # UPLOAD MINIO
    # ==========================

    file_info = minio_service.upload_file_bytes(
        file_bytes,
        file.filename,
        class_code,
        subject_code,
        topic_order,
        lesson_order
    )

    print("☁️ File uploaded to MinIO")

    # ==========================
    # OCR
    # ==========================

    text = extract_text_from_pdf(file_bytes)

    text = clean_text(text)

    print("📝 OCR text length:", len(text))

    # ==========================
    # REDUCE TOKEN
    # ==========================

    short_text = summarize_text(text)

    print("📉 Reduced text:", len(short_text))

    # ==========================
    # KEYWORD EXTRACTION
    # ==========================

    keywords = extract_keywords(short_text)

    if not keywords:
        print("⚠️ No keywords extracted")
        keywords = []

    print("🔑 Extracted keywords:", keywords)

    # ==========================
    # SAVE POSTGRES KEYWORDS
    # ==========================

    postgres_service.insert_keywords(
        lesson_id,
        keywords
    )

    print("✅ Postgres keywords saved")

    # ==========================
    # SAVE MONGO KEYWORDS
    # ==========================

    mongo_service.sync_keywords(
        lesson_id,
        keywords
    )

    # ==========================
    # EMBEDDING
    # ==========================

    embedding = embed_keywords(keywords)

    print("🧠 Embedding created")

    # ==========================
    # SAVE NEO4J
    # ==========================

    neo4j_service.sync_keywords(
        lesson_id,
        keywords,
        embedding
    )

    print("🧠 Neo4j vector synced")

    # ==========================
    # SAVE MONGO METADATA
    # ==========================

    mongo_service.add_file_to_lesson(
        lesson_id,
        {
            "file_name": file.filename,
            "file_url": file_info["url"],
            "bucket": file_info["bucket"],
            "keywords": keywords
        }
    )

    print("🍃 Mongo metadata saved")

    print("========== UPLOAD SUCCESS ==========\n")

    return {
        "status": "success",
        "lesson_id": lesson_id,
        "file_url": file_info["url"],
        "keywords": keywords,
        "text_preview": text[:800]
    }
'''



'''
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db

from app.services.minio_service import MinioService
from app.services.postgres_service import PostgresService
from app.services.mongo_service import MongoService
from app.services.neo4j_service import Neo4jService

from app.services.ocr_service import extract_text_from_pdf
from app.services.gemini_service import extract_keywords
from app.services.embedding_service import embed_keywords


router = APIRouter(prefix="/api/upload", tags=["Upload"])


@router.post("/")
async def upload_file(
    class_code: str = Form(...),
    class_name: str = Form(...),
    subject_code: str = Form(...),
    subject_name: str = Form(...),
    topic_order: int = Form(...),
    topic_name: str = Form(...),
    lesson_order: int = Form(...),
    lesson_name: str = Form(...),
    description: str = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):

    try:

        # =================================
        # 1. Read file (read ONCE)
        # =================================

        file_bytes = await file.read()

        if not file_bytes:
            raise HTTPException(400, "File is empty")


        # =================================
        # 2. Validate file type
        # =================================

        filename = file.filename.lower()

        allowed_ext = [".pdf", ".png", ".jpg", ".jpeg"]

        if not any(filename.endswith(ext) for ext in allowed_ext):
            raise HTTPException(
                status_code=400,
                detail="Only PDF or image files are allowed"
            )


        # =================================
        # 3. Validate file size
        # =================================

        max_size = 20 * 1024 * 1024  # 20MB

        if len(file_bytes) > max_size:
            raise HTTPException(
                status_code=400,
                detail="File too large (max 20MB)"
            )


        # =================================
        # 4. Generate IDs
        # =================================

        subject_id = f"{class_code}-{subject_code}"
        topic_id = f"{subject_id}-T{str(topic_order).zfill(2)}"
        lesson_id = f"{topic_id}-L{str(lesson_order).zfill(2)}"


        # =================================
        # 5. Upload file to MinIO
        # =================================

        minio = MinioService()

        bucket = "document"
        folder = f"{class_code.lower()}/{subject_code.lower()}"

        file_info = minio.upload_file_bytes(
            file_bytes,
            file.filename,
            bucket,
            folder
        )


        # =================================
        # 6. Save structure Postgres
        # =================================

        pg = PostgresService()

        pg.upsert_class(db, class_code, class_name)

        pg.upsert_subject(db, class_code, subject_code, subject_name)

        pg.upsert_topic(db, subject_id, topic_order, topic_name)

        pg.upsert_lesson(
            db,
            topic_id,
            lesson_order,
            lesson_name,
            description
        )


        # =================================
        # 7. Sync Neo4j structure
        # =================================

        neo = Neo4jService()

        neo.sync_lesson_graph({
            "class_id": class_code,
            "class_name": class_name,
            "subject_id": subject_id,
            "subject_name": subject_name,
            "topic_id": topic_id,
            "topic_name": topic_name,
            "lesson_id": lesson_id,
            "lesson_name": lesson_name
        })


        # =================================
        # 8. OCR text
        # =================================

        text = extract_text_from_pdf(file_bytes)


        # =================================
        # 9. Clean OCR text
        # =================================

        text = text.replace("\n", " ")
        text = text.replace("\t", " ")
        text = " ".join(text.split())

        # limit text length tránh vượt token Gemini
        text = text[:20000]


        # =================================
        # 10. Extract keywords (Gemini)
        # =================================

        keywords = extract_keywords(text)


        # =================================
        # 11. Save keywords Postgres
        # =================================

        pg.insert_keywords(db, lesson_id, keywords)


        # =================================
        # 12. Sync MongoDB
        # =================================

        mongo = MongoService()

        mongo.sync_keywords(
            lesson_id,
            keywords
        )


        # =================================
        # 13. Embedding vector
        # =================================

        vector = embed_keywords(keywords)


        # =================================
        # 14. Save Neo4j keywords + vector
        # =================================

        neo.sync_keywords(
            lesson_id,
            keywords,
            vector
        )


        # =================================
        # 15. Save metadata Mongo
        # =================================

        mongo.upsert_lesson_metadata(
            lesson_id,
            file_info
        )


        # =================================
        # Response
        # =================================

        return {
            "status": "success",
            "lesson_id": lesson_id,
            "file_url": file_info["url"],
            "keywords": keywords,
            "text_preview": text[:800]
        }


    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
'''