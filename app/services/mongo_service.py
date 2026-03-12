from pymongo import MongoClient, ASCENDING
from datetime import datetime
from app.config import MONGO_URL, MONGO_DB


# ==============================
# CONNECT
# ==============================

client = MongoClient(MONGO_URL)
db = client[MONGO_DB]

classes_col = db["classes"]
subjects_col = db["subjects"]
topics_col = db["topics"]
lessons_col = db["lessons"]
keywords_col = db["keywords"]


# ==============================
# CREATE INDEX (IMPORTANT)
# ==============================

classes_col.create_index("class_id", unique=True)
subjects_col.create_index("subject_id", unique=True)
topics_col.create_index("topic_id", unique=True)
lessons_col.create_index("lesson_id", unique=True)
keywords_col.create_index("lesson_id", unique=True)


# ==============================
# STRUCTURE SYNC
# ==============================

def sync_class(class_code, class_name):

    classes_col.update_one(
        {"class_id": class_code},
        {
            "$set": {
                "class_id": class_code,
                "class_name": class_name,
                "updated_at": datetime.utcnow()
            }
        },
        upsert=True
    )


def sync_subject(subject_id, class_code, subject_code):

    subjects_col.update_one(
        {"subject_id": subject_id},
        {
            "$set": {
                "subject_id": subject_id,
                "class_id": class_code,
                "subject_code": subject_code,
                "updated_at": datetime.utcnow()
            }
        },
        upsert=True
    )


def sync_topic(topic_id, subject_id, topic_order):

    topics_col.update_one(
        {"topic_id": topic_id},
        {
            "$set": {
                "topic_id": topic_id,
                "subject_id": subject_id,
                "topic_order": topic_order,
                "updated_at": datetime.utcnow()
            }
        },
        upsert=True
    )


def sync_lesson_structure(
    lesson_id,
    topic_id,
    lesson_order,
    lesson_name=None,
    description=None
):

    lessons_col.update_one(
        {"lesson_id": lesson_id},
        {
            "$set": {
                "lesson_id": lesson_id,
                "topic_id": topic_id,
                "lesson_order": lesson_order,
                "lesson_name": lesson_name,
                "description": description,
                "updated_at": datetime.utcnow()
            },
            "$setOnInsert": {
                "files": [],
                "is_deleted": False,
                "created_at": datetime.utcnow()
            }
        },
        upsert=True
    )


# ==============================
# FILE METADATA
# ==============================

def add_file_to_lesson(lesson_id, metadata):

    # tránh duplicate file
    lessons_col.update_one(
        {
            "lesson_id": lesson_id,
            "files.file_name": {"$ne": metadata["file_name"]}
        },
        {
            "$push": {
                "files": {
                    "file_name": metadata["file_name"],
                    "file_url": metadata["file_url"],
                    "bucket": metadata["bucket"],
                    "uploaded_at": datetime.utcnow()
                }
            }
        }
    )


# ==============================
# KEYWORDS
# ==============================

def sync_keywords(lesson_id, keywords):

    keywords_col.update_one(
        {"lesson_id": lesson_id},
        {
            "$set": {
                "lesson_id": lesson_id,
                "keywords": keywords,
                "updated_at": datetime.utcnow()
            }
        },
        upsert=True
    )


# ==============================
# CRUD SUPPORT
# ==============================

def update_lesson_metadata(lesson_id, lesson_name=None, description=None):

    update_fields = {}

    if lesson_name:
        update_fields["lesson_name"] = lesson_name

    if description:
        update_fields["description"] = description

    if update_fields:

        update_fields["updated_at"] = datetime.utcnow()

        lessons_col.update_one(
            {"lesson_id": lesson_id},
            {"$set": update_fields}
        )


def soft_delete_lesson(lesson_id):

    lessons_col.update_one(
        {"lesson_id": lesson_id},
        {
            "$set": {
                "is_deleted": True,
                "updated_at": datetime.utcnow()
            }
        }
    )


# ==============================
# SEARCH SUPPORT
# ==============================

def get_lesson_files(lesson_id):

    lesson = lessons_col.find_one(
        {
            "lesson_id": lesson_id,
            "is_deleted": {"$ne": True}
        }
    )

    if not lesson:
        return []

    return lesson.get("files", [])


# ==============================
# ADMIN DASHBOARD SUPPORT
# ==============================

def get_collections():

    return db.list_collection_names()


def get_collection_data(name):

    docs = db[name].find().limit(100)

    result = []

    for d in docs:

        d["_id"] = str(d["_id"])

        result.append(d)

    return result