from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from app.services.upload_service import process_upload

router = APIRouter()


@router.post("/")
async def upload(
    file: UploadFile = File(...),
    class_number: int = Form(...),
    subject_code: str = Form(...),
    topic_order: int = Form(...),
    lesson_order: int = Form(...),
    lesson_name: str = Form(None),
    description: str = Form(None)
):

    try:

        result = await process_upload(
            file=file,
            class_number=class_number,
            subject_code=subject_code,
            topic_order=topic_order,
            lesson_order=lesson_order,
            lesson_name=lesson_name,
            description=description
        )

        return result

    except Exception as e:

        print("❌ Upload API error:", e)

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


'''
from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from app.services import (
    minio_service,
    postgres_service,
    mongo_service,
    neo4j_service
)

from app.services.ocr_service import extract_text_from_pdf
from app.services.gemini_service import extract_keywords
from app.services.embedding_service import embed_keywords

router = APIRouter()


@router.post("/")
async def upload(
    file: UploadFile = File(...),
    class_number: int = Form(...),
    subject_code: str = Form(...),
    topic_order: int = Form(...),
    lesson_order: int = Form(...)
):

    try:

        print("\n========== UPLOAD START ==========")

        # ==============================
        # 1 Read file
        # ==============================

        file_bytes = await file.read()

        if not file_bytes:
            raise HTTPException(400, "File is empty")

        print("📂 Upload file:", file.filename)

        # ==============================
        # 2 Validate file
        # ==============================

        filename = file.filename.lower()

        if not filename.endswith((".pdf", ".png", ".jpg", ".jpeg")):
            raise HTTPException(400, "Only PDF or image files allowed")

        if len(file_bytes) > 20 * 1024 * 1024:
            raise HTTPException(400, "File too large (max 20MB)")

        # ==============================
        # 3 Normalize ID
        # ==============================

        class_code = f"C{class_number}"
        subject_code = subject_code.upper()

        subject_id = f"{class_code}-{subject_code}"
        topic_id = f"{subject_id}-T{str(topic_order).zfill(2)}"
        lesson_id = f"{topic_id}-L{str(lesson_order).zfill(2)}"

        print("📘 Lesson ID:", lesson_id)

        # ==============================
        # 4 Postgres structure
        # ==============================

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

            print("✅ Postgres lesson inserted")

            neo4j_service.sync_graph(
                class_code,
                subject_code,
                topic_order,
                lesson_order
            )

            print("🧠 Neo4j graph synced")

        # ==============================
        # 5 Mongo structure
        # ==============================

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

        # ==============================
        # 6 Upload MinIO
        # ==============================

        file_info = minio_service.upload_file_bytes(
            file_bytes,
            file.filename,
            class_code,
            subject_code,
            topic_order,
            lesson_order
        )

        print("☁️ File uploaded to MinIO")

        # ==============================
        # 7 OCR
        # ==============================

        text = extract_text_from_pdf(file_bytes)

        if not text:
            print("⚠️ OCR returned empty text")

        text = text.replace("\n", " ")
        text = " ".join(text.split())

        print("📝 OCR text length:", len(text))

        # ==============================
        # 8 Keyword extraction
        # ==============================

        keywords = extract_keywords(text)

        print("🔑 Extracted keywords:", keywords)

        if not keywords:
            print("⚠️ Gemini returned empty keywords")

        # ==============================
        # 9 Save Postgres keywords
        # ==============================

        postgres_service.insert_keywords(
            lesson_id,
            keywords
        )

        # ==============================
        # 10 Save Mongo keywords
        # ==============================

        mongo_service.sync_keywords(
            lesson_id,
            keywords
        )

        # ==============================
        # 11 Embedding + Neo4j
        # ==============================

        try:

            vector = embed_keywords(" ".join(keywords))

            neo4j_service.sync_keywords(
                lesson_id,
                keywords,
                vector
            )

            print("🧠 Neo4j keywords synced")

        except Exception as e:

            print("⚠️ Neo4j error:", e)

        # ==============================
        # 12 Mongo metadata
        # ==============================

        mongo_service.add_file_to_lesson(
            lesson_id,
            {
                "file_name": file.filename,
                "file_url": file_info["url"],
                "bucket": file_info["bucket"],
                "class": class_number,
                "subject": subject_code,
                "topic": topic_order,
                "lesson": lesson_order,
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

    except Exception as e:

        print("❌ UPLOAD ERROR:", e)

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
'''